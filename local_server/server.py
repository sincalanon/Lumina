"""Lumina local inference server.

Runs Qwen-Image-2.1 / FLUX.2 [klein] on your own GPU and speaks the same
async API as ModelScope API-Inference, so Lumina's ``local/*`` models can use it:

    POST /v1/images/generations   {"model", "prompt", "image_url": [data-url...], "size": "WxH"}
                                  -> {"task_id", "task_status"}
    GET  /v1/tasks/{task_id}      -> {"task_status": PENDING|RUNNING|SUCCEED|FAILED,
                                      "output_images": ["data:image/png;base64,..."]}
    GET  /v1/models               -> models this server can load

Install it in its OWN virtual environment (it needs a newer diffusers than
Lumina itself pins), see requirements.txt and README.

    python server.py --port 8190 [--cpu-offload] [--preload black-forest-labs/FLUX.2-klein-4B]
"""

import argparse
import base64
import io
import threading
import time
import uuid
from typing import Dict, Optional

import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from PIL import Image
from pydantic import BaseModel

SUPPORTED = {
    "Qwen/Qwen-Image-2.1": "qwen",
    "black-forest-labs/FLUX.2-klein-9B": "klein",
    "black-forest-labs/FLUX.2-klein-4B": "klein",
    "black-forest-labs/FLUX.2-klein-base-9B": "klein-base",
    "black-forest-labs/FLUX.2-klein-base-4B": "klein-base",
}

app = FastAPI(title="Lumina local server")
ARGS = None
_lock = threading.Lock()  # one generation at a time on the GPU
_pipes: Dict[str, object] = {}
_tasks: Dict[str, dict] = {}


class GenerationRequest(BaseModel):
    model: str
    prompt: str = ""
    image_url: Optional[list] = None
    size: Optional[str] = None
    seed: Optional[int] = None
    steps: Optional[int] = None


def _family(model_id: str) -> str:
    if model_id in SUPPORTED:
        return SUPPORTED[model_id]
    low = model_id.lower()
    if "qwen-image" in low:
        return "qwen"
    if "klein" in low:
        return "klein-base" if "base" in low else "klein"
    raise HTTPException(400, f"unsupported model: {model_id}")


def _load(model_id: str):
    if model_id in _pipes:
        return _pipes[model_id]
    # keep only one model in memory
    for k in list(_pipes):
        del _pipes[k]
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    family = _family(model_id)
    dtype = torch.bfloat16
    if family == "qwen":
        from diffusers import QwenImage21Pipeline as Pipe
    else:
        from diffusers import Flux2KleinPipeline as Pipe
    print(f"[lumina-local] loading {model_id} ...", flush=True)
    pipe = Pipe.from_pretrained(model_id, torch_dtype=dtype)
    if ARGS.cpu_offload or not torch.cuda.is_available():
        if torch.cuda.is_available():
            pipe.enable_model_cpu_offload()
    else:
        pipe.to("cuda")
    _pipes[model_id] = pipe
    return pipe


def _decode_image(url: str) -> Image.Image:
    if url.startswith("data:"):
        raw = base64.b64decode(url.split(",", 1)[1])
    else:
        import requests

        raw = requests.get(url, timeout=60).content
    return Image.open(io.BytesIO(raw)).convert("RGB")


def _run(task_id: str, req: GenerationRequest):
    task = _tasks[task_id]
    try:
        with _lock:
            task["task_status"] = "RUNNING"
            pipe = _load(req.model)
            family = _family(req.model)
            images = [_decode_image(u) for u in (req.image_url or [])]
            kwargs = {"prompt": req.prompt}
            if images:
                kwargs["image"] = images[0] if len(images) == 1 else images
            if req.size:
                w, h = [int(x) for x in req.size.lower().split("x")]
                kwargs["width"], kwargs["height"] = w // 16 * 16, h // 16 * 16
            device = "cuda" if torch.cuda.is_available() else "cpu"
            seed = req.seed if req.seed is not None else int(time.time()) % 2**31
            kwargs["generator"] = torch.Generator(device=device).manual_seed(seed)
            if family == "qwen":
                kwargs["num_inference_steps"] = req.steps or ARGS.qwen_steps
            elif family == "klein":  # step-distilled
                kwargs["num_inference_steps"] = req.steps or 4
                kwargs["guidance_scale"] = 1.0
            else:  # klein base
                kwargs["num_inference_steps"] = req.steps or 50
                kwargs["guidance_scale"] = 4.0
            import inspect

            params = inspect.signature(pipe.__call__).parameters
            if "width" in kwargs and "width" not in params:
                w, h = kwargs.pop("width"), kwargs.pop("height")
                if "output_resolution" in params:
                    kwargs["output_resolution"] = round((w * h) ** 0.5)
            kwargs = {k: v for k, v in kwargs.items() if k in params}
            out = pipe(**kwargs).images[0]
        buf = io.BytesIO()
        out.save(buf, format="PNG")
        task["output_images"] = [
            "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        ]
        task["task_status"] = "SUCCEED"
    except Exception as e:  # noqa
        task["task_status"] = "FAILED"
        task["errors"] = {"message": f"{type(e).__name__}: {e}"}
        print(f"[lumina-local] task {task_id} failed: {e}", flush=True)


@app.post("/v1/images/generations")
def generations(req: GenerationRequest):
    _family(req.model)
    task_id = uuid.uuid4().hex
    _tasks[task_id] = {"task_id": task_id, "task_status": "PENDING", "created": time.time()}
    # forget old tasks
    for k in [k for k, v in _tasks.items() if time.time() - v["created"] > 3600]:
        _tasks.pop(k, None)
    threading.Thread(target=_run, args=(task_id, req), daemon=True).start()
    return {"task_id": task_id, "task_status": "PENDING"}


@app.get("/v1/tasks/{task_id}")
def task(task_id: str):
    if task_id not in _tasks:
        raise HTTPException(404, "task not found")
    return {k: v for k, v in _tasks[task_id].items() if k != "created"}


@app.get("/v1/models")
def models():
    return {"data": [{"id": k} for k in SUPPORTED], "loaded": list(_pipes)}


def main():
    global ARGS
    p = argparse.ArgumentParser(description="Lumina local inference server")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8190)
    p.add_argument("--cpu-offload", action="store_true", help="save VRAM (slower)")
    p.add_argument("--qwen-steps", type=int, default=40)
    p.add_argument("--preload", default=None, help="model id to load at startup")
    ARGS = p.parse_args()
    if ARGS.preload:
        _load(ARGS.preload)
    uvicorn.run(app, host=ARGS.host, port=ARGS.port)


if __name__ == "__main__":
    main()

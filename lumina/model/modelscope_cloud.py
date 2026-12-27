"""Cloud (ModelScope 魔搭 API-Inference) and local-server inpainting / editing.

ModelScope serves Qwen-Image-2.1, FLUX.2 [klein] and other image editing
models on ``POST /v1/images/generations`` (async task) + ``GET /v1/tasks/{id}``.
The API takes reference images but no mask, so Lumina:

1. crops the image around the mask (with margin) so the edit keeps detail,
2. draws a red outline a little outside the masked region and tells the
   model to edit only inside the outline,
3. pastes the result back with a feathered mask, so every pixel outside the
   painted area stays exactly as in the original.

The access token comes from the request (set in the web UI settings), the
``--modelscope-token`` CLI option, or the ``MODELSCOPE_TOKEN`` env variable.
"""

import base64
import io
import os
import time
from typing import Dict, List, Optional

import cv2
import numpy as np
from loguru import logger
from PIL import Image

from lumina.schema import InpaintRequest

MODELSCOPE_BASE_URL = os.environ.get(
    "MODELSCOPE_BASE_URL", "https://api-inference.modelscope.cn/"
)

# Lumina model name -> ModelScope Model-Id
MODELSCOPE_MODELS: Dict[str, str] = {
    "modelscope/Qwen-Image-2.1": "Qwen/Qwen-Image-2.1",
    "modelscope/FLUX.2-klein-9B": "black-forest-labs/FLUX.2-klein-9B",
    "modelscope/FLUX.2-klein-4B": "black-forest-labs/FLUX.2-klein-4B",
}


def _extra_models_from_env() -> Dict[str, str]:
    # LUMINA_MODELSCOPE_MODELS="owner/model-a,owner/model-b"
    res = {}
    for it in os.environ.get("LUMINA_MODELSCOPE_MODELS", "").split(","):
        it = it.strip()
        if it:
            res[f"modelscope/{it.split('/')[-1]}"] = it
    return res


def all_modelscope_models() -> Dict[str, str]:
    return {**MODELSCOPE_MODELS, **_extra_models_from_env()}


# Local adapter: the same models served on your own GPU by a local server
# that speaks the ModelScope-style API (see local_server/ in the repo).
LOCAL_MODELS: Dict[str, str] = {
    "local/" + k.split("/", 1)[1]: v for k, v in MODELSCOPE_MODELS.items()
}
DEFAULT_LOCAL_API_BASE = "http://127.0.0.1:8190/"


def local_api_base(config=None) -> str:
    return (
        (getattr(config, "local_api_base", None) or "").strip()
        or os.environ.get("LUMINA_LOCAL_API_BASE", "").strip()
        or DEFAULT_LOCAL_API_BASE
    )


def all_cloud_models() -> Dict[str, str]:
    return {**all_modelscope_models(), **LOCAL_MODELS}


# Outline convention used by Qwen-Image-2.1 removal tooling (PrunaAI draw_outline):
# pure red ring 2 px outside the mask, 3 px wide (4 px when short side > 900).
OUTLINE_SUFFIX = "The area to edit is outlined in red. Remove the red outline as well."
DEFAULT_REMOVE_INSTRUCTION = "Remove the object."

MAX_SIDE = 1536  # longest side sent to the API
MIN_SIDE = 512


class ModelScopeError(RuntimeError):
    pass


def _token(config: InpaintRequest, default_token: Optional[str]) -> str:
    token = (
        (getattr(config, "modelscope_token", None) or "").strip()
        or (default_token or "").strip()
        or os.environ.get("MODELSCOPE_TOKEN", "").strip()
        or os.environ.get("MODELSCOPE_API_TOKEN", "").strip()
    )
    return token


def _to_data_url(rgb: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _mask_bbox(mask: np.ndarray, margin_ratio: float = 0.6, min_margin: int = 96):
    h, w = mask.shape[:2]
    ys, xs = np.where(mask > 127)
    if len(xs) == 0:
        return 0, 0, w, h
    x1, x2, y1, y2 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    bw, bh = x2 - x1, y2 - y1
    m = max(min_margin, int(max(bw, bh) * margin_ratio))
    x1, y1 = max(0, x1 - m), max(0, y1 - m)
    x2, y2 = min(w, x2 + m), min(h, y2 + m)
    # make the crop at least MIN_SIDE when the image allows it
    cw, ch = x2 - x1, y2 - y1
    if cw < MIN_SIDE and w > cw:
        grow = min(MIN_SIDE, w) - cw
        x1 = max(0, x1 - grow // 2)
        x2 = min(w, x1 + cw + grow)
        x1 = max(0, x2 - (cw + grow))
    if ch < MIN_SIDE and h > ch:
        grow = min(MIN_SIDE, h) - ch
        y1 = max(0, y1 - grow // 2)
        y2 = min(h, y1 + ch + grow)
        y1 = max(0, y2 - (ch + grow))
    return int(x1), int(y1), int(x2), int(y2)


def _draw_outline(rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    m = mask > 127
    h, w = m.shape
    width = 3 if min(h, w) <= 900 else 4
    dist = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
    ring = (dist <= 2 + width) & ~(dist <= 2)
    out = rgb.copy()
    out[ring] = (255, 0, 0)
    return out


def build_prompt(user_prompt: str) -> str:
    instruction = (user_prompt or "").strip() or DEFAULT_REMOVE_INSTRUCTION
    if instruction[-1] not in ".!?。！？":
        instruction += "."
    return f"{instruction} {OUTLINE_SUFFIX}"


def _feather(mask: np.ndarray, grow: int) -> np.ndarray:
    m = (mask > 127).astype(np.uint8) * 255
    if grow > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
        m = cv2.dilate(m, k)
    blur = max(3, grow * 2 + 1)
    soft = cv2.GaussianBlur(m, (blur, blur), 0)
    # keep the painted area fully replaced; soften only outward
    soft = np.maximum(soft, m)
    return (soft.astype(np.float32) / 255.0)[:, :, None]


def _is_loopback(url: str) -> bool:
    from urllib.parse import urlparse

    host = (urlparse(url).hostname or "").lower()
    return host in ("127.0.0.1", "localhost", "::1", "0.0.0.0")


def _request(method: str, url: str, token: str, **kwargs):
    import requests

    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"Bearer {token}"
    with requests.Session() as session:
        # never send loopback traffic through a system / env proxy
        session.trust_env = not _is_loopback(url)
        return session.request(method, url, headers=headers, timeout=60, **kwargs)


def modelscope_edit(
    model_id: str,
    token: str,
    images: List[np.ndarray],
    prompt: str,
    size: Optional[str] = None,
    timeout: int = 300,
    base_url: str = MODELSCOPE_BASE_URL,
) -> np.ndarray:
    """Submit an edit task and return the result as an RGB array."""
    import requests

    body = {
        "model": model_id,
        "prompt": prompt,
        "image_url": [_to_data_url(it) for it in images],
    }
    if size:
        body["size"] = size
    url = base_url.rstrip("/") + "/v1/images/generations"
    headers = {"Content-Type": "application/json", "X-ModelScope-Async-Mode": "true"}
    try:
        resp = _request("POST", url, token, json=body, headers=headers)
    except requests.exceptions.ConnectionError as e:
        raise ModelScopeError(f"无法连接 {base_url}：{e}")
    if resp.status_code >= 400 and size:
        logger.warning(f"ModelScope rejected size={size}, retrying without it")
        body.pop("size")
        resp = _request("POST", url, token, json=body, headers=dict(headers))
    if resp.status_code == 401:
        raise ModelScopeError("魔搭 Token 无效或已过期 (401)，请在设置中重新填写")
    if resp.status_code >= 400:
        raise ModelScopeError(f"ModelScope error {resp.status_code}: {resp.text[:300]}")
    task_id = resp.json().get("task_id")
    if not task_id:
        raise ModelScopeError(f"ModelScope returned no task_id: {resp.text[:300]}")
    logger.info(f"ModelScope task {task_id} submitted ({model_id})")

    task_url = base_url.rstrip("/") + f"/v1/tasks/{task_id}"
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(3)
        r = _request(
            "GET", task_url, token, headers={"X-ModelScope-Task-Type": "image_generation"}
        )
        if r.status_code >= 400:
            continue
        data = r.json()
        status = data.get("task_status")
        if status == "SUCCEED":
            imgs = data.get("output_images") or []
            if not imgs:
                raise ModelScopeError("ModelScope task succeeded but returned no image")
            if imgs[0].startswith("data:"):
                raw = base64.b64decode(imgs[0].split(",", 1)[1])
            else:
                img_resp = requests.get(imgs[0], timeout=120)
                img_resp.raise_for_status()
                raw = img_resp.content
            return np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
        if status == "FAILED":
            raise ModelScopeError(f"ModelScope task failed: {str(data)[:300]}")
    raise ModelScopeError(f"ModelScope task {task_id} timed out after {timeout}s")


class ModelScopeCloudModel:
    """Not a torch model: runs the edit through the ModelScope API."""

    pad_mod = 1
    is_erase_model = False

    def __init__(self, device, **kwargs):
        model_info = kwargs["model_info"]
        self.name = model_info.name
        self.model_id = model_info.path
        self.default_token = kwargs.get("modelscope_token")
        self.is_local = self.name.startswith("local/")
        self.device = device

    @staticmethod
    def is_downloaded() -> bool:
        return True

    def __call__(self, image: np.ndarray, mask: np.ndarray, config: InpaintRequest):
        """image: [H, W, C] RGB; mask: [H, W] or [H, W, 1], 255 = edit.
        return: BGR image, same size as input."""
        if self.is_local:
            token, base_url = "local", local_api_base(config)
        else:
            token, base_url = _token(config, self.default_token), MODELSCOPE_BASE_URL
        if not token:
            raise ModelScopeError(
                "未设置魔搭 Token：请在设置 > 魔搭 ModelScope 中填写访问令牌 "
                "(https://modelscope.cn/my/myaccesstoken)"
            )
        if mask.ndim == 3:
            mask = mask[:, :, 0]
        h, w = image.shape[:2]
        if (mask > 127).sum() == 0:
            return image[:, :, ::-1].copy()

        x1, y1, x2, y2 = _mask_bbox(mask)
        crop = image[y1:y2, x1:x2]
        crop_mask = mask[y1:y2, x1:x2]
        ch, cw = crop.shape[:2]

        scale = min(1.0, MAX_SIDE / max(ch, cw))
        if max(ch, cw) * scale < MIN_SIDE:
            scale = MIN_SIDE / max(ch, cw)
        sw = max(64, int(round(cw * scale / 16)) * 16)
        sh = max(64, int(round(ch * scale / 16)) * 16)
        send = cv2.resize(crop, (sw, sh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        send_mask = cv2.resize(crop_mask, (sw, sh), interpolation=cv2.INTER_NEAREST)
        outlined = _draw_outline(send, send_mask)

        prompt = build_prompt(config.prompt)

        result = modelscope_edit(
            self.model_id, token, [outlined], prompt, size=f"{sw}x{sh}",
            timeout=900 if self.is_local else 300, base_url=base_url,
        )
        result = cv2.resize(result, (cw, ch), interpolation=cv2.INTER_CUBIC)

        # paste back: only the painted area (slightly grown, feathered) changes
        # blend only the painted area with a soft 1-2 px edge, so the red ring
        # (drawn 2 px outside the mask) can never leak into the output
        alpha = _feather(crop_mask, 0)
        merged = result.astype(np.float32) * alpha + crop.astype(np.float32) * (1 - alpha)
        out = image.copy()
        out[y1:y2, x1:x2] = np.clip(merged, 0, 255).astype(np.uint8)
        return out[:, :, ::-1].copy()

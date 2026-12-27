<p align="center">
  <img src="assets/brand/lumina-wordmark-horizontal.png" alt="Lumina" width="420" />
</p>

<h1 align="center">Lumina</h1>

开源的 AI 图像修复 / 去除 / 扩图工具（基于 [Sanster/IOPaint](https://github.com/Sanster/IOPaint)，Apache-2.0）。

Lumina 是 IOPaint 的完整复刻，保留其全部功能与提交历史，项目名、Python 包名与命令统一更名为 Lumina / `lumina`，并新增 Windows 一键安装包。

## 功能

- 擦除模型：LaMa、MAT、MI-GAN、ZITS、FcF、Manga、LDM、OpenCV 等，去除物体、瑕疵、水印、路人
- 扩散模型：Stable Diffusion / SDXL 局部重绘、BrushNet、PowerPaint V1/V2（替换物体、扩图）、AnyText（画文字）、Paint by Example、InstructPix2Pix、Kandinsky、ControlNet
- 插件：Segment Anything 交互式分割、RemoveBG 去背景、动漫分割、RealESRGAN 超分、GFPGAN / RestoreFormer 人脸修复
- 文件管理器、批量处理、Web 界面

## 新增：Qwen-Image-2.1 / FLUX.2 klein（魔搭云端 + 本地）

设置 > 模型 > **云端/本地** 标签页里新增了 6 个模型：

| 模型 | 运行位置 | 需要 |
| --- | --- | --- |
| `modelscope/Qwen-Image-2.1` | 魔搭 API-Inference 云端 | 魔搭访问令牌，不占本机显卡 |
| `modelscope/FLUX.2-klein-9B` | 魔搭云端 | 同上 |
| `modelscope/FLUX.2-klein-4B` | 魔搭云端 | 同上 |
| `local/Qwen-Image-2.1` | 本机显卡（本地推理服务） | N 卡，显存越大越好 |
| `local/FLUX.2-klein-9B` | 本机显卡 | 显存需求高于 4B（不够可加 `--cpu-offload`） |
| `local/FLUX.2-klein-4B` | 本机显卡 | 官方称约 13GB 显存 |

<p align="center"><img src="assets/demo/cloud-remove.jpg" alt="FLUX.2 klein 移除效果" width="640" /></p>

用法：用画笔涂抹区域后点运行。提示词留空 = 移除涂抹的物体；也可以写指令（例如“把它换成一盆绿植”）。Lumina 只把涂抹区域附近裁剪后发送，用红框标出编辑范围，结果按蒙版贴回，涂抹区域以外的像素保持原样。

**魔搭云端**：在 [魔搭 访问令牌](https://modelscope.cn/my/myaccesstoken) 页面获取 Token，填到右侧面板的“魔搭 Token”（只保存在本机浏览器），或启动时加 `--modelscope-token ms-xxx` / 设置环境变量 `MODELSCOPE_TOKEN`。免费额度以魔搭官方为准。还可以用环境变量 `LUMINA_MODELSCOPE_MODELS="owner/model-a,owner/model-b"` 追加魔搭上其他支持图片编辑的模型。

**本地适配接口**：`local_server/` 是一个独立的推理服务（与魔搭接口格式相同），用 diffusers 在你自己的显卡上跑这些模型。它需要较新的 diffusers，所以装在单独的虚拟环境里，不影响 Lumina 原有模型：

```bash
cd local_server
# Windows：直接双击 start_windows.bat（首次运行自动建环境并安装 CUDA 版 PyTorch）
python -m venv .venv && .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cu128
.venv/bin/pip install -r requirements.txt
.venv/bin/python server.py --port 8190          # 显存不够加 --cpu-offload
```

然后在 Lumina 里选 `local/...` 模型，右侧面板的“本地服务地址”默认就是 `http://127.0.0.1:8190/`（也可用 `--local-api-base` 指定，甚至指向局域网里另一台有显卡的机器）。首次使用会从 Hugging Face 下载权重，国内可设置 `HF_ENDPOINT=https://hf-mirror.com`。安装版 Lumina 的安装目录里也附带了 `local_server` 文件夹。

> 许可：各模型权重有各自的许可（如 Qwen-Image-2.1 为 Qwen Research License），以官方模型页为准，商用前请自行确认。

## Windows 安装包

1. 在 [Releases](https://github.com/sincalanon/Lumina/releases) 下载 `Lumina-<版本>-win-x64-cpu-setup.exe`，双击安装（无需管理员权限，默认装到 `%LOCALAPPDATA%\Programs\Lumina`）。
2. 从开始菜单或桌面的 **Lumina** 启动，浏览器会自动打开 http://localhost:8080 。
3. 默认模型 LaMa（CPU），首次启动自动下载到安装目录下的 `models` 文件夹。

- 其他参数直接追加，例如 `lumina.bat --model=mat`。
- 安装包内置的是 CPU 版 PyTorch；有 NVIDIA 显卡并自行换装 CUDA 版 PyTorch 后可用 `--device=cuda`。
- 国内下载 Hugging Face 模型慢时，编辑 `lumina.bat`，去掉 `HF_ENDPOINT` 那一行前面的 `rem`。

## 用 pip 安装

```bash
# 先按 https://pytorch.org 安装 torch
pip install lumina-*.whl     # Release 中的 wheel
lumina start --model=lama --device=cpu --port=8080
```

浏览器打开 http://localhost:8080 即可使用。更多命令：`lumina --help`、`lumina start --help`、`lumina run --help`（批量处理）、`lumina download --help`。

## 从源码开发

```bash
git clone https://github.com/sincalanon/Lumina.git && cd Lumina
pip install -r requirements.txt
cd web_app && npm ci && npm run build && cd ..
cp -r web_app/dist lumina/web_app
python main.py start --model=lama --device=cpu --port=8080
```

前端开发：在 `web_app/` 下新建 `.env.local` 写入 `VITE_BACKEND=http://127.0.0.1:8080`，再 `npm run dev`。

## 构建与发布

推送 `v*` 标签（或在 Actions 中手动运行 `Lumina-release`）会自动构建 Windows 安装包与 Python wheel，并发布到 Release。见 `.github/workflows/release.yml` 和 `packaging/windows/`。

## 品牌素材

Logo 与图标位于 [`assets/brand/`](assets/brand)：主符号、App 圆角图标、单色版、深色模式图标、横版与竖版字标。网页图标（`web_app/public/`）与安装包图标（`packaging/windows/lumina.ico`）均由 App 图标生成。

<p>
  <img src="assets/brand/lumina-app-icon.png" alt="App 图标" width="96" />
  <img src="assets/brand/lumina-symbol.webp" alt="主符号" width="96" />
  <img src="assets/brand/lumina-icon-dark.webp" alt="深色模式图标" width="96" />
  <img src="assets/brand/lumina-mono.webp" alt="单色版" width="96" />
</p>

## 许可与致谢

Apache License 2.0，见 [LICENSE](LICENSE)。本项目源自 [IOPaint](https://github.com/Sanster/IOPaint)（作者 Sanster / PanicByte），感谢原作者及其依赖的各模型项目。

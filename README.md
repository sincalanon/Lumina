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

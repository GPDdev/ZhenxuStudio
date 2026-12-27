# 帧序 Studio

<div align="center">
  <img alt="Windows x64" src="https://img.shields.io/badge/platform-Windows_x64-2166ac">
  <img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-367a69">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-23694f">
</div>

[介绍](#介绍) / [安装](#安装) / [制作第一支视频](#制作第一支视频) / [文件与隐私](#文件与隐私) / [参与贡献](#参与贡献) / [许可证](#许可证)

## 介绍

帧序是一款在 Windows 上运行的中文视频工作台。给它一个选题或一份讲稿，先看分镜、改旁白、试听配音，再导出带字幕的 MP4。也可以选择「一键成片」，从选题直接生成初稿。

![帧序编辑器打开极光示例，左侧为项目列表，中间是画面，右侧是分镜编辑器，下方为时间线](docs/studio.png)

| 环节 | 可以做什么 |
| --- | --- |
| 写稿 | 用本地 Qwen 模型生成 3、5、8、12 或 18 镜的脚本，或导入 TXT、MD、DOCX、文字版 PDF |
| 画面 | 按关键词匹配十种程序绘制的动态背景，或按编号、文件名和顺序批量匹配本地图片及视频 |
| 声音 | 八种中文音色，逐镜试听，调语速，加入自己的配乐 |
| 导出 | 横屏或竖屏，720p 或 1080p，24 fps，H.264 视频与 AAC 音轨，附独立 SRT、WAV、封面和分镜表 |

## 安装

准备 Windows x64、Python 3.13（含 py 启动器）、微软雅黑和 FFmpeg。确认 ffmpeg 和 ffprobe 都在 PATH 中。模型与推理组件约占 2.9 GB，另需为 Python 依赖和视频留出空间。

1. 下载并解压 [main 分支源码](https://github.com/GPDdev/ZhenxuStudio/archive/refs/heads/main.zip)，或使用下面的 PowerShell 命令。
2. 双击「安装依赖.cmd」。脚本在 .venv 安装依赖，从 GitHub 与 Hugging Face 下载指定版本的推理程序和模型，核对 SHA-256 后放入 runtime。网络中断后可重新运行。
3. 双击「启动工作台.cmd」。浏览器会打开 [本地编辑器](http://127.0.0.1:18736/)。启动失败时检查运行日志.txt。

```powershell
git clone https://github.com/GPDdev/ZhenxuStudio.git
cd ZhenxuStudio
py -3.13 --version
ffmpeg -version
ffprobe -version
.\安装依赖.cmd
.\启动工作台.cmd
```

## 制作第一支视频

首次安装会创建《极光为什么会变色？》示例草稿。点时间线上的镜头，在右侧选「试听」，然后点「导出视频」。首次渲染完成后可在「成品」里打开输出文件夹。

- **从选题开始**。点「新建视频」，填写片名，加入参考资料。选择「先看分镜」可以在录音前核实信息。
- **从定稿开始**。选择「使用原稿」，每行一镜，超过 120 字自动分段。每个项目最多 300 镜。原稿模式跳过模型改写与搜索。
- **替换画面**。用 01.jpg、02.mp4 等文件名安排镜头，在「批量配图」里选择素材。画面居中裁切，短视频静音循环。
- **保存版本**。编辑会自动保存草稿，每次成功导出都会保留一个独立目录。关掉网页不会停止任务，使用左下角「退出工作台」关闭服务。

详细操作见[使用说明](使用说明.txt)。

## 文件与隐私

项目保存在 projects 下。每个项目都有 project.json、素材目录 assets、配音缓存 cache 和成品目录 exports。备份时请复制整个项目目录。仓库只附经过检查的示例草稿，个人项目、日志、模型和缓存均由 Git 忽略。

> [!IMPORTANT]
> 选题模式默认勾选联网检索，会把选题发给必应。关闭后，可在完成安装的电脑上离线制作。参考文档和本地素材在电脑上处理。搜索仅提供摘要，模型可能写错事实或读音，发布前请核实并确认素材授权。

## 参与贡献

界面位于 ui，studio.py 负责本地服务，planner.py 生成脚本，visual.py 绘制背景，render.py 处理配音、字幕和合成。欢迎提交复现步骤或改动。请用虚构素材复现问题，避免上传私人项目。

提交前请检查横竖屏预览，并用示例导出一次，核对画面、声音及字幕。可以在工作台目录运行以下检查。

```powershell
.\.venv\Scripts\python.exe -m compileall -q studio.py render.py planner.py visual.py launcher.py install_runtime.py
.\.venv\Scripts\python.exe -m pip check
```

## 许可证

本仓库原创代码使用 [MIT 许可证](LICENSE)。安装时下载的 [Qwen3 量化模型](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF)、[Kokoro 语音模型](https://huggingface.co/csukuangfj/kokoro-multi-lang-v1_0)、[llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13723) 及其他依赖保留各自的许可证，未打包进源码。

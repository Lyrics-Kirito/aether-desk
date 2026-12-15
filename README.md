# 星屿 · Aether

多智能体同席协作与实时语音 Windows 桌面工作台。

## 核心能力

- **多引擎同席群聊 / 单聊**：原生接入本机 **Codex**（`codex.exe app-server --stdio`，线程完全隔离不污染 Codex 桌面端）与 **Antigravity**（`agy.exe acp --stdio`），并内置 **Claude Code**、**DeepSeek Harness**、**豆包** 独立登录与兼容网关扩展位。
- **随时中途邀请新伙伴**：支持在任意单聊或群聊中通过顶栏「`+ 邀请成员`」随时拉入新模型，自动发送群内系统提示并同步历史上下文继续协作，同时支持移出管理。
- **自然并行协作与原生控件**：无强制三段式，默认按首字就绪自然并发回复，支持 `@` 精准点名、自主接力、交叉核验、折叠式思考/工具抽屉、居中模型切换提示，以及每个引擎独立的模型、推理强度和原生权限控制。
- **动态多人实时语音通话（Live）**：根据房间成员数自动适配多方语音界面、独立神经音色选择（Edge TTS / Google STT），并内置 OpenAI Realtime / Gemini Live 原生音到音低延迟桥接。
- **原生无边框桌面体验**：Win32 200Hz 丝滑拖动贴边最大化与八方向缩放、左右对称折叠侧栏、深浅主题切换、本地大文件零拷贝路径直读与内置浏览器/Diff 工作台。
- **专业安装与在线更新**：Inno Setup 全机唯一安装与跨盘无损迁移、安装目录内自建 `data/` 与 `workspace/`、完整中文卸载、应用内 GitHub Releases + 国内加速镜像一键检查下载与静默重启升级。

## 本地开发与打包发版

```powershell
# 启动源码开发模式
.\.venv\Scripts\python.exe launch.pyw

# 一键打包新版安装包 + SHA256SUMS.txt + latest.json
powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1 -Version 1.0.3 -Notes "更新说明"
```

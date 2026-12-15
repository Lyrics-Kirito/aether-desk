<div align="center">

<img src="docs/banner.svg" alt="星屿 · Aether" width="100%" />

<br />

[![Release](https://img.shields.io/github/v/release/Lyrics-Kirito/aether-desk?style=flat-square&color=8ea8ff&label=Latest%20Release)](https://github.com/Lyrics-Kirito/aether-desk/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011%20x64-7bc7a4?style=flat-square)](#安装与上手)
[![Stack](https://img.shields.io/badge/Core-Python%203.12%20%2B%20FastAPI%20%2B%20WebView2-4a90e2?style=flat-square)](#系统架构)
[![Failover](https://img.shields.io/badge/Account%20Pool-5h%20%2F%20Weekly%20%2F%20API%20Balance%20Auto--Switch-9b7bf7?style=flat-square)](#2-v110-多账号池与多维额度余额智能切换)
[![Update](https://img.shields.io/badge/Auto%20Update-180KB%20Micro%20Hot--Patch%20%2B%2024--Thread%20Swarm-d98b4e?style=flat-square)](#三层极速在线更新体系)

**让 Codex、Antigravity、Claude Code、DeepSeek Harness 与豆包坐在同一个群聊里——共享上下文、自主分工、交叉核验、多账号无感接力、实时多人语音协作。**

[立即下载 v1.1.0 安装包](https://github.com/Lyrics-Kirito/aether-desk/releases/latest) · [实机界面预览](#实机界面一览) · [多账号无缝切换](#2-v110-多账号池与多维额度余额智能切换) · [核心能力矩阵](#多维度核心能力全景) · [系统架构](#系统架构) · [版本演进](CHANGELOG.md)

</div>

---

## 实机界面一览

> 以下全部预览图均在**独立脱敏演示环境**中截取，仅包含虚拟示例数据与演示工作区，不含任何真实账号与个人隐私。

### 1. 多智能体同席群聊与自然协作（Paper 素纸浅色主题）
> 支持 Codex、Antigravity、DeepSeek 等多位伙伴同席共思：折叠式思考过程与工具调用、一键复制与 `@` 转交、自动额度切换提示分割线、底部独立模型/推理强度/权限胶囊。

<p align="center">
  <img src="docs/screenshots/hero-light.png" alt="星屿 · Aether 浅色多智能体协作主界面" width="100%" />
</p>

### 2. Obsidian 暗夜主题与自主分工接力
> 舒适的 `960px` 居中阅读视野、左右可拖拽缩放侧边栏（左/中/右统一 `260px` 最小宽度护栏）、回看历史对话自动浮现的「回到底部」悬浮圆形箭头与智能滚动锁。

<p align="center">
  <img src="docs/screenshots/dark-workspace.png" alt="星屿 · Aether 暗夜模式与代码接力" width="100%" />
</p>

### 3. 全新 `v1.1.0` 多账号池与多维额度/余额智能无缝切换
> 每个主号与辅号均支持 **官方账号登录 / 官方 API Key / Sub2API 或第三方中转** 三大模式；独立判定 **5 小时短周期（兼容 Pro 与无 5h 限额的 Ultra）**、**周额度** 与 **API 余额**，支持自定义 **`★ 主账号`**、余量优先择优调度与退出/删除二次确认防误触。

<p align="center">
  <img src="docs/screenshots/account-pool.png" alt="多账号池与多维额度智能切换弹窗" width="100%" />
</p>

### 4. 动态 N 人 Live 实时语音协作舞台
> 随群聊成员数自动展开 2–5+ 位声波球，每位伙伴支持独立分配中文高自然度神经音色（云希、晓晓、云扬等），支持免装 `ffmpeg` 的自动人声感应（VAD）、随时插话打断与原生 Audio-to-Audio 低延迟直连。

<p align="center">
  <img src="docs/screenshots/live-voice.png" alt="星屿 Live 多人实时语音舞台" width="100%" />
</p>

---

## 为什么做「星屿 · Aether」？

日常做工程开发、学术写作、算法仿真或方案评审时，单一模型往往各有偏科——有的擅长写代码与跑终端，有的擅长规划、检索与长文润色，有的擅长深度推理；此外主力订阅账号也常在高强度任务中途触达 5 小时或周额度上限。

**「星屿 · Aether」不是把几个模型生硬塞进纯文本中转壳，而是一个以「原生引擎无损桥接 + 群聊协作编排 + 多账号无感续航」为核心的 Windows 11 原生体验独立桌面工作台：**

| 维度 | 传统多窗口切换 / 普通聚合套壳 | 星屿 · Aether |
|---|---|---|
| **模型能力与工具** | 仅纯文本 API 对话，丢失原生工具与插件 | **直连本机官方 `codex.exe` / `agy.exe` 协议**，完整保留原生代码读写、终端执行、插件与各自独立权限 |
| **账号续航与切换** | 额度耗尽需反复注销、重新验证、上下文全丢 | **多账号池 + 多维额度/余额自动接力**：5h / 周额度 / API 余额独立阈值，自动切至余量最高账号并续接最近 40 条上下文 |
| **原生端隔离** | 外部调用常在官方客户端留下满屏杂乱对话 | **Codex `ephemeral` 线程 + `CODEX_HOME` 文件凭据隔离**，对话与辅号均不污染外部 Codex 桌面版 |
| **多模型配合** | 手动复制粘贴给另一个模型审核 | **真群聊同席**：自然并行抢答、随时 `@` 点名、自主接力、一键交叉核验、**中途随时拉新模型进群读历史** |
| **大文件处理** | 动辄触发模型 10MB/20MB 附件上限报错 | **智能附件路由**：小图原生多模态直传，大文件（100MB+）与本地文件夹**零拷贝路径直读** |
| **语音协作** | 仅单模型文字转语音 | **动态 N 人实时语音舞台**：自动适配群人数、独立神经音色，内置 OpenAI Realtime & Gemini Live 原生音到音桥 |
| **桌面原生手感** | 网页套壳卡顿、无动画、无窗口记忆 | **Win32 `WM_NCCALCSIZE` 子类化**：Windows 11 原生缩起/还原/最大化动画、任务栏点击来回切换、窗口位置与尺寸持久化记忆 |

---

## 多维度核心能力全景

### 1. 五大 AI 引擎接入维度

| 引擎 | 定位与专长 | 接入协议与登录方式 | 模型 / 权限粒度 |
|---|---|---|---|
| **Codex** | 工程编码、算法推导、代码重构、终端实测 | 本机 `codex.exe app-server --stdio`（独立 `CODEX_HOME` 多 ChatGPT 账号 / OpenAI API Key / Sub2API 中转，`ephemeral` 零污染隔离） | 独立模型、推理强度（含 Fast/Effort/持续）、原生审批与沙盒权限 |
| **Antigravity** | 方案规划、深度调研、论文排版、多模态创作 | 本机 `agy.exe acp --stdio`（Google 原生账号 / 官方 Gemini API Key BYOK / Sub2API 或兼容中转，完整保留工具、MCP 与技能生态） | 独立模型、思考强度、原生权限模式 |
| **Claude Code** | 深度架构分析、精细代码审查与长上下文写作 | 原生 `claude login` CLI / Anthropic 官方 API / 兼容网关 | 独立配置默认模型、协议与在线连通实测 |
| **DeepSeek Harness** | 深度思维链推理（R1 / V3）、逻辑校验 | 官方 API Key（国内直连自动绕过代理）/ 本地 CLI / 兼容网关 | 完整折叠展示 `reasoning_content` 思考链 |
| **豆包（Doubao）** | 火山方舟 Seed / Pro 中文创作与快速应答 | 火山方舟官方接入点（`ep-...`）/ 兼容网关 | 独立模型切换与自定义 Base URL 实测 |

### 2. `v1.1.0` 多账号池与多维额度/余额智能切换

- **每个主号与辅号并列支持三大接入方式**：
  1. **官方账号登录**（Google OAuth / ChatGPT OAuth）
  2. **官方 API Key**（Gemini API Key BYOK / OpenAI API Key）
  3. **Sub2API / 第三方兼容中转网关**（支持 `OpenAI 兼容`、`Gemini 原生`、`Anthropic 协议`、自定义覆盖模型、一键「测试连通」、毫秒级零重启流式接管）
- **三维度独立阈值监控（自动适配 Pro 与 Ultra 差异）**：
  - **5 小时 / 短周期额度下限**（默认 `10%`）：对 Pro / Plus 等含短周期限额的订阅自动生效；对无 5h 限额的 **Ultra / Team** 订阅自动跳过、只判定周额度，绝不误切；
  - **周额度 / 长周期额度下限**（默认 `10%`）：覆盖全部含周/长周期配额的订阅账号；
  - **API / 中转余额下限**（默认 `$1.00`）：自动探测 Sub2API / OneAPI / NewAPI / OpenAI / DeepSeek 等主流接口的实时剩余余额并在侧边栏与账号卡片直观展示；
  - 任一维度触达下限，或对话中途突发 `429` / `402` 限流与欠费错误，立即触发自动无缝切换并自动重试本轮回复。
- **自定义 `★ 主账号` 与精准择优调度**：
  - 支持将任意账号槽位手动设为 **`★ 主账号`**；
  - 自动切换严格遵循：**按剩余额度/余额从高到低自动择优；当余量相同时优先使用 `★ 主账号`**（主号刷新恢复充足且不低于当前辅号时自动平滑切回）；同时随时保留一键 **`⚡ 立即无缝切换`** 手动热切；
  - 切换后自动为新账号注入当前房间最近 **40 条完整群聊上下文**，在聊天流插入清晰的系统切换分割线，对话不断片。
- **防误触与桌面端隔离说明**：
  - **退出登录**与**删除槽位**均强制触发红色内联二次手动确认栏，杜绝误点；
  - **Codex 辅号**强制启用 `-c cli_auth_credentials_store="file"` + 独立 `CODEX_HOME`，100% 纯文件隔离，绝不影响外部 Codex 桌面版；
  - **Antigravity 辅号**保留直接 Google 登录按钮的同时坦诚提示：因 Antigravity 官方在 Windows 凭据管理器共用单一全局槽位，直接 Google 登录会同步更新本机 Antigravity 桌面版；若希望辅号 **0 干扰桌面版**，推荐把备用 Pro 号托管至 **Sub2API** 后填入「Sub2API / 中转」槽位，或绑定独立 Gemini API Key。

### 3. 群聊协作与上下文维度

- **自然并发，拒绝机械流程**：默认采用「自然协作」模式，普通聊天谁先就绪谁先回复；复杂任务由模型自主分工配合，也可在顶栏一键切换为「先确认分工」「三段流水线」或发起「交叉核验」。
- **随时中途邀请新模型（`+ 邀请成员`）**：在任意单聊或群聊中随时拉入新伙伴或移出成员，自动插入居中系统提示并同步最近 **40 条完整群聊历史**。
- **原生级信息密度与可观测性**：
  - 思考过程（Thinking）与工具调用（Tool Calls）默认**折叠收起**，点开可逐条查看执行细节；
  - 切换模型、推理强度、权限或账号时自动插入居中提示分割线；
  - 单条消息支持一键复制、**转给 `@另一位伙伴`（可选附带思考过程）**、本地路径胶囊左键资源管理器定位 / 右键默认程序打开。

### 4. 动态多人 Live 实时语音维度

- **随群人数自适应**：单聊自动呈现 2 人连线舞台，3–5+ 人群聊自动展开对应数量的呼吸灯声波球与独立音色选择器。
- **双模式低延迟语音**：
  - **极速神经语音模式（开箱即用）**：纯浏览器 16kHz WAV 录音（免装 `ffmpeg`）+ 自动人声感应（VAD）或按键说话 + 随时语音打断（Barge-in）+ 8 种高自然度中文神经音色自由分配；
  - **原生 Audio-to-Audio 模式（可选）**：内置 `/ws/live` WebSocket 桥接，直连 **OpenAI Realtime** 与 **Gemini Live (`BidiGenerateContent`)** 实现 ~300ms 原生音到音对话。

### 5. Antigravity 级 Windows 11 原生桌面打磨

- **完整原生 DWM 窗口动效与任务栏交互**：通过 Win32 `WM_NCCALCSIZE` 子类化，保持 `0px` 纯净无边框同时完整开启 Windows 11 原生缩起、唤起与最大化缩放动画；点击任务栏图标在「最小化 ↔ 唤起置顶」间自由切换；自研 200Hz 物理像素拖动与八方向缩放。
- **Antigravity 同款窗口记忆与秒退秒启**：
  - 首次打开在主屏工作区舒适居中，日常拖拽、缩放、最大化与 `Win+方向键` 分屏自动持久化至 `data\window_state.json`，下次启动原样还原，拔插外接显示器自动防跑偏；
  - 关闭窗口 `~25ms` 瞬间隐藏并第一时间释放单实例互斥锁，彻底杜绝关闭后立即双击快捷方式被吞；语音重依赖懒加载 + 前后端并行冷启动，开启更轻快。
- **可自由拖拽的三栏布局与自包含目录**：
  - 左右侧边栏隐形分隔条自由拖拽缩放（双击恢复默认、自动持久化），左/中/右三栏严格统一 `260px` 最小宽度护栏；
  - 安装目录内自动收口 **`data\`** 与 **`workspace\`**，支持全机唯一安装、换盘无损迁移与全中文卸载向导。

---

## 系统架构

```mermaid
flowchart TB
    subgraph UI["Windows 11 原生无边框客户端 (PyWebView + Edge WebView2 + Win32 DWM Subclass)"]
        TB["统一自定义顶栏 · Win11 DWM 动画 · 任务栏切换 · 窗口位置记忆 · 无闪屏更新胶囊"]
        CHAT["群聊/单聊流 · 折叠思考抽屉 · @自动补全 · 智能附件 · 悬浮回到底部"]
        LIVE["动态 N 人 Live 语音舞台 · VAD / 音色选择 / 实时打断"]
        PANEL["可拖拽双侧边栏 · 多账号池弹窗 · 内置浏览器 · Git Diff · 检查点"]
    end

    subgraph CORE["本地 FastAPI + WebSocket 编排内核 (127.0.0.1)"]
        COORD["Coordinator 多智能体调度器<br/>并发回复 · 40条上下文续接 · 自主接力 · 中途邀请"]
        POOL["AccountPoolManager 多账号与额度调度引擎<br/>5h/周/API余额独立判定 · ★主账号择优 · 429/402 自动故障转移"]
        ATT["Smart Attachment Router<br/>小图多模态直传 / 大文件零拷贝路径直读"]
        VOICE["Voice & Realtime Bridge<br/>懒加载 Edge TTS · Google STT · /ws/live 音到音桥"]
        UPD["3-Tier Swarm Auto-Updater<br/>后台静默下载 · 24线程多源聚合 · SHA-256 校验 · 热重启"]
        DB[("本地 SQLite WAL<br/>&lt;InstallDir&gt;/data/dual_desk.db")]
    end

    subgraph ENGINES["独立认证与多引擎适配层"]
        E1["Codex Adapter<br/>codex.exe app-server (ephemeral + CODEX_HOME file 隔离)"]
        E2["Antigravity Adapter<br/>agy.exe acp (OAuth / BYOK Gemini Key / Sub2API 中转流)"]
        E3["Claude Code / DeepSeek / 豆包<br/>原生 CLI / 官方 API / Sub2API 等兼容网关"]
    end

    UI <--> |"HTTP + WebSocket 实时流"| CORE
    COORD <--> DB
    COORD <--> POOL
    COORD --> ATT
    POOL --> E1 & E2
    COORD --> E1 & E2 & E3
    UPD --> |"多源并发竞速 + 180KB 微补丁热更"| GH["GitHub Releases + 国内加速边缘节点"]
```

---

## 三层极速在线更新体系

「星屿 · Aether」内置**后台静默预下载 + 不限速 24 线程多源聚合并发抢片 + 三层差分热更新**机制，检测到新版后在后台静默下载校验完毕，顶栏安静亮起绿色 **`重启更新`**，想更新时随时一键 2 秒重启直达新版：

| 更新层级 | 产物文件 | 典型体积 | 触发条件 | 预计耗时 |
|---|---|---:|---|---|
| **Tier 1 · 极速微补丁** | `Aether-HotPatch-x.y.z.zip` | **~180 KB** | 常规前端界面与后端 Python 逻辑升级（`core_fingerprint` 一致，覆盖 95% 日常更新） | **下载 < 0.3s + 重启 ~2s** |
| **Tier 2 · 增量核心包** | `Aether-Patch-x.y.z.zip` | **~9.5 MB** | 启动器 `launch.pyw` 变动但底层依赖不变（`deps_fingerprint` 一致） | **下载 ~2–4s + 重启 ~2s** |
| **Tier 3 · 完整安装包** | `Aether-Setup-x.y.z.exe` | **~48.6 MB** | 全新电脑首次安装，或新增了 Python / C 扩展底层依赖 | **24 线程多源聚合满速 + 静默原地升级** |

- **24 线程多源聚合抢片（Swarm Work-Stealing）**：并行测速 `edgeone.gh-proxy.org`、`hk.gh-proxy.org`、`ghfast.top`、`gh-proxy.com`（国内镜像自动绕过代理）与本机系统代理直连（自动读取 Windows 注册表代理），自动剔除慢节点并按实测带宽动态抢占分片。
- **零缓存残留 & 双次 SHA-256 校验**：内置静态资源 `Cache-Control: no-store` 与 `?v=APP_VERSION` 强制刷新，搭配原生 `robocopy` 原子合并与双次 SHA-256 核验，确保热更 100% 可靠。

---

## 安装与上手

### 1. 一键安装（推荐）

前往 [Releases 页面](https://github.com/Lyrics-Kirito/aether-desk/releases/latest) 下载最新版 **`Aether-Setup-1.1.0.exe`**，双击按向导选择安装路径即可：
- 安装包已完整内嵌 Python 3.12 运行时与全部依赖，**无需安装任何开发环境**；
- 系统要求：**Windows 10 / 11（64 位）**，自带 Microsoft Edge WebView2 运行时；
- 安装完成后会在安装目录下自动创建 `data\` 和 `workspace\`，并在桌面与开始菜单生成快捷方式和卸载入口。

> **关于 Windows 11 首次运行安全提示说明**：
> - 本项目为独立开源编译，尚未购买商业代码签名证书。若遇到蓝色 **SmartScreen** 弹窗，点击 **「更多信息」→「仍要运行」** 即可；
> - 若全新 Windows 11 系统开启了严格的 **「智能应用控制（Smart App Control）」**（默认拦截所有未购商业签名的 `.exe` 且不提供运行按钮），可在 **Windows 安全中心 → 应用和浏览器控制 → 智能应用控制设置** 中关闭后再安装（Microsoft Defender 杀毒与标准 SmartScreen 防护仍正常生效）。

### 2. 引擎与多账号配置建议

- **DeepSeek Harness / 豆包 / Claude Code**：安装完毕即可在左下角「伙伴与账号」点击配置 API Key 或中转网关，即刻入群协作；
- **Codex**：装有本机 Codex 即可自动桥接主号；点击左侧 **Codex** 卡片可继续添加任意数量独立辅号（ChatGPT 独立文件隔离登录 / API Key / Sub2API 中转），绝不影响 Codex 桌面版；
- **Antigravity**：装有本机 Antigravity 即可自动桥接主号并监控 5h / 周额度；如需为 Antigravity 挂接多个备用号且完全不影响本机桌面版，推荐点击 **Antigravity → `+ 添加新辅号`**，接入 **Sub2API / 兼容中转** 或 **Gemini API Key**，并设置 5h / 周 / 余额三项独立下限阈值与 `★ 主账号`。

---

## 本地开发与一键发版

```powershell
# 1. 克隆仓库并准备 Python 3.12 虚拟环境
git clone https://github.com/Lyrics-Kirito/aether-desk.git
cd aether-desk
python -m venv .venv
.\.venv\Scripts\pip install fastapi uvicorn pywebview httpx websockets python-multipart edge-tts SpeechRecognition pyinstaller

# 2. 启动开发调试模式
.\.venv\Scripts\python.exe launch.pyw

# 3. 完整编译三层产物（修改了 launch.pyw 或依赖时使用）
powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1 -Version 1.1.0 -Notes "更新说明"

# 4. 极速微补丁构建（仅改前后端代码时加 -FastHotPatch，20 秒出包，用户端仅下 ~180KB！）
powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1 -Version 1.1.1 -Notes "热更说明" -FastHotPatch
```

<details>
<summary><b>展开查看项目目录结构</b></summary>

```text
aether-desk/
├── launch.pyw                 # Windows 11 无边框启动器（DWM 动画子类化、窗口位置记忆、秒退单实例、并行冷启）
├── backend/
│   ├── server.py              # FastAPI HTTP & WebSocket 接口主服务
│   ├── coordinator.py         # 多智能体并发协作、中途邀请、40 条上下文续接与自动故障转移
│   ├── account_pool.py        # 多账号隔离池（OAuth / API Key / Sub2API 中转、5h/周/余额三维判定、★主账号调度）
│   ├── codex_adapter.py       # Codex 原生 app-server JSON-RPC 适配（ephemeral + CODEX_HOME file 隔离）
│   ├── agy_adapter.py         # Antigravity 原生 ACP 适配（模型/配额/权限/工具流）
│   ├── extra_engines.py       # Claude Code / DeepSeek Harness / 豆包统一适配与连通实测
│   ├── voice.py               # 按需懒加载神经语音 TTS & STT 引擎
│   ├── live_realtime.py       # OpenAI Realtime + Gemini Live 原生音到音 WebSocket 桥
│   ├── attachments.py         # 智能附件路由器（小图内联 / 大文件本地零拷贝直读）
│   ├── updater.py             # 后台静默下载 + 24 线程多源聚合 + 三层热更新引擎
│   ├── paths.py               # 安装目录自包含 data/ 与 workspace/ 路径管理
│   ├── store.py               # SQLite WAL 会话、消息与策略持久化
│   └── version.py             # 版本号与官方更新线路配置
├── frontend/
│   ├── index.html             # 统一自定义顶栏 + 可拖拽三栏工作台 + 动态语音舞台
│   ├── styles.css             # Obsidian Dark / Paper Light 原生紧凑排版样式
│   ├── app.js                 # 前端状态机、WebSocket 实时流、多账号池/邀请/更新/语音交互
│   ├── favicon.svg / aether.ico
├── packaging/
│   ├── Aether.spec            # PyInstaller 独立打包配置（含 app_code 热加载映射）
│   └── AetherSetup.iss        # Inno Setup 唯一安装、跨盘迁移、静默重启与中文卸载脚本
├── scripts/
│   └── build_release.ps1      # 三层产物一键编译与 SHA-256 清单生成脚本
├── docs/
│   ├── banner.svg             # 项目矢量视觉头图
│   └── screenshots/           # 全脱敏高清实机界面预览图（浅色/暗夜/多账号池/多人语音）
└── CHANGELOG.md               # 完整版本演进日志
```

</details>

---

## 隐私与安全设计

- **100% 本地优先**：聊天记录、上传附件、账号隔离目录与中转密钥全部仅保存在本机安装目录的 `data\` 中，不上传至任何第三方统计或云端服务器；
- **零源码与图床隐私残留**：仓库 `.gitignore` 严格隔离所有数据库、用户配置与构建产物，所有文档预览图均来自独立脱敏演示环境；
- **防误操作与更新安全校验**：退出与删除账号均强制二次手动确认；所有微补丁与安装包均附带 `SHA256SUMS.txt` 与 `latest.json` 双次 SHA-256 核验，异常包自动拦截删除。

---

## 版本演进

完整更新历史请参阅 **[CHANGELOG.md](CHANGELOG.md)**。

<div align="center">

<img src="docs/banner.svg" alt="星屿 · Aether" width="100%" />

<br />

[![Release](https://img.shields.io/github/v/release/Lyrics-Kirito/aether-desk?style=flat-square&color=8ea8ff&label=Latest%20Release)](https://github.com/Lyrics-Kirito/aether-desk/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011%20x64-7bc7a4?style=flat-square)](#安装与上手)
[![Stack](https://img.shields.io/badge/Core-Python%203.12%20%2B%20FastAPI%20%2B%20WebView2-4a90e2?style=flat-square)](#系统架构)
[![Update](https://img.shields.io/badge/Auto%20Update-100KB%20Micro%20Hot--Patch%20%2B%2024--Thread%20Swarm-d98b4e?style=flat-square)](#三层极速在线更新体系)

**让 Codex、Antigravity、Claude Code、DeepSeek Harness 与豆包坐在同一个群聊里，共享上下文、自主分工、交叉核验、实时多人语音协作。**

[立即下载最新版安装包](https://github.com/Lyrics-Kirito/aether-desk/releases/latest) · [核心能力矩阵](#多维度核心能力全景) · [系统架构](#系统架构) · [三层秒级热更新](#三层极速在线更新体系) · [版本演进](CHANGELOG.md)

</div>

---

## 为什么做「星屿 · Aether」？

日常做工程开发、学术写作、算法仿真或方案评审时，单一模型往往各有偏科——有的擅长写代码与跑终端，有的擅长规划、检索与长文润色，有的擅长深度推理。过去我们不得不在多个客户端窗口之间反复复制粘贴上下文、互相转述意见，效率低且极易丢细节。

**「星屿 · Aether」不是把几个模型生硬套进第三方中转 API 的壳，而是一个以「原生引擎无损桥接 + 群聊协作编排」为核心的 Windows 独立桌面工作台：**

| 维度 | 传统多窗口切换 / 普通聚合套壳 | 星屿 · Aether |
|---|---|---|
| **模型能力与工具** | 仅纯文本 API 对话，丢失原生工具与插件 | **直连本机官方 `codex.exe` / `agy.exe` 协议**，完整保留原生代码读写、终端执行、插件与各自独立权限 |
| **账号登录方式** | 只能填单一第三方 Key | 各引擎独立登录：原生账号 OAuth、官方 API Key、Sub2API 等兼容中转网关自由切换 |
| **原生端污染** | 在外部调用容易在官方客户端留下满屏测试对话 | **Codex `ephemeral` 线程完全隔离**，星屿内对话只在星屿内保存，绝不污染原生桌面端 |
| **多模型配合** | 手动复制粘贴给另一个模型审核 | **真群聊同席**：自然并行抢答、随时 `@` 点名、自主接力、一键交叉核验、**中途随时拉新模型进群读历史** |
| **大文件处理** | 动辄触发模型 10MB/20MB 附件上限报错 | **智能附件路由**：小图原生多模态直传，大文件（100MB+）与本地文件夹**零拷贝路径直读** |
| **语音协作** | 仅单模型文字转语音 | **动态 N 人实时语音舞台**：自动适配群人数、独立神经音色，内置 OpenAI Realtime & Gemini Live 原生音到音桥 |

---

## 多维度核心能力全景

### 1. 五大 AI 引擎接入维度

| 引擎 | 定位与专长 | 接入协议与登录方式 | 模型 / 权限粒度 |
|---|---|---|---|
| **Codex** | 工程编码、算法推导、代码重构、终端实测 | 本机 `codex.exe app-server --stdio`（官方账号 / Sub2API 等 Provider 切换，线程 `ephemeral` 零污染隔离） | 独立模型、推理强度（含 Fast/Effort）、原生审批与沙盒权限 |
| **Antigravity** | 方案规划、深度调研、论文排版、多模态创作 | 本机 `agy.exe acp --stdio`（Google 原生账号登录，完整保留本地工具、MCP 与技能生态） | 独立模型、思考强度、原生权限模式 |
| **Claude Code** | 深度架构分析、精细代码审查与长上下文写作 | 原生 `claude login` CLI / Anthropic 官方 API / 兼容网关 | 独立配置默认模型、协议与在线连通实测 |
| **DeepSeek Harness** | 深度思维链推理（R1 / V3）、逻辑校验 | 官方 API Key（国内直连自动绕过代理）/ 本地 CLI / 兼容网关 | 完整折叠展示 `reasoning_content` 思考链 |
| **豆包（Doubao）** | 火山方舟 Seed / Pro 中文创作与快速应答 | 火山方舟官方接入点（`ep-...`）/ 兼容网关 | 独立模型切换与自定义 Base URL 实测 |

### 2. 群聊协作与上下文维度

- **自然并发，拒绝机械流程**：默认采用「自然协作」模式，普通聊天谁先就绪谁先回复；复杂任务由模型自主分工配合，也可在顶栏一键切换为「先确认分工」或「三段流水线」或发起「交叉核验」。
- **随时中途邀请新模型（`+ 邀请成员`）**：在任意单聊或群聊中随时点击顶栏 **`+ 邀请成员` / `管理成员`** 拉入新伙伴或移出成员：
  - 聊天流自动插入居中原生系统提示分割线；
  - 新加入的模型自动读取此前最多 **40 条完整群聊历史**立即接续合作；
  - 原有群内成员同步收到系统进群通知，底部 `@` 芯片、模型控制条与语音人数实时刷新。
- **原生级信息密度与可观测性**：
  - 思考过程（Thinking）与工具调用（Tool Calls）默认**折叠收起**，点开可逐条查看执行细节；
  - 切换模型、推理强度或权限时自动插入居中提示分割线；
  - 单条消息支持一键复制、**转给 `@另一位伙伴`（可选附带思考过程）**、本地路径胶囊左键资源管理器定位 / 右键默认程序打开。

### 3. 动态多人 Live 实时语音维度

- **随群人数自适应**：单聊自动呈现 2 人连线舞台，3 人/4 人/5 人群聊自动展开对应数量的呼吸灯声波球与独立音色选择器。
- **双模式低延迟语音**：
  - **极速神经语音模式（开箱即用）**：纯浏览器 16kHz WAV 录音（免装 `ffmpeg`）+ 自动人声感应（VAD）或按键说话 + 随时语音打断（Barge-in）+ 8 种高自然度中文神经音色自由分配（云希、晓晓、云扬、晓辰、晓伊等）；
  - **原生 Audio-to-Audio 模式（可选）**：内置 `/ws/live` WebSocket 桥接，配置对应密钥后可直连 **OpenAI Realtime** 与 **Gemini Live (`BidiGenerateContent`)** 实现 ~300ms 原生音到音对话。

### 4. 原生桌面体验与工程工作台维度

- **统一无边框沉浸式窗口**：自研 200Hz Win32 物理像素级拖动（支持顶部贴边最大化）与八方向无边框缩放；左右对称折叠侧边栏（快捷键 `Ctrl+B` / `Ctrl+K` 快速检索切换会话）；Obsidian 暗夜 & Paper 素纸双主题与原生任务栏图标。
- **右侧三合一工作台**：内置可独立弹出的 WebView 浏览器、实时工作区 `Git Status / Diff` 检查器与安全回滚检查点。
- **干净自包含的文件架构**：
  - 安装目录内自动建立并收口 **`data\`**（聊天 SQLite WAL 数据库、附件、WebView 配置）与 **`workspace\`**（新电脑开箱即用的独立默认工作区），绝不向系统盘 `AppData` 乱撒垃圾；
  - **全机唯一安装 + 跨盘无损迁移**：重复安装自动识别原路径；换盘安装前自动迁移 `data\` 与 `workspace\` 并静默卸载清除旧目录；
  - **运行期单实例保护**与**全中文完整卸载向导**（卸载时可自选是否保留个人数据）。

---

## 系统架构

```mermaid
flowchart TB
    subgraph UI["Windows 原生无边框客户端 (PyWebView + Edge WebView2)"]
        TB["统一自定义顶栏 · Win32 200Hz 拖动/缩放 · 更新胶囊"]
        CHAT["群聊/单聊流 · 折叠思考抽屉 · @自动补全 · 智能附件"]
        LIVE["动态 N 人 Live 语音舞台 · VAD / 音色选择 / 实时打断"]
        PANEL["右侧工作台 · 内置浏览器 · Git Diff · 检查点"]
    end

    subgraph CORE["本地 FastAPI + WebSocket 编排内核 (127.0.0.1)"]
        COORD["Coordinator 多智能体调度器<br/>并发回复 · 历史增量同步 · 自主接力 · 中途邀请"]
        ATT["Smart Attachment Router<br/>小图多模态直传 / 大文件零拷贝路径直读"]
        VOICE["Voice & Realtime Bridge<br/>Edge TTS · Google STT · /ws/live 音到音桥"]
        UPD["3-Tier Swarm Auto-Updater<br/>24线程多源聚合满速 · SHA-256 校验 · 热替换"]
        DB[("本地 SQLite WAL<br/>&lt;InstallDir&gt;/data/dual_desk.db")]
    end

    subgraph ENGINES["独立认证与多引擎适配层"]
        E1["Codex Adapter<br/>codex.exe app-server (ephemeral 隔离)"]
        E2["Antigravity Adapter<br/>agy.exe acp (原生工具与插件)"]
        E3["Claude Code / DeepSeek / 豆包<br/>原生 CLI / 官方 API / 兼容网关"]
    end

    UI <--> |"HTTP + WebSocket 实时流"| CORE
    COORD <--> DB
    COORD --> ATT
    COORD --> E1 & E2 & E3
    UPD --> |"多源并发竞速 + 微补丁热更"| GH["GitHub Releases + 国内加速边缘节点"]
```

---

## 三层极速在线更新体系

「星屿 · Aether」内置**不限速多源聚合并发下载 + 三层差分热更新**机制，锁定官方发布源，彻底避免误改断更，同时让每一台不同网络环境的设备都能顶格跑满自身带宽：

| 更新层级 | 产物文件 | 典型体积 | 触发条件 | 预计耗时 |
|---|---|---:|---|---|
| **Tier 1 · 极速微补丁** | `Aether-HotPatch-x.y.z.zip` | **~100 KB** | 常规前端界面与后端 Python 逻辑升级（`core_fingerprint` 一致，覆盖 95% 日常更新） | **下载 < 0.3s + 重启 ~2s** |
| **Tier 2 · 增量核心包** | `Aether-Patch-x.y.z.zip` | **~9.4 MB** | 启动器 `launch.pyw` 变动但底层依赖不变（`deps_fingerprint` 一致） | **下载 ~2–4s + 重启 ~2s** |
| **Tier 3 · 完整安装包** | `Aether-Setup-x.y.z.exe` | **~48.5 MB** | 全新电脑首次安装，或新增了 Python / C 扩展底层依赖 | **24 线程多源聚合满速 + 静默原地升级** |

- **不限速多源聚合抢片（Swarm Work-Stealing）**：智能满速模式会同时对 `edgeone.gh-proxy.org`、`hk.gh-proxy.org`、`ghfast.top`、`gh-proxy.com`（自动绕过代理直连国内节点）与本机系统代理直连（自动读取 Windows 注册表代理设置）进行并行测速，将 **24 个并发工作线程**按速度加权分配给全部健康源，动态抢占 512 KB 分片——海外千兆直连跑满直连，国内无梯子宽带自动多镜像叠加带宽，任意节点波动毫秒级无感故障转移。
- **强制 SHA-256 完整性校验**：所有层级更新包在落盘与替换前均执行双次 SHA-256 核验，损坏或异常包自动拦截删除。

---

## 安装与上手

### 1. 一键安装（推荐）

前往 [Releases 页面](https://github.com/Lyrics-Kirito/aether-desk/releases/latest) 下载最新版 **`Aether-Setup-x.y.z.exe`**，双击按向导选择安装路径即可：
- 安装包已完整内嵌 Python 3.12 运行时与全部依赖，**无需安装任何开发环境**；
- 系统要求：**Windows 10 / 11（64 位）**，自带 Microsoft Edge WebView2 运行时；
- 安装完成后会在安装目录下自动创建 `data\` 和 `workspace\`，并在桌面与开始菜单生成快捷方式和卸载入口。

> **关于 Windows 11 首次运行安全提示说明**：
> - 本项目为独立开源编译，尚未购买商业代码签名证书。若遇到蓝色 **SmartScreen** 弹窗，点击 **「更多信息」→「仍要运行」** 即可；
> - 若全新 Windows 11 系统开启了严格的 **「智能应用控制（Smart App Control）」**（默认会拦截所有未购商业签名的开源/自编译 `.exe` 且不提供运行按钮），可在 **Windows 安全中心 → 应用和浏览器控制 → 智能应用控制设置** 中将其关闭后再安装（Microsoft Defender 杀毒与标准 SmartScreen 防护仍正常生效）。

### 2. 引擎就绪说明

- **DeepSeek Harness / 豆包 / Claude Code**：装完即可在左下角「伙伴与账号」点击配置 API Key 或中转网关，开箱即用；
- **Codex / Antigravity 原生引擎**：安装并登录本机对应的官方 Codex / Antigravity 客户端后，点左下角刷新即可自动无损桥接其全部模型、插件与本地工具能力（未安装时星屿依然可正常运行，不影响其他引擎）。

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

# 3. 一键构建三层发布产物（~100KB 微补丁 + ~9.4MB 增量包 + ~48.5MB 安装包 + SHA256SUMS + latest.json）
powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1 -Version 1.0.6 -Notes "更新说明"
```

<details>
<summary><b>展开查看项目目录结构</b></summary>

```text
aether-desk/
├── launch.pyw                 # Windows 无边框桌面启动器（Win32 拖动/缩放、单实例锁、热加载器）
├── backend/
│   ├── server.py              # FastAPI HTTP & WebSocket 接口主服务
│   ├── coordinator.py         # 多智能体并发协作、中途邀请与增量上下文同步引擎
│   ├── codex_adapter.py       # Codex 原生 app-server JSON-RPC 适配（ephemeral 隔离）
│   ├── agy_adapter.py         # Antigravity 原生 ACP 适配（模型/配额/权限/工具流）
│   ├── extra_engines.py       # Claude Code / DeepSeek Harness / 豆包统一适配与连通实测
│   ├── voice.py               # 神经语音 TTS & STT 引擎
│   ├── live_realtime.py       # OpenAI Realtime + Gemini Live 原生音到音 WebSocket 桥
│   ├── attachments.py         # 智能附件路由器（小图内联 / 大文件本地零拷贝直读）
│   ├── updater.py             # 24 线程多源聚合满速下载 + 三层热更新引擎
│   ├── paths.py               # 安装目录自包含 data/ 与 workspace/ 路径管理
│   ├── store.py               # SQLite WAL 会话、消息与配置持久化
│   └── version.py             # 版本号与官方更新线路配置
├── frontend/
│   ├── index.html             # 统一自定义顶栏 + 三栏工作台 + 动态语音舞台
│   ├── styles.css             # Obsidian Dark / Paper Light 原生紧凑排版样式
│   ├── app.js                 # 前端状态机、WebSocket 实时流、邀请/更新/语音弹窗
│   ├── favicon.svg / aether.ico
├── packaging/
│   ├── Aether.spec            # PyInstaller 独立打包配置（含 app_code 热加载映射）
│   └── AetherSetup.iss        # Inno Setup 唯一安装、跨盘迁移、静默重启与中文卸载脚本
├── scripts/
│   └── build_release.ps1      # 三层产物一键编译与 SHA-256 清单生成脚本
├── docs/banner.svg            # 项目矢量视觉头图
└── CHANGELOG.md               # 完整版本演进日志
```

</details>

---

## 隐私与安全设计

- **100% 本地优先**：聊天记录、上传附件、模型偏好与密钥全部仅保存在您电脑安装目录的 `data\dual_desk.db` 中，不经过任何第三方中转存储服务器；
- **零源码密钥残留**：仓库 `.gitignore` 严格隔离所有数据库、用户配置与构建产物；
- **更新安全校验**：所有微补丁与全量安装包均附带 `SHA256SUMS.txt` 与 `latest.json` 校验和，校验不通过立即拦截删除。

---

## 版本演进

完整更新历史请参阅 **[CHANGELOG.md](CHANGELOG.md)**。

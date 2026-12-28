<div align="center">

<img src="docs/banner.svg" alt="星屿 · Aether" width="100%" />

<br />

[![Release](https://img.shields.io/github/v/release/Lyrics-Kirito/aether-desk?style=flat-square&color=8ea8ff&label=Latest%20Release)](https://github.com/Lyrics-Kirito/aether-desk/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Mobile%20PWA-7bc7a4?style=flat-square)](#安装与上手)
[![Worktree](https://img.shields.io/badge/Engineering-Git%20Worktree%20%2B%20Line%20Diff%20%2B%20Design%20Mode-5b8def?style=flat-square)](#1-工程化多智能体并行开发工作台v200-重磅升级)
[![Remote](https://img.shields.io/badge/Local--First%20Remote-Offline%20QR%20Pairing%20%2B%20Headless%20Serve-9b7bf7?style=flat-square)](#2-本地优先远程控制手机扫码随身掌控与无头服务端)
[![Update](https://img.shields.io/badge/Auto%20Update-Micro%20Hot--Patch%20%2B%2024--Thread%20Swarm-d98b4e?style=flat-square)](#三层极速在线更新体系)

**让 Codex、Antigravity、Claude Code、Muse、DeepSeek Harness 与豆包坐在同一个群聊里——Git Worktree 零冲突并行改代码、行级 Diff 批注、项目长期记忆、视觉元素拾取、多账号无感接力、手机扫码随身掌控，原生覆盖 Windows / macOS / Linux。**

[立即下载 v2.0.0 全平台安装包](https://github.com/Lyrics-Kirito/aether-desk/releases/latest) · [v2.0.0 新特性全景](#1-工程化多智能体并行开发工作台v200-重磅升级) · [手机扫码远程连入](#2-本地优先远程控制手机扫码随身掌控与无头服务端) · [六大引擎多账号隔离](#4-多账号池wsl-2-原生隔离与多维额度智能切换) · [三端安装与无头部署](#安装与上手) · [版本演进](CHANGELOG.md)

</div>

---

## 实机界面一览

> 以下全部预览图均在**独立脱敏演示环境**中截取，仅包含虚拟示例数据与演示工作区，不含任何真实账号与个人隐私。

### 1. 多智能体同席群聊与自然并行协作（Paper 素纸浅色主题）
> 支持 Codex、Antigravity、DeepSeek 等多位伙伴 0ms 同步启动并行思考：折叠式思考过程与工具调用、全消息一键「↩ 引用」回复（可选附带思考并点击回跳定位）、自由调序的 N 人接力串联、自动额度切换提示分割线、底部独立模型/推理强度/权限胶囊。

<p align="center">
  <img src="docs/screenshots/hero-light.png" alt="星屿 · Aether 浅色多智能体协作主界面" width="100%" />
</p>

### 2. Obsidian 暗夜主题与自主分工接力
> 舒适的 `960px` 居中阅读视野、左右可拖拽缩放侧边栏（左/中/右统一 `260px` 最小宽度护栏）、回看历史对话自动浮现的「回到底部」悬浮圆形箭头与智能滚动锁。

<p align="center">
  <img src="docs/screenshots/dark-workspace.png" alt="星屿 · Aether 暗夜模式与代码接力" width="100%" />
</p>

### 3. 全六大引擎统一多账号池、实时进度 CLI 安装与无感切换
> **全部 6 位智能体均已接入统一多账号管理池**：Codex（`CODEX_HOME` 文件隔离）、Claude Code（`CLAUDE_CONFIG_DIR` 独立目录隔离）、Muse（`XDG_CONFIG_HOME / MUSE_AUTH_PATH` 独立隔离）、DeepSeek Harness（自动实测官方 `/user/balance` 人民币/美元余额）与豆包（独立方舟接入点池）**全部在 Windows 原生零 WSL 2 多号常驻**；Antigravity 则通过内置 **WSL 2 官方原生沙盒**实现无限多 Pro/Ultra 账号零干扰桌面版隔离。四大官方 OAuth CLI（Antigravity / Codex / Claude Code / Muse）均支持**弹窗内一键安装/更新，实时显示文件总大小（MB）、进度条、下载速度与剩余时间（ETA）**；全引擎统一支持 5h/周额度与 API 余额多维自动切换、`★ 主账号` 置顶优先、切号不停工自动续跑与退出/删除二次确认。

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
| **原生端隔离** | 外部调用常在官方客户端留下满屏杂乱对话或覆盖登录态 | **Codex `ephemeral` + `CODEX_HOME` 文件隔离**；**Antigravity 内置 WSL 2 原生沙盒多用户密钥环隔离**，重启/热更不掉号、零污染桌面版 |
| **多模型配合** | 手动复制粘贴给另一个模型审核 | **真群聊同席**：0ms 全员并行思考、QQ/微信式全消息引用回复、自由调序 N 人接力串联、一键全员并行交叉评审、**中途随时拉新模型进群读历史** |
| **大文件处理** | 动辄触发模型 10MB/20MB 附件上限报错 | **智能附件路由**：小图原生多模态直传，大文件（100MB+）与本地文件夹**零拷贝路径直读** |
| **语音协作** | 仅单模型文字转语音 | **动态 N 人实时语音舞台**：自动适配群人数、独立神经音色，内置 OpenAI Realtime & Gemini Live 原生音到音桥 |
| **桌面原生手感** | 网页套壳卡顿、无动画、无窗口记忆 | **Win32 `WM_NCCALCSIZE` 子类化**：Windows 11 原生缩起/还原/最大化动画、任务栏点击来回切换、窗口位置与尺寸持久化记忆 |

---

## 多维度核心能力全景

### 1. 工程化多智能体并行开发工作台（`v2.0.0` 重磅升级）

- **可选 Git Worktree 隔离分支并行模式（`🌿 Worktree 隔离`）**：
  - 点击工作区栏的 `🌿 Worktree 隔离` 一键开启：每位智能体自动拥有独立的 `git worktree` 与独立分支（`aether/<room>/<engine>`，统一存放在 `<data_dir>/worktrees` 不污染主仓库），多名伙伴同时改代码 **100% 零文件覆盖冲突**；
  - 右侧 Diff 面板可按智能体自由切换审查各自独立分支的完整改动（含未追踪新增文件），确认无误后一键 **「合并回主分支」**（遇冲突自动 `git merge --abort` 绝不破坏主分支工作区），不满意也可一键 **「清理分支」**。
- **交互式行级 Diff 代码审查与批量派发修改**：
  - 告别只读文本 Diff：每处改动按文件卡片展示增删行统计与真实行号，悬停任意代码行点击 `+` 即可插入行内评审批注（如 `请校验空指针`）；支持攒齐多条 `file:line` 批注后指定 `@某伙伴` 或发给全员一键精准修改。
- **右侧集成工作区终端（`终端`）**：
  - 无需切出应用即可在主工作区或任意智能体 Worktree 分支内直接运行 `git` / `pytest` / `npm` / `python` 等命令，支持实时 UTF-8 流式输出、一键中止、历史命令 `↑`/`↓` 回溯以及一键把报错日志回传给群内智能体联调排错。
- **项目长期记忆（`记忆 · MEMORY.md`）**：
  - 按工作区持久化记录技术栈规范、目录约定、构建测试命令与历史避坑指南；非空时自动注入各引擎新对话上下文，留空时 **0 额外 token 开销**。
- **内置浏览器 Design Mode 视觉元素拾取**：
  - 在右侧内置浏览器预览本地前端（如 `localhost:3000` / `5173`）时开启 **「Design Mode」**，悬停任意页面元素实时高亮并显示尺寸与选择器，点击即捕获精准 CSS 选择器、计算样式与精简 HTML 附着到输入框，直接告诉伙伴「把这个按钮圆角改成 12px」。

### 2. 本地优先远程控制、手机扫码随身掌控与无头服务端

- **100% 本地优先，零第三方云中转**：聊天历史、本地代码、账号凭据与密钥完全留在您自己的主机上，不经过任何外部云同步服务器；
- **桌面端按需局域网远程连入（顶栏 📱 图标）**：默认关闭且零开放端口；开启后按需监听局域网端口并纯本地离线生成加密配对二维码（ISO/IEC 18004），手机 / iPad / Mac 浏览器扫码即通过 `HttpOnly` Cookie 安全连入（支持添加到手机主屏幕作为 **PWA 独立应用**，窄屏自动切换为抽屉式侧边栏），随时随地查看长任务进度、审批权限、实时插队引导或一键 **「重置配对码」** 踢掉旧设备；
- **24 小时无头服务端模式（`Aether --serve`）**：支持在云服务器或家中常开主力机上执行 `Aether --serve --port 18765`，终端直接打印配对链接与离线 ASCII 二维码，配合局域网 / Tailscale / WireGuard 即可跨设备跨平台全天候接入。

### 3. 六大 AI 引擎接入维度

| 引擎 | 定位与专长 | 接入协议与登录方式 | 模型 / 权限粒度 |
|---|---|---|---|
| **Codex** | 工程编码、算法推导、代码重构、终端实测 | 本机 `codex.exe app-server --stdio`（独立 `CODEX_HOME` 多 ChatGPT 账号 / OpenAI API Key / Sub2API 中转，`ephemeral` 零污染隔离） | 独立模型、推理强度（含 Fast/Effort/持续）、原生审批与沙盒权限 |
| **Antigravity** | 方案规划、深度调研、论文排版、多模态创作 | 主号直连本机 `agy.exe acp --stdio`；辅号支持 **WSL 2 官方原生独立沙盒（无限 Pro/Ultra 常驻、免反代、零干扰桌面版）** / Gemini API Key BYOK / Sub2API 兼容中转 | 独立模型、思考强度、原生权限模式 |
| **Claude Code** | 深度架构分析、精细代码审查与长上下文写作 | **官方账号浏览器 OAuth 登录（`claude auth login` 自动识别本机已登态、`--no-session-persistence` 零污染实时流）** / Anthropic 官方 API / 兼容网关 | 独立配置模型、5 档推理强度（Low → Max）与在线连通实测 |
| **Muse** | Meta 长上下文工程推理与多步仓库自治（Muse Spark / Wonder / Ember） | **Meta 官方账号浏览器 OAuth 登录（内置一键安装官方 CLI 并拉起 `muse login`，`--no-session-log` 零污染实时 JSONL 流）** / Meta Model 官方 API / Sub2API 兼容网关 | 独立模型切换 + 6 档 `reasoning_effort`（Minimal → Max）与实时步骤/工具流 |
| **DeepSeek Harness** | DeepSeek V4 Pro / V4.1 Flash 深度推理与逻辑校验 | 官方 API Key（国内直连自动绕过代理，自动同步 `/models` 实时模型列表）/ 本地 CLI / 兼容网关 | 完整折叠展示 `reasoning_content` 思考链与实际响应模型徽章 |
| **豆包（Doubao）** | 火山方舟 Seed 2.1 / 2.0 中文创作与快速应答 | 火山方舟官方接入点（`ep-...`）/ 兼容网关（自动同步 `/models` 列表） | 独立模型切换与自定义 Base URL 实测 |

### 4. 多账号池、WSL 2 原生隔离与多维额度智能切换

- **Antigravity WSL 2 官方原生多账号独立隔离沙盒（`v1.1.1+` 核心能力）**：
  - **为什么需要它？** 官方 Windows 版 `agy.exe` 在同一 Windows 用户下共用全局凭据管理器槽位，导致直接登第二个号会覆盖本机 Antigravity 桌面版、重启后全槽串号；而第三方反代又容易触发严格封号风控。
  - **星屿的原生解法**：在安装数据目录下（`<InstallDir>\data\wsl\Aether-Sandbox`，不占 C 盘）**一键自动部署**精简 Debian 12 沙盒与经 SHA512 校验的 Google 官方 Linux 版 `agy`：
    - 每新增一个 Antigravity 辅号槽，自动分配独立 Linux 用户（`aether_<id>`）与按 UID 隔离的 `gnome-keyring` 密钥环——**支持无限个官方 Pro / Ultra 账号永久常驻，软件热更、重启电脑均不掉登录、绝不覆盖本机 Windows 桌面版**；
    - **免防火墙多路复用代理桥（`WslProxyBridge`）**：单进程二进制复用通道，自动读取 Windows 系统代理（Clash / v2rayN 等）并透明桥接进 WSL，**免改 Windows 防火墙、免管理员权限、免改 `.wslconfig`、免开 TUN/Allow-LAN**；
    - **无缝跨盘读写工作区**：自动双向映射 Windows 路径与 `/mnt/<drive>/...`，直接无障碍读写本机中文路径工作区与附件；
    - **跨设备一键引导**：已有 WSL 2 的电脑点击「一键初始化隔离环境」全自动完成；未启用 WSL 2 的新电脑内置「一键启用 WSL 2」官方 UAC 引导（也可完全不开 WSL 2，不影响其余功能）；彻底卸载清除数据时自动注销沙盒无残留。
- **全六大引擎统一多账号隔离方案（无需千篇一律装 WSL 2）**：
  1. **Codex（Windows 原生）**：每个槽位独立 `CODEX_HOME` + `-c cli_auth_credentials_store="file"` 纯文件隔离，支持 ChatGPT 账号 / OpenAI API Key / Sub2API 中转，零干扰 Codex 桌面端；
  2. **Claude Code（Windows 原生）**：每个辅号槽位独立 `CLAUDE_CONFIG_DIR` 目录隔离（无需 WSL 2），支持多 Claude Pro/Max 账号同时在线、Anthropic API Key 与 Sub2API 中转；
  3. **Muse（Windows 原生）**：每个辅号槽位独立 `XDG_CONFIG_HOME` + `MUSE_AUTH_PATH` 隔离（无需 WSL 2），支持多 Meta 官方账号同时在线、Meta Model API Key 与 Sub2API 中转，并自动探测 `muse usage` 配额；
  4. **DeepSeek Harness & 豆包（Windows 原生）**：多组官方 API Key（DeepSeek 自动直连实测 `/user/balance` 人民币/美元实时余额，豆包每槽支持独立方舟 `ep-...` 接入点）+ Sub2API / 兼容中转池，低于余额下限或遇 402/429 自动无缝切换；
  5. **Antigravity（内置 WSL 2 沙盒）**：仅 Antigravity 因官方 Windows `agy.exe` 硬编码共享全局凭据管理器而采用内置 WSL 2 沙盒实现无限官方 Pro/Ultra 多号零干扰常驻，主号直连桌面版，辅号同时保留 BYOK Gemini API Key 与 Sub2API 中转；
  6. **四大官方 CLI 弹窗内一键安装（实时大小 / 进度条 / 网速 / ETA）**：当本机未检测到 `agy.exe`、`codex.exe`、`claude.exe` 或 `Muse Code CLI` 时，直接在弹窗顶部一键下载官方校验包（支持取消、SHA-256/512 校验与随时更新重装），全程实时展示已下载/总大小（MB）、百分比进度条、实时网速与预计剩余时间，装完自动拉起官方登录。
- **三维度独立阈值监控（自动适配 Pro 与 Ultra 差异）**：
  - **5 小时 / 短周期额度下限**（默认 `10%`）：对 Pro / Plus 等含短周期限额的订阅自动生效；对无 5h 限额的 **Ultra / Team** 订阅自动跳过、只判定周额度，绝不误切；
  - **周额度 / 长周期额度下限**（默认 `10%`）：覆盖全部含周/长周期配额的订阅账号；
  - **API / 中转余额下限**（默认 `$1.00`）：自动探测 Sub2API / OneAPI / NewAPI / OpenAI / DeepSeek 等主流接口的实时剩余余额并在侧边栏与账号卡片直观展示；
  - 任一维度触达下限或遇 `429` / `402` 限流时支持自动无缝切换，也可关闭自动开关改用**纯手动按需热切**（防高频切换风控）。
- **自定义 `★ 主账号`、切号不停工自动续跑与防误触**：
  - 支持将任意槽位设为 **`★ 主账号`**（余量高者优先，同额优先主账号）；切号不仅自动注入最近 **40 条完整群聊上下文**，在**长任务执行中途触发限流自动切号或手动切号时**还会自动打包当前步骤清单、已完成操作、推理发现与草稿快照交由新账号**免人工引导无缝续跑**，绝不打断或重头来过；
  - 弹窗采用**整页统一平滑滚动**（无嵌套小滚框），点击独立登录、校验授权码、切换与刷新均带实时加载旋转指示；登录完成自动收起授权面板；点击「退出」或「删除」时**自动平滑滚屏至红色二次确认栏完全可见**，彻底防误触。

### 5. 群聊协作、零阻塞提速、独立并行通道与全消息引用维度

- **按智能体独立并行通道（忙碌自动避让 · 合一发送中止键 · 可删改队列）**：
  - **Antigravity 同款合一变形按钮**：有成员运行且输入框为空时显示中止（`■`），开始打字或贴入附件即瞬间变为发送（`↑`）；
  - **忙碌自动避让（省掉反复 `@`）**：当部分伙伴在跑长任务、部分伙伴已空闲时，直接打字回车默认仅发给空闲伙伴，**自动免打扰运行中的成员**；输入框底栏实时预览「将发给谁」，点击 `[+ 加入排队]` 即可一键捎带忙碌成员；
  - **可编辑 / 可撤回 / 可实时引导的预发队列**：明确发给忙碌伙伴（或全员皆忙）的消息会落入输入框上方紧凑的待发队列条，执行前随时可在线改字、一键撤回，对运行中的 Codex 还可点 `⚡ 实时引导` 通过原生 `turn/steer` 立即注入；
  - **三档「思绪共享」开关（默认保持思考纯净）**：支持 `纯净 · 同步态势`（默认：仅同步 1～2 行纯客观步骤与涉及文件，防冲突、便统合、零思绪污染）、`思绪摘要共享`（纯本地 0ms 提取每人 ≤300 字核心思路互鉴，交叉评审自动盲评）与 `完全隔离`；且全面解除单轮 10 分钟硬超时，支持 **24 小时+ 连续自治任务**。
- **零阻塞瞬间启动（彻底消除首字延迟）**：
  - 账号健康判定改为 `< 0.1ms` 内存快照无阻塞判定，过期的配额快照全部改为后台异步刷新，不再卡住 Codex / Antigravity 开局思考；
  - `AntigravityAdapter` 内置会话级 `(model, effort, mode)` 配置缓存，参数未变时直接跳过冗余配置 RPC，全员并行提问瞬间同步起跑。
- **精简高效的双模式协作 + 三档思绪共享 + 排队/实时引导双轨编排**：
  - **自然并行（默认）**：群内成员 0ms 同步启动思考、先就绪先发言；部分伙伴忙碌时自动开启**「忙碌自动避让」**（不敲 `@` 默认仅发给空闲伙伴，底栏实时预告去向并可一键 `[+ 加入排队]`）；
  - **接力串联（动态 N 人自由调序）**：自动适配当前群聊实际成员数（2–5 人，邀请/移出成员自动同步），顶部展开可视化「接力顺序」栏（`① 首发 → ② 深化 → ③ 收口`），支持**点击左右箭头或拖拽卡片自由调序**并按群独立持久化；
  - **三档「思绪共享」开关（顶栏自带详细说明卡片）**：默认 **`纯净 · 同步态势`**（仅同步 1～2 行客观步骤与改动文件防冲突，保持思考 100% 干净）；可选 **`思绪摘要共享`**（纯本地 0ms 提取 ≤280 字核心推理脉络，交叉评审自动屏蔽盲评）或 **`完全隔离`**；
  - **排队 vs 原生「⚡ 实时引导 / 插队」（Antigravity & Codex 均原生支持）**：发给忙碌伙伴的消息默认留在可编辑（编辑时自动防抢发锁定）、可撤回的待发队列条，等当前任务完成后再读；如需插队，可点击 **`⚡ 实时引导`** 自由选择引导单个、多个或全部运行中伙伴，让它们**边做手头任务边吸收新要求**（不丢原进度）；
  - **定向气泡标注（伙伴可见不越权）**：定向请求在用户气泡顶部清晰标注 `定向给 [伙伴] · 其他伙伴仅可见`，其余群友共享上下文但不会误执行；
  - **一键全员并行交叉评审**：顶栏点击评审图标，群内全部成员同步以只读模式独立盲评找漏洞，互不盲从且速度翻倍。
- **全消息 + 自由划词「复制 · ↩ 选段引用 · 💬 原地询问」**：
  - 任意智能体回复、用户消息、思考抽屉、代码块与工具详情中的**任何字句均可自由鼠标划词选中**（原生 `Ctrl+C` 与右键复制全畅通）；
  - 划词后自动浮现 Antigravity 同款悬浮操作条，一键 **`复制`**、**`↩ 引用`**（精准只引用选中片段并在气泡中标注 `选段` / `思考选段`，点击仍可回跳定位原消息）或 **`💬 询问`**（原地弹出快捷追问条，支持选定 `@伙伴` 或一键 **`直接解释`**）；整段消息依然保留 `复制` 与 `↩ 引用` 快捷操作。
- **随时中途邀请新模型（`+ 邀请成员`）**：在任意单聊或群聊中随时拉入新伙伴或移出成员，自动插入居中系统提示、同步最近 **40 条完整群聊历史**，并自动更新该群的接力顺序。
- **原生级信息密度与可观测性**：
  - 思考过程（Thinking）与工具调用（Tool Calls）默认**折叠收起**，点开可逐条查看执行细节；
  - 切换模型、推理强度、权限或账号时自动插入居中提示分割线；本地路径胶囊支持左键资源管理器定位 / 右键默认程序打开。

### 6. 动态多人 Live 实时语音维度

- **随群人数自适应**：单聊自动呈现 2 人连线舞台，3–5+ 人群聊自动展开对应数量的呼吸灯声波球与独立音色选择器。
- **双模式低延迟语音**：
  - **极速神经语音模式（开箱即用）**：纯浏览器 16kHz WAV 录音（免装 `ffmpeg`）+ 自动人声感应（VAD）或按键说话 + 随时语音打断（Barge-in）+ 8 种高自然度中文神经音色自由分配；
  - **原生 Audio-to-Audio 模式（可选）**：内置 `/ws/live` WebSocket 桥接，直连 **OpenAI Realtime** 与 **Gemini Live (`BidiGenerateContent`)** 实现 ~300ms 原生音到音对话。

### 7. Windows / macOS / Linux 三端原生跨平台打磨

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
        E2["Antigravity Adapter<br/>agy.exe acp + WSL 2 Aether-Sandbox 多用户密钥环 + WslProxyBridge"]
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
| **Tier 1 · 极速微补丁** | `Aether-HotPatch-x.y.z.zip` | **~195 KB** | 常规前端界面与后端 Python 逻辑升级（`core_fingerprint` 一致，覆盖 95% 日常更新） | **下载 < 0.3s + 重启 ~2s** |
| **Tier 2 · 增量核心包** | `Aether-Patch-x.y.z.zip` | **~9.5 MB** | 启动器 `launch.pyw` 变动但底层依赖不变（`deps_fingerprint` 一致） | **下载 ~2–4s + 重启 ~2s** |
| **Tier 3 · 完整安装包** | `Aether-Setup-x.y.z.exe` | **~48.6 MB** | 全新电脑首次安装，或新增了 Python / C 扩展底层依赖 | **24 线程多源聚合满速 + 静默原地升级** |

- **24 线程多源聚合抢片（Swarm Work-Stealing）**：并行测速 `edgeone.gh-proxy.org`、`hk.gh-proxy.org`、`ghfast.top`、`gh-proxy.com`（国内镜像自动绕过代理）与本机系统代理直连（自动读取 Windows 注册表代理），自动剔除慢节点并按实测带宽动态抢占分片。
- **零缓存残留 & 双次 SHA-256 校验**：内置静态资源 `Cache-Control: no-store` 与 `?v=APP_VERSION` 强制刷新，搭配原生 `robocopy` 原子合并与双次 SHA-256 核验，确保热更 100% 可靠。

---

## 安装与上手

### 1. 全平台一键下载（Windows / macOS / Linux）

前往 [Releases 页面](https://github.com/Lyrics-Kirito/aether-desk/releases/latest) 按您的操作系统下载最新版 **`v2.0.0`** 完整独立发行包（均已完整内嵌 Python 3.12 运行时与全部依赖，**无需安装 Python 或 Node.js**）：

| 操作系统 | 下载产物 | 说明与启动方式 |
|---|---|---|
| **Windows 10 / 11 (x64)** | **`Aether-Setup-2.0.0.exe`** | 双击按中文向导安装，内嵌完整运行环境、自包含 `data\` / `workspace\`、三层极速在线热更新与全中文卸载向导 |
| **macOS (Apple Silicon arm64)** | **`Aether-2.0.0-macos-arm64.dmg`**（或本机执行 `python scripts/build_unix.py`） | 打开 `.dmg` 拖入 `Applications` 即可使用原生 WKWebView 桌面端（数据自动存放在 `~/Library/Application Support/Aether`）；也可在 Mac 源码目录直接执行 `python scripts/build_unix.py` 一键出包 |
| **Linux (x86_64)** | **`Aether-2.0.0-linux-x86_64.tar.gz`**（或本机执行 `python scripts/build_unix.py`） | 解压后运行 `./Aether` 启动桌面版，或运行 `./aether-serve.sh` 启动 24h 无头服务端（支持手机扫码 PWA 接入） |
| **iOS / Android / 平板远程随身用** | **免装 App（扫码即用 PWA）** | 在桌面端顶栏点击 📱 开启远程连入并扫码，即可在手机浏览器中随身掌控，并可「添加到主屏幕」作为独立应用 |

> **关于 Windows 11 首次运行安全提示说明**：
> - 本项目为独立开源编译，尚未购买商业代码签名证书。若遇到蓝色 **SmartScreen** 弹窗，点击 **「更多信息」→「仍要运行」** 即可；
> - 若全新 Windows 11 系统开启了严格的 **「智能应用控制（Smart App Control）」**（默认拦截所有未购商业签名的 `.exe` 且不提供运行按钮），可在 **Windows 安全中心 → 应用和浏览器控制 → 智能应用控制设置** 中关闭后再安装（Microsoft Defender 杀毒与标准 SmartScreen 防护仍正常生效）。

> **24 小时无头服务端 / 跨设备远程启动命令**：
> ```bash
> # Windows / macOS / Linux 均支持无头服务端模式（终端自动打印配对链接与离线 ASCII 二维码）
> Aether --serve --host 0.0.0.0 --port 18765
> # 或源码启动：
> python launch.pyw serve --port 18765
> ```

### 2. 全新电脑兼容性与零门槛上手速查

| 使用场景 | 需要额外装其他软件 / WSL 2 吗？ | 上手方式 |
|---|---|---|
| **软件本体 + DeepSeek / 豆包 / 各类 API Key / Sub2API 中转** | **零额外依赖（无需 WSL 2、无需 Python）** | 装完星屿直接打开，在左下角填入 Key 或中转地址即可开聊 |
| **Antigravity 多官方 Pro/Ultra 账号常驻（WSL 2 原生隔离）** | 仅需启用 Windows 官方 WSL 2（**无需单独装 Antigravity 桌面版**） | 在 Antigravity 弹窗点「一键初始化隔离环境」自动装好官方 Linux `agy`，各辅号点「🔒 独立登录 (WSL2)」即可永久常驻 |
| **Antigravity Windows 原生主号** | 需本机装有官方 Antigravity（含 `agy.exe`） | 启动自动桥接本机主号并监控 5h / 周额度，与辅号沙盒互不干扰 |
| **Codex 多官方 ChatGPT 账号隔离** | 需本机装有官方 Codex CLI（`codex.exe`），**无需 WSL 2** | 左侧 Codex 卡片直接添加任意数量辅号，走独立 `CODEX_HOME` 文件隔离 |
| **国内网络环境** | 需运行常用本地代理（如 Clash / v2rayN） | 星屿自动读取 Windows 系统代理，WSL 2 沙盒同步通过内置免防火墙代理桥直通 |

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
├── launch.pyw                 # 跨平台启动器（Win11 DWM 无边框 / macOS WKWebView / Linux WebKitGTK / `--serve` 无头服务端）
├── requirements.txt           # 跨平台 Python 运行依赖清单
├── backend/
│   ├── server.py              # FastAPI HTTP & WebSocket 接口主服务（含远程配对鉴权中间件）
│   ├── platform_compat.py     # Windows / macOS / Linux 跨平台兼容层（代理/文件定位/Shell/LAN IP）
│   ├── worktree_mgr.py        # Git Worktree 隔离分支管理、MEMORY.md 长期记忆与实时流式终端
│   ├── remote_access.py       # 纯 Python 离线 QR 编码器（ISO/IEC 18004）与按需 LAN 远程安全配对服务
│   ├── browser_proxy.py       # 内置浏览器 Design Mode 代理与可视化元素拾取注入脚本
│   ├── coordinator.py         # 多智能体并发协作、Worktree 路由、MEMORY 注入、40 条上下文续接与自动故障转移
│   ├── account_pool.py        # 全六大引擎统一多账号隔离池（5h/周/余额三维判定、★主账号调度）
│   ├── cli_installer.py       # 四大官方 CLI 跨平台 16 线程并行下载、SHA 校验与一键安装
│   ├── wsl_agy.py             # Antigravity WSL 2 原生沙盒管理、多用户密钥环隔离与免防火墙代理桥（Windows）
│   ├── codex_adapter.py       # Codex 原生 app-server JSON-RPC 适配（ephemeral + CODEX_HOME file 隔离）
│   ├── agy_adapter.py         # Antigravity 原生 ACP 适配（本机 + WSL 2 双引擎无缝路由）
│   ├── extra_engines.py       # Claude Code / Muse / DeepSeek Harness / 豆包统一适配与模型实时同步
│   ├── voice.py               # 按需懒加载神经语音 TTS & STT 引擎
│   ├── live_realtime.py       # OpenAI Realtime + Gemini Live 原生音到音 WebSocket 桥
│   ├── attachments.py         # 智能附件路由器（小图内联 / 大文件本地零拷贝直读）
│   ├── updater.py             # 后台静默下载 + 24 线程多源聚合 + 跨平台三层热更新引擎
│   ├── paths.py               # 跨平台数据与工作区路径管理（支持 AETHER_DATA_DIR 覆盖）
│   ├── store.py               # SQLite WAL 会话、消息与策略持久化
│   └── version.py             # 版本号与官方更新线路配置
├── frontend/
│   ├── index.html             # 统一顶栏 + 可拖拽三栏工作台 + Worktree/Diff/终端/记忆/语音/远程配对
│   ├── styles.css             # Obsidian Dark / Paper Light + Mobile PWA 响应式样式
│   ├── app.js                 # 前端状态机、WebSocket 实时流、行级 Diff 批注、终端与视觉拾取交互
│   ├── manifest.json          # PWA 应用清单（支持添加至手机主屏幕）
│   └── favicon.svg / aether.ico
├── packaging/
│   ├── Aether.spec            # 跨平台 PyInstaller 打包配置（Windows .exe / macOS .app / Linux）
│   ├── AetherSetup.iss        # Inno Setup 唯一安装、跨盘迁移、静默重启与中文卸载脚本
│   └── github-release-workflow.yml # GitHub Actions 3-OS 自动编译模板（放入 .github/workflows/ 即可自动产出 macOS & Linux 包）
├── scripts/
│   ├── build_release.ps1      # Windows 三层产物一键编译、旧包自动清理与 SHA-256 清单生成
│   └── build_unix.py          # macOS (.dmg / .zip) 与 Linux (.tar.gz) 自动化独立打包脚本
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

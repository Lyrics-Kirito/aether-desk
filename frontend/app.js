/* 星屿 · Aether — Frameless Native Desktop + Multi-Agent Modals + Three-Party Live Voice */

const SVG = {
  codex: `<svg class="svg-15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7.5 4.33v8.66L12 20.33 4.5 16V7.33L12 3z"/><circle cx="12" cy="11.66" r="2.5"/></svg>`,
  agy: `<svg class="svg-15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.6 6.4L21 12l-6.4 2.6L12 21l-2.6-6.4L3 12l6.4-2.6L12 3z"/></svg>`,
  claude: `<svg class="svg-14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round"><path d="M12 3v18M3 12h18M5.6 5.6l12.8 12.8M18.4 5.6 5.6 18.4"/></svg>`,
  muse: `<svg class="svg-14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.5 15.2 9 21.5 12l-6.3 3L12 21.5 8.8 15 2.5 12l6.3-3L12 2.5Z"/><circle cx="12" cy="12" r="2.1"/></svg>`,
  deepseek: `<svg class="svg-14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8"/><path d="M8 14c1.5-2.5 3.5-4 8-5-1 4.5-2.5 6.5-5 8"/></svg>`,
  doubao: `<svg class="svg-14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4c4.5 0 8 3.6 8 8s-3.5 8-8 8-8-3.6-8-8 3.5-8 8-8Z"/><path d="M9 11.5c1-1.5 2-1.5 3 0s2 1.5 3 0"/></svg>`,
  group: `<svg class="svg-14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="12" r="5"/><circle cx="15" cy="12" r="5"/></svg>`,
  cube: `<svg class="svg-14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>`,
  chev: `<svg class="svg-13 drawer-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>`,
  file: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/></svg>`,
  folder: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13c0 1.1.9 2 2 2Z"/></svg>`,
  copy: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>`,
  reply: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 14 4 9 9 4"/><path d="M20 20v-7a4 4 0 0 0-4-4H4"/></svg>`,
  forward: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 10 20 15 15 20"/><path d="M4 4v7a4 4 0 0 0 4 4h12"/></svg>`,
  chevLeft: `<svg class="svg-12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>`,
  chevRight: `<svg class="svg-12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>`,
  close: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>`,
  refresh: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36L21 8"/><path d="M21 3v5h-5"/></svg>`,
  send: `<svg class="svg-16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="m5 12 7-7 7 7"/></svg>`,
  stop: `<svg class="svg-14" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>`,
  ask: `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M9.5 9.5h5"/><path d="M9.5 12.5h3"/></svg>`,
};

// Extensible 6-agent registry (all support native login/CLI + official API + Sub2API/compatible gateway!)
const AGENT_REGISTRY = [
  {
    id: "codex",
    name: "Codex",
    desc: "工程编码、算法推导、代码重构与终端验证",
    icon: SVG.codex,
    cls: "codex",
    builtin: true,
  },
  {
    id: "antigravity",
    name: "Antigravity",
    desc: "方案规划、深度调研、学术文档排版与多模态创作",
    icon: SVG.agy,
    cls: "agy",
    builtin: true,
  },
  {
    id: "claude",
    name: "Claude Code",
    desc: "原生 OAuth 登录 / Anthropic API / Sub2API 兼容网关",
    icon: SVG.claude,
    cls: "claude",
    builtin: false,
  },
  {
    id: "muse",
    name: "Muse",
    desc: "Meta Muse Code CLI / Muse Spark 1.3 · Wonder · Ember / 兼容网关",
    icon: SVG.muse,
    cls: "muse",
    builtin: false,
  },
  {
    id: "deepseek",
    name: "DeepSeek Harness",
    desc: "DeepSeek V4 Pro / Flash · 自动同步官方 API 与兼容网关模型",
    icon: SVG.deepseek,
    cls: "deepseek",
    builtin: false,
  },
  {
    id: "doubao",
    name: "豆包",
    desc: "火山方舟 Seed 2.1 / 接入点 · 自动同步官方与兼容网关模型",
    icon: SVG.doubao,
    cls: "doubao",
    builtin: false,
  },
];

function agentMeta(id) {
  return AGENT_REGISTRY.find((x) => x.id === id) || { id, name: id, icon: SVG.group, cls: "agy" };
}

// Daily rotating curated prompt suggestions tailored to Codex & Antigravity's native strengths
const SUGGESTION_POOLS = {
  group: [
    { label: "梳理当前目录代码与架构", prompt: "请一起看看当前工作区目录，梳理核心结构并指出最值得优化的地方。" },
    { label: "对比两套技术方案优劣", prompt: "我有一个设计问题想听听你们各自不同的视角，我们先聊清楚背景再一起权衡方案。" },
    { label: "排查报错根因并给出修复", prompt: "帮我定位一个棘手的报错或性能瓶颈，各自给出排查思路并交叉确认根因。" },
    { label: "构思文档大纲并打磨内容", prompt: "我想撰写一份结构严谨的技术报告或论文段落，请一起帮我梳理逻辑框架并打磨表达。" },
    { label: "编写实验脚本与结果分析", prompt: "需要写一个数据处理或仿真脚本，并生成清晰的结论说明，请一起商议最佳实现方式。" },
    { label: "审查最近改动与边界隐患", prompt: "帮我检查当前工作区最近的变更，重点关注潜在逻辑漏洞、边界条件和可维护性。" },
    { label: "拆解复杂任务的推进路径", prompt: "我手头有一个偏复杂的目标，想请你们从不同角度帮我拆解成清晰可落地的步骤。" },
    { label: "研读本地资料并提炼要点", prompt: "等会儿我发一份本地文件进来，请帮我一起通读、提炼核心结论并核对关键细节。" },
    { label: "设计模块接口与测试用例", prompt: "帮我共同设计一套简洁清晰的模块接口，顺手补齐关键边界场景的验证思路。" },
  ],
  codex: [
    { label: "审查当前代码与潜在 Bug", prompt: "请检查当前工作区里的主要代码文件，帮我找出潜在的边界 Bug 和重构建议。" },
    { label: "优化一段关键算法性能", prompt: "我想优化一段核心计算逻辑的速度与内存占用，待会儿贴给你一起分析。" },
    { label: "编写自动化测试与验证脚本", prompt: "帮我针对当前项目的核心流程设计一套可靠的自动化验证脚本。" },
    { label: "梳理 Git 变更并生成说明", prompt: "请帮我查看当前仓库的变更记录，整理出一份清晰的改动摘要。" },
    { label: "定位命令行报错根因", prompt: "我遇到一个运行期报错，想请你帮我顺着调用链定位根因并给出最小改动修复。" },
    { label: "搭建一个干净的工程脚手架", prompt: "帮我在当前工作区规划并初始化一个结构清晰、易扩展的新项目骨架。" },
  ],
  antigravity: [
    { label: "调研前沿资料并形成综述", prompt: "我想深入了解一个技术主题，请帮我调研整理一份条理清晰的对比综述。" },
    { label: "打磨学术论文结构与表达", prompt: "我有一篇中文论文或技术文档需要润色结构、核对逻辑衔接，我们一步步来优化。" },
    { label: "头脑风暴产品与界面设计", prompt: "我想构思一个新工具或交互体验，请帮我一起发散方案并梳理核心用户体验。" },
    { label: "整理日程思路与阶段规划", prompt: "帮我把接下来一周的重点研究和开发任务拆解成一份松紧得当的推进清单。" },
    { label: "制作清晰的架构图与说明", prompt: "请结合当前工作区的内容，帮我提炼出一份图文并茂的系统架构说明。" },
    { label: "深度解读长文档核心观点", prompt: "我准备发一份资料给你，请帮我快速抓住主线、梳理争议点并给出延展思考。" },
  ],
};

const state = {
  rooms: [],
  roomCache: new Map(),
  selectRoomSeq: 0,
  rightDrawerLoadTimer: null,
  activeRoomId: null,
  activeRoom: null,
  messages: [],
  engines: { codex: null, antigravity: null, claude: null, muse: null, deepseek: null, doubao: null },
  accountPools: { antigravity: null, codex: null, claude: null, muse: null, deepseek: null, doubao: null },
  cliInstallers: { antigravity: null, codex: null, claude: null, muse: null },
  engineModalOpen: null,
  enginesInitialized: false,
  enginesRefreshing: false,
  refreshHintTimer: null,
  wslStatus: null,
  wslPendingLogins: {},
  voiceConfig: { neural_voices: [], default_voices: {}, realtime: null },
  selectedVoices: {
    codex: localStorage.getItem("aether_voice_codex") || "zh-CN-YunxiNeural",
    antigravity: localStorage.getItem("aether_voice_antigravity") || localStorage.getItem("aether_voice_agy") || "zh-CN-XiaoxiaoNeural",
    claude: localStorage.getItem("aether_voice_claude") || "zh-CN-XiaochenNeural",
    muse: localStorage.getItem("aether_voice_muse") || "zh-CN-YunjianNeural",
    deepseek: localStorage.getItem("aether_voice_deepseek") || "zh-CN-YunyangNeural",
    doubao: localStorage.getItem("aether_voice_doubao") || "zh-CN-XiaoyiNeural",
    native_codex: localStorage.getItem("aether_nvoice_codex") || "ash",
    native_antigravity: localStorage.getItem("aether_nvoice_agy") || "Aoede",
  },
  pendingAttachments: [],
  pendingReply: null,
  crossReviewMode: false,
  crossReviewTargets: new Set(),
  relayDragIndex: -1,
  pendingApprovals: [],
  busyEngines: [],
  queuedEngines: {},
  queueItems: [],
  extraQueuedTargets: new Set(),
  editingQueueId: null,
  openSteerPopoverId: null,
  steerPickerChecks: {},
  openHeaderMenu: null,
  selectionCtx: null,
  soundEnabled: true,
  ws: null,
  navHistory: [],
  navIndex: -1,
  suggestionOffset: 0,
  stickToBottom: true,
  updateState: null,
  updateModalOpen: false,
  updateNotifiedVersion: "",
  platform: { os: "windows", arch: "x64", supports_wsl: true },
  worktreesInfo: { is_git: false, has_head: false, worktrees: [], worktree_mode: false },
  activeWorktreeTarget: "main",
  diffNotes: [],
  openDiffNoteKey: null,
  designMode: false,
  designPicks: [],
  remoteStatus: null,
  remoteModalOpen: false,
  termCmdHistory: [],
  termCmdIdx: -1,
  termRunning: false,
  termRawText: "",
  paneWidths: {
    left: Math.max(260, Number(localStorage.getItem("aether_left_w")) || 260),
    right: Math.max(260, Number(localStorage.getItem("aether_right_w")) || 360),
  },
  // Composer WAV recorder
  wavRec: null,
  // Three-Party Live Voice Call state
  live: {
    active: false,
    nativeMode: false,
    nativeWs: null,
    playCtx: null,
    nextPlayTime: 0,
    mode: "vad", // 'vad' | 'ptt'
    muted: false,
    recordingManual: false,
    stream: null,
    audioCtx: null,
    procNode: null,
    vadSpeaking: false,
    vadPcm: [],
    vadSilenceMs: 0,
    vadSampleRate: 16000,
    ttsQueue: [],
    ttsPlaying: false,
    currentAudio: null,
    speakingEngine: null,
    msgSentOffsets: {},
  },
};

const $ = (id) => document.getElementById(id);

function getStoredRemoteSid() {
  try {
    return window.__AETHER_BOOT_SID || localStorage.getItem("aether_remote_sid") || "";
  } catch {
    return window.__AETHER_BOOT_SID || "";
  }
}

function getOrCreateClientUid() {
  try {
    if (window.AetherNative && typeof window.AetherNative.getClientId === "function") {
      const nid = String(window.AetherNative.getClientId() || "").trim();
      if (nid) return nid;
    }
  } catch {}
  try {
    let cid = localStorage.getItem("aether_device_uid") || "";
    if (!cid) {
      cid = "dev_" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
      localStorage.setItem("aether_device_uid", cid);
    }
    return cid;
  } catch {
    return "";
  }
}

function classifyHostUrlTransport(rawUrl) {
  try {
    const s = String(rawUrl || "").trim();
    if (!s) return "lan";
    const u = new URL(/^https?:\/\//i.test(s) ? s : `http://${s}`);
    const h = (u.hostname || "").toLowerCase();
    if (/\.(serveo\.net|serveousercontent\.com|trycloudflare\.com|lhr\.life|pinggy\.link)$/.test(h)) {
      return "tunnel";
    }
    if (/^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./.test(h)) {
      return "mesh";
    }
    if (/^(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|localhost$)/.test(h)) {
      return "lan";
    }
    return "mesh";
  } catch {
    return "lan";
  }
}

function transportBadgeHtml(mode, label = "", isFixedTunnel = false) {
  const txt = escapeHtml(label || (mode === "tunnel" ? "公网穿透" : mode === "mesh" ? "异地组网" : "局域网"));
  if (mode === "tunnel") {
    return `<span class="dev-mode-tag ${isFixedTunnel ? "tunnel-fixed" : "tunnel"}">🌐 ${txt}</span>`;
  }
  if (mode === "mesh") return `<span class="dev-mode-tag mesh">🔗 ${txt}</span>`;
  return `<span class="dev-mode-tag lan">🏠 ${txt}</span>`;
}

async function api(path, opts = {}) {
  const baseHeaders = opts.body instanceof FormData ? {} : { "Content-Type": "application/json" };
  const cid = getOrCreateClientUid();
  if (cid) {
    baseHeaders["X-Aether-Client-Id"] = cid;
  }
  const sid = getStoredRemoteSid();
  if (isRemoteWebClient()) {
    if (sid) {
      baseHeaders["X-Aether-Session"] = sid;
    }
    baseHeaders["serveo-skip-browser-warning"] = "true";
    baseHeaders["tunnl-skip-browser-warning"] = "true";
    baseHeaders["ngrok-skip-browser-warning"] = "true";
  }
  const mergedHeaders = { ...baseHeaders, ...(opts.headers || {}) };
  const res = await fetch(path, {
    credentials: "same-origin",
    ...opts,
    headers: mergedHeaders,
  });
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(txt || `HTTP ${res.status}`);
  }
  return res.json();
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg, ms = 3200) {
  const rack = $("toast-rack");
  const el = document.createElement("div");
  el.className = "toast-item";
  el.textContent = msg;
  rack.appendChild(el);
  setTimeout(() => el.remove(), ms);
}

// ---------- WAV 16kHz PCM Encoder (Pure JS, zero ffmpeg required!) ----------

function downsampleAndEncodeWav(floatChunks, inputRate, targetRate = 16000) {
  let totalLen = 0;
  for (const c of floatChunks) totalLen += c.length;
  const merged = new Float32Array(totalLen);
  let off = 0;
  for (const c of floatChunks) {
    merged.set(c, off);
    off += c.length;
  }
  const ratio = inputRate / targetRate;
  const outLen = Math.max(1, Math.round(merged.length / ratio));
  const pcm = new Int16Array(outLen);
  for (let i = 0; i < outLen; i++) {
    const idx = Math.min(merged.length - 1, Math.round(i * ratio));
    const s = Math.max(-1, Math.min(1, merged[idx]));
    pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  const buf = new ArrayBuffer(44 + pcm.length * 2);
  const view = new DataView(buf);
  const writeStr = (pos, str) => { for (let i = 0; i < str.length; i++) view.setUint8(pos + i, str.charCodeAt(i)); };
  writeStr(0, "RIFF");
  view.setUint32(4, 36 + pcm.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, targetRate, true);
  view.setUint32(28, targetRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, pcm.length * 2, true);
  let p = 44;
  for (let i = 0; i < pcm.length; i++, p += 2) view.setInt16(p, pcm[i], true);
  return new Blob([buf], { type: "audio/wav" });
}

// ---------- Markdown ----------

function renderMarkdown(md) {
  const codeBlocks = [];
  let text = escapeHtml(md || "");

  text = text.replace(/```([\w+-]*)\n([\s\S]*?)```/g, (_, lang, code) => {
    const idx = codeBlocks.length;
    codeBlocks.push(`
      <div class="code-block-wrap">
        <div class="code-block-head">
          <span>${lang || "code"}</span>
          <button class="code-copy-btn" data-copy-code="${idx}">复制</button>
        </div>
        <pre><code data-code-slot="${idx}">${code}</code></pre>
      </div>
    `);
    return `@@CODEBLOCK_${idx}@@`;
  });

  text = text.replace(/`([^`\n]+)`/g, (_, inner) => {
    if (/^[A-Za-z]:\\/.test(inner) || inner.startsWith("\\\\")) {
      const safe = inner.replace(/'/g, "&#39;");
      const shortName = inner.split("\\").pop() || inner;
      return `<span class="path-chip" data-path="${safe}" title="${safe}（左键在资源管理器中定位，右键直接打开）">${SVG.file} ${shortName}</span>`;
    }
    return `<code>${inner}</code>`;
  });

  text = text.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
  text = text.replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
  text = text.replace(/^### (.+)$/gm, "<h4>$1</h4>");
  text = text.replace(/^## (.+)$/gm, "<h3>$1</h3>");
  text = text.replace(/^&gt; (.+)$/gm, "<blockquote>$1</blockquote>");

  const blocks = text.split(/\n{2,}/).map((blk) => {
    const trimmed = blk.trim();
    if (!trimmed) return "";
    if (trimmed.startsWith("@@CODEBLOCK_") || trimmed.startsWith("<h") || trimmed.startsWith("<blockquote")) {
      return trimmed;
    }
    const lines = trimmed.split("\n");
    if (lines.every((l) => /^[-*•] /.test(l.trim()))) {
      return `<ul>${lines.map((l) => `<li>${l.trim().replace(/^[-*•] /, "")}</li>`).join("")}</ul>`;
    }
    if (lines.every((l) => /^\d+\.\s/.test(l.trim()))) {
      return `<ol>${lines.map((l) => `<li>${l.trim().replace(/^\d+\.\s/, "")}</li>`).join("")}</ol>`;
    }
    return `<p>${trimmed.replace(/\n/g, "<br/>")}</p>`;
  });

  let html = blocks.join("");
  codeBlocks.forEach((cb, i) => { html = html.replace(`@@CODEBLOCK_${i}@@`, cb); });
  return html;
}

// ---------- Audio Chime & Theme ----------

function playChime(kind) {
  if (!state.soundEnabled || state.live.active) return;
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);
    const freq = kind === "codex" ? 640 : kind === "antigravity" ? 520 : 840;
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(freq * 1.18, ctx.currentTime + 0.11);
    gain.gain.setValueAtTime(0.05, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.22);
    osc.start();
    osc.stop(ctx.currentTime + 0.24);
  } catch {}
}

function triggerDesktopNotify(evt) {
  playChime(evt.urgent ? "urgent" : evt.engine || "system");
  if (window.pywebview?.api?.notify_windows && (!document.hasFocus() || evt.urgent)) {
    window.pywebview.api.notify_windows(evt.title || "星屿 · Aether", evt.body || "", true);
  } else if ("Notification" in window && Notification.permission === "granted" && !document.hasFocus()) {
    new Notification(evt.title || "星屿 · Aether", { body: evt.body || "" });
  }
}

function isRemoteWebClient() {
  const h = (location.hostname || "").toLowerCase();
  return h !== "" && h !== "127.0.0.1" && h !== "localhost" && h !== "::1" && h !== "[::1]";
}

function getSystemTheme() {
  try {
    if (window.AetherNative && typeof window.AetherNative.isSystemLight === "function") {
      return window.AetherNative.isSystemLight() ? "light" : "dark";
    }
  } catch {}
  try {
    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      return "dark";
    }
  } catch {}
  return "light";
}

function applyTheme(theme, opts = {}) {
  const isLight = theme === "light";
  document.body.classList.toggle("light", isLight);
  $("icon-theme-sun").classList.toggle("hidden", !isLight);
  $("icon-theme-moon").classList.toggle("hidden", isLight);
  const mobThemeBtn = $("btn-mob-theme-drawer");
  if (mobThemeBtn) {
    mobThemeBtn.textContent = isLight ? "🌙" : "☀️";
    mobThemeBtn.title = isLight ? "切换为暗夜主题" : "切换为浅色主题";
  }
  const metaTheme = document.querySelector('meta[name="theme-color"]');
  if (metaTheme) metaTheme.setAttribute("content", isLight ? "#f7f7f5" : "#111214");
  try {
    localStorage.setItem("aether_theme", isLight ? "light" : "dark");
    if (opts && opts.manual) {
      localStorage.setItem("aether_theme_manual", isLight ? "light" : "dark");
    }
  } catch {}
  window.pywebview?.api?.set_titlebar_theme?.(!isLight);
  try { window.AetherNative?.setTheme?.(isLight); } catch {}
}

window.__aetherOnSystemThemeChange = function (isLight) {
  try {
    if (localStorage.getItem("aether_theme_manual")) return;
  } catch {}
  applyTheme(isLight ? "light" : "dark", { manual: false });
};

function notifyRemoteDisconnected(reasonText, opts = {}) {
  if (state.remoteDisconnectedHandled) return;
  state.remoteDisconnectedHandled = true;
  state.remoteKicked = true;
  try {
    if (state.ws) {
      state.ws.onclose = null;
      state.ws.close();
    }
  } catch {}
  const st = state.remoteStatus || {};
  const hostName = st.host_name || location.host;
  const curTransport = classifyHostUrlTransport(location.origin);
  const isEphemeralTunnel = curTransport === "tunnel";
  const wasRemoved = Boolean(opts.removed || opts.reason === "device_removed" || opts.reason === "unpaired_self");

  // Smart host list handling:
  // - Ephemeral public tunnel: ONLY auto-clean when host EXPLICITLY confirmed shutdown/tunnel dead (never on screen-lock blip!)
  // - Fixed LAN / Tailscale / Mesh IP -> keep entry cleanly & prompt user so 1-tap reconnect works next time!
  let autoCleanedTunnel = false;
  if (isRemoteWebClient() && !hasNativeMultiHost() && (wasRemoved || (isEphemeralTunnel && opts.confirmed))) {
    try {
      const curOrigin = location.origin.toLowerCase();
      const curHid = st.host_id || "";
      const prev = loadClientBrowserHosts();
      const next = prev.filter((x) => {
        const matchOrigin = (x.base_url || _extractOrigin(x.url || "")).toLowerCase() === curOrigin;
        const matchHid = curHid && x.host_id === curHid && classifyHostUrlTransport(x.url || x.base_url) === "tunnel";
        return !(matchOrigin || matchHid);
      });
      if (next.length !== prev.length) {
        saveClientBrowserHosts(next);
        autoCleanedTunnel = isEphemeralTunnel && !wasRemoved;
      }
    } catch {}
  }

  let msg = reasonText || `主电脑「${hostName}」已关闭远程连接，已自动断开。`;
  if (autoCleanedTunnel) {
    msg += "\n\n（由于免费公网穿透链接下次开启会变化，已自动清理该失效公网记录；若需固定保留，推荐改用局域网或 Tailscale/ZeroTier 组网地址。）";
  } else if (!wasRemoved && !isEphemeralTunnel) {
    msg += "\n\n（固定局域网 / 组网地址已保留在列表中，主电脑重新开启远程连入后可直接点下方重新连接。）";
  }

  try { localStorage.setItem("aether_remote_disconnected", msg); } catch {}
  try {
    if (window.AetherNative && typeof window.AetherNative.onHostDisconnected === "function") {
      window.AetherNative.onHostDisconnected(msg);
      return;
    }
  } catch {}

  const otherHosts = loadClientBrowserHosts().filter(
    (x) => (x.base_url || _extractOrigin(x.url || "")).toLowerCase() !== location.origin.toLowerCase()
  );
  const otherHtml = otherHosts.length
    ? `<div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border-hairline);display:flex;flex-direction:column;gap:6px">` +
      `<div style="font-size:12px;font-weight:600;color:var(--text-secondary)">切换到其他已登录的主电脑：</div>` +
      otherHosts.slice(0, 5).map((h, i) =>
        `<button type="button" data-disc-switch="${i}" style="width:100%;height:38px;border:1px solid var(--border-subtle);border-radius:10px;background:var(--bg-surface);color:var(--text-primary);font-size:13px;font-weight:600;cursor:pointer;text-align:left;padding:0 12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">🚀 ${escapeHtml(h.name || h.base_url)}</button>`
      ).join("") +
      `</div>`
    : "";

  // Stationary disconnect screen for iOS / iPadOS WebClip & remote web browsers
  let ov = document.getElementById("aether-remote-disconnect-overlay");
  if (!ov) {
    ov = document.createElement("div");
    ov.id = "aether-remote-disconnect-overlay";
    ov.style.cssText =
      "position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;padding:22px;" +
      "background:var(--bg-chrome);color:var(--text-primary);";
    ov.innerHTML =
      `<div style="width:100%;max-width:380px;background:var(--bg-elevated);border:1px solid var(--border-subtle);border-radius:20px;padding:24px;box-shadow:var(--shadow-popover);">` +
      `<div style="font-size:18px;font-weight:700;margin-bottom:8px;">星屿 · 远程连接已断开</div>` +
      `<div id="aether-remote-disconnect-msg" style="font-size:13px;color:var(--text-secondary);line-height:1.6;margin-bottom:16px;white-space:pre-line;"></div>` +
      `${!isEphemeralTunnel && !wasRemoved ? `<button id="aether-remote-reconnect-btn" type="button" style="width:100%;height:42px;border:none;border-radius:12px;background:var(--accent-primary);color:var(--accent-primary-ink);font-size:14px;font-weight:600;cursor:pointer;">重新连接主机</button>` : `<button id="aether-remote-reconnect-btn" type="button" style="width:100%;height:42px;border:1px solid var(--border-subtle);border-radius:12px;background:var(--bg-surface);color:var(--text-primary);font-size:13.5px;font-weight:600;cursor:pointer;">刷新重试</button>`}` +
      `${otherHtml}` +
      `</div>`;
    document.body.appendChild(ov);
    ov.querySelector("#aether-remote-reconnect-btn").onclick = () => {
      try { localStorage.removeItem("aether_remote_disconnected"); } catch {}
      location.reload();
    };
    ov.querySelectorAll("[data-disc-switch]").forEach((b) => {
      b.onclick = () => {
        const tgt = otherHosts[Number(b.dataset.discSwitch)];
        if (!tgt) return;
        try { localStorage.removeItem("aether_remote_disconnected"); } catch {}
        const enc = _encodeHostsHash(loadClientBrowserHosts());
        const clean = String(tgt.url || tgt.base_url || "").split("#")[0];
        location.href = enc ? `${clean}#aether_hosts=${enc}` : clean;
      };
    });
  }
  const msgEl = ov.querySelector("#aether-remote-disconnect-msg");
  if (msgEl) msgEl.textContent = msg;
}

async function probeRemoteAlive(timeoutMs) {
  const effectiveTimeout = timeoutMs || (location.protocol === "https:" ? 7500 : 3000);
  const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
  const timer = ctrl ? setTimeout(() => ctrl.abort(), effectiveTimeout) : null;
  try {
    const sid = getStoredRemoteSid();
    const cid = getOrCreateClientUid();
    const hdrs = {
      Accept: "application/json",
      "serveo-skip-browser-warning": "true",
      "tunnl-skip-browser-warning": "true",
      "ngrok-skip-browser-warning": "true",
      ...(sid ? { "X-Aether-Session": sid } : {}),
      ...(cid ? { "X-Aether-Client-Id": cid } : {}),
    };
    const resp = await fetch("/api/remote/ping?t=" + Date.now(), {
      cache: "no-store",
      credentials: "same-origin",
      headers: hdrs,
      signal: ctrl ? ctrl.signal : undefined,
    });
    if (timer) clearTimeout(timer);
    if (resp.status === 403) {
      return { alive: false, confirmed: true, reasonCode: "disabled", reason: "电脑端已关闭远程连接，已自动断开。" };
    }
    if (resp.status === 401) {
      return { alive: false, confirmed: true, reasonCode: "unauthorized", reason: "远程连接授权已失效，请重新配对连接。" };
    }
    if ([404, 502, 503, 504].includes(resp.status)) {
      return {
        alive: false,
        confirmed: false,
        tunnelDead: true,
        reasonCode: "tunnel_dead",
        reason: `电脑端公网穿透已关闭或通道已失效（HTTP ${resp.status}）。`,
      };
    }
    if (resp.ok) {
      const data = await resp.json().catch(() => null);
      if (!data || data.ok === false || data.enabled === false) {
        return { alive: false, confirmed: true, reasonCode: "disabled", reason: "电脑端已关闭远程连接，已自动断开。" };
      }
      if (data.authorized === false) {
        return { alive: false, confirmed: true, reasonCode: "unauthorized", reason: "远程会话已过期，请重新扫码或粘贴配对链接。" };
      }
      // Auto-sync any updated endpoints (e.g. auto-healed public tunnel URL) while authorized!
      if (data.endpoints && data.host_id) {
        syncAuthorizedHostEndpoints(data.host_id, data.host_name || "", data.endpoints);
      }
      return { alive: true, data };
    }
    return { alive: false, confirmed: false, reason: "网络波动，正在尝试重新连接…" };
  } catch {
    if (timer) clearTimeout(timer);
    return { alive: false, confirmed: false, transient: true, reason: "网络正在恢复中，请稍候…" };
  }
}

// ---------- WebSocket (Screen-Lock / Doze Resilient!) ----------

let _wsReconnectTimer = null;

function _scheduleWsReconnect(delayMs) {
  if (_wsReconnectTimer) clearTimeout(_wsReconnectTimer);
  _wsReconnectTimer = setTimeout(() => {
    _wsReconnectTimer = null;
    connectWS();
  }, delayMs);
}

function connectWS() {
  if (state.remoteKicked) return;
  if (state.ws && (state.ws.readyState === WebSocket.OPEN || state.ws.readyState === WebSocket.CONNECTING)) {
    return;
  }
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const qs = [];
  if (isRemoteWebClient()) {
    const sid = getStoredRemoteSid();
    if (sid) qs.push(`sid=${encodeURIComponent(sid)}`);
  }
  const cid = getOrCreateClientUid();
  if (cid) qs.push(`cid=${encodeURIComponent(cid)}`);
  const wsQuery = qs.length ? `?${qs.join("&")}` : "";
  const ws = new WebSocket(`${proto}://${location.host}/ws${wsQuery}`);
  state.ws = ws;
  ws.onopen = () => {
    state.wsEverOpened = true;
    state.wsFailStreak = 0;
    state.tunnelDeadStreak = 0;
    if (state._wasReconnectingToast) {
      state._wasReconnectingToast = false;
      showToast("✅ 已自动恢复与主电脑的连接", 2200);
    }
  };
  ws.onmessage = (ev) => {
    try { handleWsEvent(JSON.parse(ev.data)); } catch {}
  };
  ws.onclose = async (ev) => {
    if (state.remoteKicked) return;
    if (isRemoteWebClient()) {
      // Explicit server-initiated disconnect -> handle immediately!
      if (ev && ev.code === 4403) {
        const reason = ev.reason === "tunnel_disabled"
          ? "电脑端已关闭公网穿透，已自动断开。"
          : "电脑端已关闭远程连接，已自动断开。";
        notifyRemoteDisconnected(reason, { reason: ev.reason, confirmed: true });
        return;
      }
      if (ev && ev.code === 4401) {
        const rMsg = ev.reason === "device_removed"
          ? "主电脑已将本设备从已配对列表中移除，连接已断开。"
          : "远程连接授权已失效，请重新扫码或粘贴配对链接。";
        notifyRemoteDisconnected(rMsg, { reason: ev.reason, removed: ev.reason === "device_removed", confirmed: true });
        return;
      }
      // Screen locked / app backgrounded (Android/iOS Doze): NEVER kick to login screen! Wait for visibility wake!
      if (document.hidden) {
        state._wsPausedWhileHidden = true;
        return;
      }
      state.wsFailStreak = (state.wsFailStreak || 0) + 1;
      // Wait briefly on first drop after screen unlock so Wi-Fi/5G radio finishes waking up!
      if (state.wsFailStreak === 1) {
        await new Promise((r) => setTimeout(r, 850));
      }
      const probe = await probeRemoteAlive();
      if (probe.alive) {
        state.wsFailStreak = 0;
        state.tunnelDeadStreak = 0;
        _scheduleWsReconnect(600);
        return;
      }
      // Host explicitly confirmed disabled or unauthorized -> disconnect cleanly!
      if (probe.confirmed) {
        notifyRemoteDisconnected(probe.reason, { reason: probe.reasonCode, confirmed: true });
        return;
      }
      // Tunnel HTTP 502/503/504/404 -> require 2 consecutive confirmations before declaring dead (survives brief auto-heal!)
      if (probe.tunnelDead) {
        state.tunnelDeadStreak = (state.tunnelDeadStreak || 0) + 1;
        if (state.tunnelDeadStreak >= 2) {
          // Try switching automatically to a known live alternate endpoint (LAN/Mesh/Custom) for this host first!
          const jumped = await tryAutoFallbackToLiveHostEndpoint();
          if (jumped) return;
          notifyRemoteDisconnected(probe.reason, { reason: "tunnel_dead", confirmed: true });
          return;
        }
        state._wasReconnectingToast = true;
        _scheduleWsReconnect(2500);
        return;
      }
      // Transient network hiccup (screen wake / Wi-Fi <-> 5G handoff): stay in workspace & retry gracefully!
      if (state.wsFailStreak <= 4) {
        if (state.wsFailStreak === 2) {
          state._wasReconnectingToast = true;
          showToast("📶 网络波动，正在自动重连主电脑…", 2600);
        }
        _scheduleWsReconnect(Math.min(1200 * state.wsFailStreak, 4000));
        return;
      }
      // After 4+ consecutive network failures, try alternate endpoint before showing reconnect card (WITHOUT deleting saved URL!)
      const jumped = await tryAutoFallbackToLiveHostEndpoint();
      if (jumped) return;
      _scheduleWsReconnect(4500);
      return;
    }
    _scheduleWsReconnect(1500);
  };
}

// Instantly resume WebSocket when phone screen wakes up or network comes back online!
if (!window.__aetherWakeHooksInstalled) {
  window.__aetherWakeHooksInstalled = true;
  const _resumeOnWake = () => {
    if (document.hidden || state.remoteKicked) return;
    if (state._wsPausedWhileHidden || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
      state._wsPausedWhileHidden = false;
      state.wsFailStreak = 0;
      _scheduleWsReconnect(550);
    }
  };
  document.addEventListener("visibilitychange", _resumeOnWake);
  window.addEventListener("online", _resumeOnWake);
}

function handleWsEvent(evt) {
  switch (evt.type) {
    case "remote_disconnected":
      if (isRemoteWebClient()) {
        const msg = evt.reason === "rotated"
          ? "电脑端已重置配对令牌，请重新扫码或粘贴新配对链接。"
          : evt.reason === "device_removed"
            ? "主电脑已将本设备从已配对列表中移除，连接已断开。"
            : evt.reason === "tunnel_disabled"
              ? "电脑端已关闭公网穿透，已自动断开。"
              : "电脑端已关闭远程连接，已自动断开。";
        notifyRemoteDisconnected(msg, { reason: evt.reason, removed: evt.reason === "device_removed" });
      }
      break;
    case "rooms_updated":
      loadRooms();
      break;
    case "update_state":
      if (evt.state) applyUpdateState(evt.state);
      break;
    case "room_updated":
      if (evt.room) {
        const idx = state.rooms.findIndex((r) => r.id === evt.room.id);
        if (idx >= 0) state.rooms[idx] = evt.room;
        if (evt.room.id === state.activeRoomId) {
          state.activeRoom = evt.room;
          renderRoomHeader();
          syncBottomControls();
        }
        renderRoomList();
      }
      break;
    case "message_created": {
      const m = evt.message;
      if (!m) break;
      if (m.room_id === state.activeRoomId) {
        if (!state.messages.some((x) => x.id === m.id)) {
          const wel = document.querySelector(".welcome-canvas");
          if (wel) wel.remove();
          state.messages.push(m);
          appendMessageEl(m);
          scrollToBottom(m.sender === "user");
        }
      } else {
        const r = state.rooms.find((x) => x.id === m.room_id);
        if (r) {
          r.unread_count = (r.unread_count || 0) + 1;
          renderRoomList();
        }
      }
      break;
    }
    case "message_delta": {
      if (evt.room_id !== state.activeRoomId) break;
      const m = state.messages.find((x) => x.id === evt.msg_id);
      if (!m) break;
      m[evt.field] = (m[evt.field] || "") + evt.delta;
      updateMessageDom(m);
      scrollToBottom();
      if (state.live.active && evt.field === "content" && m.sender !== "user" && m.sender !== "system") {
        liveFeedStreamingSentences(m, false);
      }
      break;
    }
    case "message_tools": {
      if (evt.room_id !== state.activeRoomId) break;
      const m = state.messages.find((x) => x.id === evt.msg_id);
      if (!m) break;
      m.tool_calls = evt.tool_calls || [];
      updateMessageDom(m);
      scrollToBottom();
      break;
    }
    case "message_progress": {
      if (evt.room_id !== state.activeRoomId) break;
      const m = state.messages.find((x) => x.id === evt.msg_id);
      if (!m) break;
      m.meta = { ...(m.meta || {}), progress: evt.progress || {} };
      updateMessageDom(m);
      scrollToBottom();
      break;
    }
    case "message_updated": {
      const m = evt.message;
      if (!m || m.room_id !== state.activeRoomId) break;
      const idx = state.messages.findIndex((x) => x.id === m.id);
      if (idx >= 0) state.messages[idx] = m;
      updateMessageDom(m);
      scrollToBottom();
      if (state.live.active && m.sender !== "user" && m.sender !== "system" && m.status === "done") {
        liveFeedStreamingSentences(m, true);
      }
      break;
    }
    case "room_busy":
      if (evt.room_id === state.activeRoomId) {
        state.busyEngines = evt.engines || [];
        state.queuedEngines = evt.queued || {};
        if (Array.isArray(evt.queue_items)) state.queueItems = evt.queue_items;
        renderBusyBar();
      }
      break;
    case "approval_request":
      state.pendingApprovals.push(evt.approval);
      renderApprovals();
      break;
    case "approval_resolved":
      state.pendingApprovals = state.pendingApprovals.filter((a) => a.id !== evt.id);
      renderApprovals();
      break;
    case "tunnel_url_rotated": {
      // ONLY auto-sync when the tunnel rotated automatically (self-heal), NEVER on manual token reset!
      if (evt.auto_healed && evt.host_id && evt.pair_url) {
        const endpoints = {
          public_pair_url: evt.pair_url,
          public_base_url: evt.public_url || _extractOrigin(evt.pair_url),
          lan_pair_url: evt.lan_pair_url || "",
          custom_pair_url: evt.custom_pair_url || "",
        };
        syncAuthorizedHostEndpoints(evt.host_id, evt.host_name || "", endpoints, { autoHealed: true });
        if (isRemoteWebClient()) {
          showToast("🔄 主电脑公网隧道已自动续期并同步新地址（无需重新扫码）", 3800);
        }
      }
      break;
    }
    case "inbox_notification": {
      const n = evt.notification;
      // WeChat / QQ behavior: if user is ALREADY viewing this exact room in foreground, mark read immediately (zero nag!)
      const viewingThisRoom = Boolean(
        n && n.room_id && n.room_id === state.activeRoomId && !document.hidden
      );
      if (viewingThisRoom) {
        api("/api/notifications/read", {
          method: "POST",
          body: JSON.stringify({ room_id: n.room_id }),
        })
          .then((d) => {
            if (d) {
              state.inbox = d;
              if (d.room_statuses) state.roomStatuses = d.room_statuses;
              renderInboxBadge();
              renderRoomList();
            }
          })
          .catch(() => {});
        break;
      }
      if (evt.inbox) {
        state.inbox = evt.inbox;
        if (evt.inbox.room_statuses) state.roomStatuses = evt.inbox.room_statuses;
        renderInboxBadge();
        renderRoomList();
      }
      if (n) {
        try {
          window.AetherNative?.notifyTask?.(n.title || "星屿 · Aether", n.body || "", n.room_id || "", Boolean(n.urgent));
        } catch {}
      }
      break;
    }
    case "room_statuses_updated":
      if (evt.room_statuses) {
        state.roomStatuses = evt.room_statuses;
        renderRoomList();
      }
      break;
    case "desktop_notify":
      triggerDesktopNotify(evt);
      break;
    case "engines_status_snapshot":
      if (evt.engines) {
        applyEnginesPayload(evt.engines, null, { manual: state.enginesRefreshing });
      }
      break;
    case "engine_auth_updated":
      loadEngines(evt.force !== false);
      break;
    case "account_pool_updated":
      if (evt.engine && evt.pool) {
        state.accountPools[evt.engine] = evt.pool;
        renderEngineCards();
        if (state.engineModalOpen === evt.engine) {
          renderAccountPoolSlot(evt.engine);
        }
      }
      break;
    case "account_switched": {
      const name = agentMeta(evt.engine).name;
      const metricStr = evt.to_min_pct != null
        ? `（余 ${evt.to_min_pct}%）`
        : (evt.to_balance != null ? `（余额 ${evt.to_balance_currency || "$"}${Number(evt.to_balance).toFixed(2)}）` : "");
      showToast(`⚡ ${name} 已无缝切换至「${evt.to_label || evt.to_id}」${metricStr}`);
      loadEngines(false);
      break;
    }
    case "account_login_completed": {
      const name = agentMeta(evt.engine).name;
      const pctStr = evt.min_pct != null ? ` · 余 ${evt.min_pct}%` : "";
      showToast(`✅ ${name} 账号「${evt.label || evt.profile_id}」登录成功${pctStr}`);
      loadEngines(true);
      break;
    }
    case "cli_install_progress": {
      const eng = evt.engine;
      const nextSt = evt.state;
      if (!eng || !nextSt) break;
      const prevSt = state.cliInstallers[eng];
      if (prevSt && typeof nextSt.seq === "number" && typeof prevSt.seq === "number" && nextSt.seq < prevSt.seq) {
        break;
      }
      const prevStage = prevSt?.stage || "idle";
      state.cliInstallers[eng] = nextSt;
      renderEngineCards();
      if (state.engineModalOpen === eng) {
        renderCliInstallerBanner(eng);
      }
      if (nextSt.stage === "done" && prevStage !== "done") {
        showToast(`✅ ${agentMeta(eng).name} 官方 CLI 安装完成${nextSt.version ? ` (v${nextSt.version})` : ""}！`, 4200);
        loadEngines(true);
      } else if (nextSt.stage === "error" && prevStage !== "error") {
        showToast(`⚠️ ${agentMeta(eng).name} CLI 安装失败：${nextSt.error || "请检查网络"}`, 4800);
      }
      break;
    }
    case "wsl_sandbox_progress": {
      const prevStage = state.wslStatus?.init?.stage || "";
      state.wslStatus = { ...(state.wslStatus || {}), ...(evt.status || {}) };
      if (state.engineModalOpen === "antigravity") {
        renderWslSandboxBanner();
      }
      const st = state.wslStatus?.init?.stage || "";
      if (st === "ready" && prevStage !== "ready") {
        showToast("✅ WSL 2 独立原生隔离环境已就绪，现在可为辅号点击「独立登录 (WSL2)」！", 4200);
        if (state.engineModalOpen === "antigravity") renderAccountPoolSlot("antigravity");
      } else if (st === "error" && state.wslStatus?.init?.error) {
        showToast(`WSL 2 初始化失败：${state.wslStatus.init.error}`, 4500);
      }
      break;
    }
    case "workspace_diff":
      if (evt.room_id === state.activeRoomId) {
        refreshGitDiff();
      }
      break;
    case "worktrees_updated":
      if (evt.room_id === state.activeRoomId) {
        refreshRoomWorktrees().then(() => refreshGitDiff());
      }
      break;
    case "terminal_event":
      if (evt.room_id === state.activeRoomId) {
        handleTerminalEvent(evt);
      }
      break;
    case "remote_status_updated":
      if (evt.status) {
        // Defensively preserve existing QR SVGs if any partial status payload omitted them
        const prev = state.remoteStatus || {};
        const nextSt = evt.status;
        if (!nextSt.qr_svg && prev.qr_svg && nextSt.pair_url && nextSt.pair_url === prev.pair_url) {
          nextSt.qr_svg = prev.qr_svg;
        }
        if (!nextSt.custom_qr_svg && prev.custom_qr_svg && nextSt.custom_pair_url && nextSt.custom_pair_url === prev.custom_pair_url) {
          nextSt.custom_qr_svg = prev.custom_qr_svg;
        }
        if (nextSt.public_tunnel && prev.public_tunnel) {
          if (!nextSt.public_tunnel.qr_svg && prev.public_tunnel.qr_svg && nextSt.public_tunnel.pair_url === prev.public_tunnel.pair_url) {
            nextSt.public_tunnel.qr_svg = prev.public_tunnel.qr_svg;
          }
          const nr = nextSt.public_tunnel.routes || {};
          const pr = prev.public_tunnel.routes || {};
          for (const rk of Object.keys(nr)) {
            if (!nr[rk].qr_svg && pr[rk]?.qr_svg && nr[rk].pair_url && nr[rk].pair_url === pr[rk].pair_url) {
              nr[rk].qr_svg = pr[rk].qr_svg;
            }
          }
        }
        state.remoteStatus = nextSt;
        renderRemoteButton();
        renderHostSwitcherPill();
        const focusId = document.activeElement?.id || "";
        if (
          state.remoteModalOpen
          && !["remote-custom-url", "remote-host-name-inp", "remote-serveo-sub", "remote-cf-token", "remote-cf-url", "remote-ngrok-token", "remote-ngrok-domain", "remote-tunnel-route-sel"].includes(focusId)
        ) {
          openRemoteAccessModal(true);
        }
      }
      break;
  }
}

// ---------- Engines ----------

function setEnginesRefreshUi(mode, text = "") {
  const btn = $("btn-refresh-engines");
  const hint = $("engines-refresh-hint");
  if (state.refreshHintTimer) {
    clearTimeout(state.refreshHintTimer);
    state.refreshHintTimer = null;
  }
  if (mode === "loading") {
    if (btn) {
      btn.classList.add("refreshing");
      btn.setAttribute("aria-busy", "true");
      btn.title = text ? `正在${text.replace(/…$/, "")}…` : "正在刷新全部伙伴状态与配额…";
    }
    if (hint) {
      hint.textContent = text || "刷新中…";
      hint.classList.remove("hidden", "done");
    }
  } else if (mode === "done") {
    if (btn) {
      btn.classList.remove("refreshing");
      btn.removeAttribute("aria-busy");
      btn.title = "刷新全部伙伴状态与配额";
    }
    if (hint) {
      hint.textContent = text || "已更新";
      hint.classList.remove("hidden");
      hint.classList.add("done");
      state.refreshHintTimer = setTimeout(() => {
        if (!state.enginesRefreshing && !state.engines.antigravity?.starting && !state.engines.codex?.starting) {
          hint.classList.add("hidden");
          hint.classList.remove("done");
        }
      }, 2200);
    }
  } else {
    if (btn) {
      btn.classList.remove("refreshing");
      btn.removeAttribute("aria-busy");
      btn.title = "刷新全部伙伴状态与配额";
    }
    if (hint) {
      hint.classList.add("hidden");
      hint.classList.remove("done");
    }
  }
}

function markAllEnginePillsDetecting() {
  const pairs = [
    ["codex", "status-codex", "meta-codex"],
    ["antigravity", "status-agy", "meta-agy"],
    ["claude", "status-claude", "meta-claude"],
    ["muse", "status-muse", "meta-muse"],
    ["deepseek", "status-deepseek", "meta-deepseek"],
    ["doubao", "status-doubao", "meta-doubao"],
  ];
  for (const [id, pillId, metaId] of pairs) {
    if (_formatCliRunningTag(id)) continue;
    const pill = $(pillId);
    const meta = $(metaId);
    if (pill) {
      pill.textContent = "…";
      pill.className = "dot-pill loading";
    }
    if (meta && (!state.engines[id] || !state.engines[id].ready)) {
      meta.textContent = "检测中…";
    }
  }
}

function applyEnginesPayload(data, vcfg = null, opts = {}) {
  const manual = !!opts.manual;
  if (!data) return;
  state.enginesInitialized = true;
  state.engines.codex = data.codex;
  state.engines.antigravity = data.antigravity;
  state.engines.claude = data.claude || null;
  state.engines.muse = data.muse || null;
  state.engines.deepseek = data.deepseek || null;
  state.engines.doubao = data.doubao || null;
  if (data.account_pools) {
    for (const id of ["antigravity", "codex", "claude", "muse", "deepseek", "doubao"]) {
      if (data.account_pools[id]) state.accountPools[id] = data.account_pools[id];
    }
  }
  if (data.cli_installers) {
    for (const id of ["antigravity", "codex", "claude", "muse"]) {
      const inc = data.cli_installers[id];
      const cur = state.cliInstallers[id];
      if (inc && (!cur || (inc.seq || 0) >= (cur.seq || 0))) {
        state.cliInstallers[id] = inc;
      }
    }
  }
  state.pendingApprovals = data.pending_approvals || [];
  if (vcfg) {
    state.voiceConfig = vcfg;
    populateLiveVoiceSelectors();
  }
  if (manual) state.enginesRefreshing = false;
  renderEngineCards();
  if (state.engineModalOpen && ["antigravity", "codex", "claude", "muse"].includes(state.engineModalOpen)) {
    const ist = state.cliInstallers[state.engineModalOpen];
    const running = ist && ["resolving", "downloading", "verifying", "installing"].includes(ist.stage);
    if (!running) renderCliInstallerBanner(state.engineModalOpen);
  }
  populateControlOptions();
  syncBottomControls();
  renderPluginsPane();
  renderApprovals();
  if (manual) {
    const onlineCnt = ["codex", "antigravity", "claude", "muse", "deepseek", "doubao"]
      .filter((id) => state.engines[id]?.ready).length;
    setEnginesRefreshUi("done", "已更新");
    showToast(`已刷新全部伙伴状态（在线 ${onlineCnt} / 6）`, 2400);
  } else if (!state.enginesRefreshing) {
    if (state.engines.antigravity?.starting || state.engines.codex?.starting) {
      setEnginesRefreshUi("loading", "连接中…");
    } else {
      setEnginesRefreshUi("idle");
    }
  }
}

async function loadEngines(force = false, opts = {}) {
  const manual = !!opts.manual;
  if (manual && state.enginesRefreshing) {
    showToast("正在刷新全部伙伴状态，请稍候…", 1800);
    return;
  }
  if (manual) {
    state.enginesRefreshing = true;
    setEnginesRefreshUi("loading", "刷新中…");
    markAllEnginePillsDetecting();
  } else if (!state.enginesInitialized && !state.enginesRefreshing) {
    setEnginesRefreshUi("loading", "检测中…");
  }
  try {
    const reqs = [api(force ? "/api/engines/status?refresh=true" : "/api/engines/status")];
    if (!isRemoteWebClient() || !state.voiceConfig) {
      reqs.push(api("/api/voice/config").catch(() => null));
    }
    const [data, vcfg] = await Promise.all(reqs);
    applyEnginesPayload(data, vcfg || null, { manual });
  } catch (e) {
    console.error("loadEngines failed:", e);
    // Graceful fallback: if ?refresh=true timed out on a slow engine over public tunnel,
    // immediately pull the Host PC's live cached snapshot instead of scaring the user with failure!
    if (force) {
      try {
        const cached = await api("/api/engines/status");
        applyEnginesPayload(cached, null, { manual });
        if (manual) showToast("已同步主电脑最新伙伴状态（部分超时引擎将在后台继续检测）", 3000);
        return;
      } catch {}
    }
    if (manual) {
      state.enginesRefreshing = false;
      renderEngineCards();
      setEnginesRefreshUi("idle");
      showToast("刷新伙伴状态失败，请稍后重试", 3200);
    } else if (!state.enginesRefreshing) {
      setEnginesRefreshUi("idle");
    }
  }
}

function _formatCliRunningTag(engine) {
  const st = state.cliInstallers?.[engine];
  if (!st || !["resolving", "downloading", "verifying", "installing"].includes(st.stage)) return null;
  if (st.stage === "downloading") {
    const pct = Math.round(Number(st.percent || 0));
    return { pill: `下载 ${pct}%`, meta: `安装 CLI · ${formatBytes(st.downloaded_bytes)}${st.total_bytes ? ` / ${formatBytes(st.total_bytes)}` : ""}` };
  }
  if (st.stage === "verifying") return { pill: "校验中", meta: "正在校验官方 CLI 完整性…" };
  if (st.stage === "installing") return { pill: "安装中", meta: "正在写入官方 CLI 并配置环境…" };
  return { pill: "获取中", meta: "正在解析官方 CLI 最新版本…" };
}

function renderEngineCards() {
  if (state.enginesRefreshing) return;
  const c = state.engines.codex;
  const cPool = state.accountPools.codex;
  const cInst = _formatCliRunningTag("codex");
  if (c) {
    const pill = $("status-codex");
    if (cInst) {
      pill.textContent = cInst.pill;
      pill.className = "dot-pill warn";
      $("meta-codex").textContent = cInst.meta;
    } else if (c.starting) {
      pill.textContent = "…";
      pill.className = "dot-pill loading";
      $("meta-codex").textContent = "连接中…";
    } else {
      pill.textContent = c.ready ? (c.auth_mode === "chatgpt" ? "账号" : c.auth_mode === "api" ? "已连" : "未登") : "离线";
      pill.className = `dot-pill ${c.ready ? (c.auth_mode === "logged_out" ? "warn" : "ok") : "err"}`;
      const cMulti = cPool && cPool.signed_in_count > 1 ? ` · ${cPool.signed_in_count} 账号` : "";
      const cMetric = cPool && cPool.active_min_pct != null
        ? ` · 余 ${cPool.active_min_pct}%`
        : (cPool && cPool.active_balance != null ? ` · 余额 ${cPool.active_balance_currency || "$"}${Number(cPool.active_balance).toFixed(2)}` : "");
      const cTag = cPool && cPool.total_count > 1 && cPool.active_label ? cPool.active_label : (c.provider || "openai");
      $("meta-codex").textContent = c.ready ? `${cTag}${cMetric}${cMulti || ` · ${(c.models || []).length} 模型`}` : (c.cli_found === false ? "未安装 CLI · 点击一键安装" : (c.error || "未就绪"));
    }
  }
  const a = state.engines.antigravity;
  const aPool = state.accountPools.antigravity;
  const aInst = _formatCliRunningTag("antigravity");
  if (a) {
    const pill = $("status-agy");
    if (aInst) {
      pill.textContent = aInst.pill;
      pill.className = "dot-pill warn";
      $("meta-agy").textContent = aInst.meta;
    } else if (a.starting) {
      pill.textContent = "…";
      pill.className = "dot-pill loading";
      $("meta-agy").textContent = a.is_wsl ? "正在唤醒 WSL 2 沙盒…" : "连接中…";
    } else {
      pill.textContent = a.ready ? (a.auth_mode === "google_oauth" ? "已登" : "未登") : "离线";
      pill.className = `dot-pill ${a.ready ? (a.auth_mode === "google_oauth" ? "ok" : "warn") : "err"}`;
      const q = (a.usage || [])[0];
      const aMetric = aPool && aPool.active_min_pct != null
        ? ` · 余 ${aPool.active_min_pct}%`
        : (aPool && aPool.active_balance != null
            ? ` · 余额 ${aPool.active_balance_currency || "$"}${Number(aPool.active_balance).toFixed(2)}`
            : (q ? ` · 余 ${q.remaining}` : ""));
      const aMulti = aPool && aPool.signed_in_count > 1 ? ` · ${aPool.signed_in_count} 账号` : "";
      const aPrefix = aPool && aPool.total_count > 1 && aPool.active_label ? aPool.active_label : `${(a.models || []).length} 模型`;
      $("meta-agy").textContent = a.ready ? `${aPrefix}${aMetric}${aMulti}` : (a.cli_found === false ? "未安装 CLI · 点击一键安装" : (a.error || "未就绪"));
    }
  }
  for (const id of ["claude", "muse", "deepseek", "doubao"]) {
    const e = state.engines[id];
    const pool = state.accountPools[id];
    const inst = _formatCliRunningTag(id);
    const pill = $(`status-${id}`);
    const meta = $(`meta-${id}`);
    if (!e || !pill || !meta) continue;
    if (inst) {
      pill.textContent = inst.pill;
      pill.className = "dot-pill warn";
      meta.textContent = inst.meta;
      continue;
    }
    pill.textContent = e.ready
      ? (e.auth_mode === "cli" ? "账号" : e.auth_mode === "gateway" ? "网关" : "已连")
      : (e.native_logged_in ? "待启" : "未配");
    pill.className = `dot-pill ${e.ready ? "ok" : (e.native_logged_in ? "warn" : "")}`;
    const multi = pool && pool.signed_in_count > 1 ? ` · ${pool.signed_in_count} 账号` : "";
    const metric = pool && pool.active_min_pct != null
      ? ` · 余 ${pool.active_min_pct}%`
      : (pool && pool.active_balance != null
          ? ` · 余额 ${pool.active_balance_currency || "¥"}${Number(pool.active_balance).toFixed(2)}`
          : "");
    const prefix = pool && pool.total_count > 1 && pool.active_label
      ? pool.active_label
      : (e.auth_mode === "cli" ? "官方账号" : (e.default_model || ""));
    meta.textContent = e.ready
      ? `${prefix}${metric}${multi || (e.auth_mode === "cli" && e.default_model ? ` · ${e.default_model}` : " · 在线")}`
      : (e.native_logged_in
          ? "已检测到本机账号 · 点击启用"
          : (e.supports_native_oauth
              ? (e.cli_found === false ? "未安装 CLI · 点击一键安装" : "支持多账号官方登录 / 网关")
              : "支持多 Key / 网关池自动切换"));
  }
}

function populateControlOptions() {
  const c = state.engines.codex;
  if (c && c.models && c.models.length) {
    $("sel-codex-model").innerHTML = c.models.map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.name)}</option>`).join("");
    $("sel-codex-approval").innerHTML = (c.approval_options || []).map((o) => `<option value="${o.value}">${escapeHtml(o.label)}</option>`).join("");
    $("sel-codex-sandbox").innerHTML = (c.sandbox_options || []).map((o) => `<option value="${o.value}">${escapeHtml(o.label)}</option>`).join("");
    refreshCodexEffortOptions();
  }
  const a = state.engines.antigravity;
  if (a && a.models && a.models.length) {
    $("sel-agy-model").innerHTML = a.models.map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.name)}</option>`).join("");
    $("sel-agy-effort").innerHTML = (a.efforts || []).map((e) => `<option value="${e.value}">${escapeHtml(e.label)}</option>`).join("");
    $("sel-agy-mode").innerHTML = (a.mode_options || []).map((m) => `<option value="${m.value}">${escapeHtml(m.label)}</option>`).join("");
  }
}

function refreshCodexEffortOptions() {
  const c = state.engines.codex;
  const selModel = $("sel-codex-model").value;
  const found = (c?.models || []).find((m) => m.id === selModel);
  const efforts = found?.efforts?.length ? found.efforts : ["low", "medium", "high", "xhigh", "max", "ultra", "persistent"];
  const labels = { low: "Low", medium: "Medium", high: "High", xhigh: "XHigh", max: "Max", ultra: "Ultra", persistent: "∞ 持续" };
  $("sel-codex-effort").innerHTML = efforts.map((e) => `<option value="${e}">${labels[e] || e}</option>`).join("");
}

function updateAtChipTitles() {
  const atSlot = $("at-chips-slot");
  if (!atSlot) return;
  atSlot.querySelectorAll("[data-insert-at]").forEach((btn) => {
    const m = btn.dataset.memberId || "";
    const name = m ? agentMeta(m).name : btn.dataset.insertAt;
    btn.title = state.crossReviewMode
      ? `在评审说明中提及 ${name}（参评名单由上方交叉评审栏勾选决定）`
      : `仅唤醒 ${name}`;
  });
}

function syncBottomControls() {
  const r = state.activeRoom;
  if (!r) return;
  const hasCodex = r.members.includes("codex");
  const hasAgy = r.members.includes("antigravity");
  $("controls-codex").classList.toggle("hidden", !hasCodex);
  $("controls-agy").classList.toggle("hidden", !hasAgy);

  // Dynamically render @ quick-mention chips for ALL members in current group room!
  const atSlot = $("at-chips-slot");
  if (atSlot) {
    if (r.members.length > 1) {
      const mentionTag = { codex: "@Codex", antigravity: "@Antigravity", claude: "@Claude", muse: "@Muse", deepseek: "@DeepSeek", doubao: "@豆包" };
      atSlot.innerHTML = r.members
        .map((m) => `<button class="at-chip" data-member-id="${escapeHtml(m)}" data-insert-at="${mentionTag[m] || `@${m}`}" title="仅唤醒 ${escapeHtml(agentMeta(m).name)}">${mentionTag[m] || `@${m}`}</button>`)
        .join("");
      updateAtChipTitles();
      atSlot.querySelectorAll("[data-insert-at]").forEach((btn) => {
        btn.onclick = () => {
          const inp = $("composer-input");
          inp.value = `${btn.dataset.insertAt} ` + inp.value;
          autoGrowInput();
          inp.focus();
        };
      });
    } else {
      atSlot.innerHTML = "";
    }
  }

  // Dynamically render bottom model/effort capsules for extra members (Claude / Muse / DeepSeek / Doubao)
  const extraSlot = $("controls-extras");
  if (extraSlot) {
    const extraMems = r.members.filter((m) => !["codex", "antigravity"].includes(m));
    extraSlot.innerHTML = extraMems.map((id) => {
      const am = agentMeta(id);
      const st = state.engines[id] || {};
      const models = st.models || [];
      const cur = st.default_model || (models[0]?.id || "");
      const efforts = ["muse", "claude"].includes(id) ? (st.efforts || []) : [];
      const curEff = st.default_effort || "high";
      const effortSel = efforts.length
        ? `<span class="cap-dot">·</span>
           <select class="ghost-select" data-extra-effort="${id}" title="${escapeHtml(am.name)} 推理强度">
             ${efforts.map((ef) => `<option value="${escapeHtml(ef.value)}" ${ef.value === curEff ? "selected" : ""}>${escapeHtml(ef.label)}</option>`).join("")}
           </select>`
        : "";
      return `
        <div class="native-capsule">
          <span class="capsule-mark ${am.cls}">${am.icon}<span>${escapeHtml(am.name)}</span></span>
          <select class="ghost-select" data-extra-model="${id}" title="${escapeHtml(am.name)} 模型">
            ${models.map((m) => `<option value="${escapeHtml(m.id)}" ${m.id === cur ? "selected" : ""}>${escapeHtml(m.name)}</option>`).join("")}
          </select>
          ${effortSel}
        </div>`;
    }).join("");
    extraSlot.querySelectorAll("[data-extra-model]").forEach((sel) => {
      sel.onchange = async (e) => {
        await api(`/api/engines/${sel.dataset.extraModel}/model`, {
          method: "POST",
          body: JSON.stringify({ model: e.target.value, room_id: state.activeRoomId }),
        });
      };
    });
    extraSlot.querySelectorAll("[data-extra-effort]").forEach((sel) => {
      sel.onchange = async (e) => {
        await api(`/api/engines/${sel.dataset.extraEffort}/model`, {
          method: "POST",
          body: JSON.stringify({ effort: e.target.value, room_id: state.activeRoomId }),
        });
      };
    });
  }

  if (hasCodex) {
    setSelectValue($("sel-codex-model"), r.codex_model);
    refreshCodexEffortOptions();
    setSelectValue($("sel-codex-effort"), r.codex_effort);
    setSelectValue($("sel-codex-approval"), r.codex_approval);
    setSelectValue($("sel-codex-sandbox"), r.codex_sandbox);
  }
  if (hasAgy) {
    setSelectValue($("sel-agy-model"), r.agy_model);
    setSelectValue($("sel-agy-effort"), r.agy_effort);
    setSelectValue($("sel-agy-mode"), r.agy_mode);
  }
  renderMobileControlsSummary();
}

function setSelectValue(sel, val) {
  if (!sel || !val) return;
  if ([...sel.options].some((o) => o.value === val)) sel.value = val;
}

function renderPluginsPane() {
  const a = state.engines.antigravity;
  if (a) {
    $("agy-quota-box").innerHTML = (a.usage || []).length
      ? a.usage.map((u) => `<div><strong>${escapeHtml(u.group)}</strong> · ${escapeHtml(u.window)}：<b>${escapeHtml(u.remaining)}</b></div>`).join("")
      : "暂无配额数据";
    $("agy-plugins-box").innerHTML = (a.plugins || []).length
      ? `<div style="margin-top:8px"><b>已装插件</b><br/>${a.plugins.map((p) => `· ${escapeHtml(p)}`).join("<br/>")}</div>`
      : "";
  }
  const c = state.engines.codex;
  if (c) {
    const pNames = (c.plugins || []).map((p) => (typeof p === "string" ? p : p.name || p.id || JSON.stringify(p)));
    const mNames = (c.mcp_servers || []).map((m) => (typeof m === "string" ? m : `${m.name || m.id} (${m.status || "ok"})`));
    $("codex-plugins-box").innerHTML =
      `<div><b>Provider：</b>${escapeHtml(c.provider || "-")}</div>` +
      `<div><b>插件：</b>${pNames.length ? pNames.map(escapeHtml).join("、") : "默认"}</div>` +
      `<div><b>MCP：</b>${mNames.length ? mNames.map(escapeHtml).join("、") : "默认"}</div>`;
  }
}

// ---------- Rooms & Navigation History ----------

async function loadRooms() {
  const data = await api("/api/rooms");
  state.rooms = data.rooms || [];
  renderRoomList();
  if (!state.activeRoomId && state.rooms.length) {
    await selectRoom(state.rooms[0].id);
  }
}

function renderRoomList() {
  const list = $("room-list");
  list.innerHTML = "";
  const stMap = state.roomStatuses || {};
  const stLabelMap = { running: "运行中", approval: "待审批", review: "待验收" };
  for (const r of state.rooms) {
    const el = document.createElement("div");
    el.className = `room-item ${r.id === state.activeRoomId ? "active" : ""}`;
    const glyph = r.members.length > 1 ? SVG.group : agentMeta(r.members[0]).icon;
    const rst = stMap[r.id]?.status || "";
    const statusPill = rst && stLabelMap[rst]
      ? `<span class="room-status-pill st-${escapeHtml(rst)}">${stLabelMap[rst]}</span>`
      : "";
    el.innerHTML = `
      <span class="room-glyph">${glyph}</span>
      <div class="room-item-body">
        <div class="room-item-title">${escapeHtml(r.title)}</div>
        <div class="room-item-sub">${escapeHtml(r.workspace_dir.split(/[\\/]/).pop() || r.workspace_dir)}</div>
      </div>
      ${statusPill}
      ${r.unread_count > 0 ? `<span class="unread-dot">${r.unread_count}</span>` : ""}
      <button class="room-del-btn" title="删除会话">${SVG.close}</button>
    `;
    el.addEventListener("click", (e) => {
      if (e.target.closest(".room-del-btn")) {
        e.stopPropagation();
        openDeleteRoomModal(r);
        return;
      }
      selectRoom(r.id);
    });
    list.appendChild(el);
  }
}

function updateNavButtons() {
  $("btn-nav-back").disabled = state.navIndex <= 0;
  $("btn-nav-fwd").disabled = state.navIndex < 0 || state.navIndex >= state.navHistory.length - 1;
}

async function selectRoom(roomId, fromHistory = false) {
  if (state.live.active && roomId !== state.activeRoomId) {
    stopLiveCall();
    showToast("已切换会话，上一段 Live 通话已自动挂断");
  }
  const prevRoomId = state.activeRoomId;
  // Snapshot current room into in-memory cache so switching back is 0ms instantaneous!
  if (prevRoomId && state.activeRoom && prevRoomId !== roomId) {
    state.roomCache.set(prevRoomId, {
      room: state.activeRoom,
      messages: state.messages || [],
      busy_engines: state.busyEngines || [],
      queued_engines: state.queuedEngines || {},
      queue_items: state.queueItems || [],
    });
  }
  if (!fromHistory && roomId !== state.activeRoomId) {
    state.navHistory = state.navHistory.slice(0, state.navIndex + 1);
    state.navHistory.push(roomId);
    state.navIndex = state.navHistory.length - 1;
  }
  updateNavButtons();
  const prevEditId = state.editingQueueId;
  if (prevRoomId && prevEditId && prevRoomId !== roomId) {
    api(`/api/rooms/${prevRoomId}/queue/${prevEditId}`, {
      method: "PATCH",
      body: JSON.stringify({ editing: false }),
    }).catch(() => {});
  }
  const reqSeq = ++state.selectRoomSeq;
  state.activeRoomId = roomId;
  if (isMobileViewport()) closeMobileDrawer();

  const r = state.rooms.find((x) => x.id === roomId);
  if (r) r.unread_count = 0;

  // 0ms Optimistic Switch: immediately highlight room, update header & render cached messages (ZERO public-tunnel lag!)
  const cached = state.roomCache.get(roomId);
  state.fsCurrentPath = "";
  state.extraQueuedTargets.clear();
  state.editingQueueId = null;
  state.openSteerPopoverId = null;
  closeHeaderMenus();
  hideSelectionToolbar();
  state.pendingReply = null;
  state.activeWorktreeTarget = "main";
  state.diffNotes = [];
  state.openDiffNoteKey = null;
  setCrossReviewMode(false, { focus: false });
  renderPendingReply();

  if (cached) {
    state.activeRoom = cached.room || r || state.activeRoom;
    state.messages = cached.messages || [];
    state.busyEngines = cached.busy_engines || [];
    state.queuedEngines = cached.queued_engines || {};
    state.queueItems = cached.queue_items || [];
    renderRoomList();
    renderRoomHeader();
    renderBusyBar();
    syncBottomControls();
    renderAllMessages();
  } else {
    if (r) state.activeRoom = r;
    renderRoomList();
    renderRoomHeader();
    syncBottomControls();
    const listEl = $("message-list");
    if (listEl) {
      listEl.innerHTML = `<div class="muted-text" style="padding:36px 16px;text-align:center;font-size:13px"><span class="spin-dot"></span> 正在同步会话记录…</div>`;
    }
  }

  api("/api/notifications/read", { method: "POST", body: JSON.stringify({ room_id: roomId }) })
    .then((d) => {
      if (d) {
        state.inbox = d;
        if (d.room_statuses) state.roomStatuses = d.room_statuses;
        renderInboxBadge();
        renderRoomList();
      }
    })
    .catch(() => {});
  loadSkills(roomId).catch(() => {});

  const msgLimit = (isMobileViewport() || isRemoteWebClient()) ? "?limit=60" : "";
  let data;
  try {
    data = await api(`/api/rooms/${roomId}/messages${msgLimit}`);
  } catch (err) {
    if (reqSeq === state.selectRoomSeq && !cached) {
      const listEl = $("message-list");
      if (listEl) {
        listEl.innerHTML = `<div class="muted-text" style="padding:36px 16px;text-align:center;font-size:13px">加载会话失败，请点击左侧重新进入</div>`;
      }
    }
    return;
  }
  if (reqSeq !== state.selectRoomSeq || state.activeRoomId !== roomId) return;

  const freshMsgs = data.messages || [];
  const cachedLast = cached?.messages?.[cached.messages.length - 1];
  const freshLast = freshMsgs[freshMsgs.length - 1];
  const msgsChanged = !cached
    || cached.messages.length !== freshMsgs.length
    || cachedLast?.id !== freshLast?.id
    || (cachedLast?.content || "").length !== (freshLast?.content || "").length;

  state.roomCache.set(roomId, {
    room: data.room,
    messages: freshMsgs,
    busy_engines: data.busy_engines || [],
    queued_engines: data.queued_engines || {},
    queue_items: data.queue_items || [],
  });
  state.activeRoom = data.room;
  state.messages = freshMsgs;
  state.busyEngines = data.busy_engines || [];
  state.queuedEngines = data.queued_engines || {};
  state.queueItems = data.queue_items || [];
  if (document.querySelector(".rtab.active")?.dataset?.tab === "files" && !$("app")?.classList.contains("right-collapsed")) {
    loadFileExplorer("", { silent: true });
  }
  renderRoomHeader();
  renderBusyBar();
  syncBottomControls();
  if (msgsChanged) {
    renderAllMessages();
  }
  // Skip heavy right-panel fetches (worktree, git diff, terminal, memory) when right panel is hidden on mobile!
  const rightOpen = !$("app")?.classList.contains("right-collapsed") && !isMobileViewport();
  if (rightOpen) {
    refreshRoomWorktrees().then(() => refreshGitDiff());
    loadTerminalHistory();
    loadWorkspaceMemory();
  }
}

const CIRCLED_NUMS = ["①", "②", "③", "④", "⑤", "⑥"];

function getNormalizedRelayOrder(room) {
  const members = room?.members || [];
  const raw = Array.isArray(room?.relay_order) ? room.relay_order : [];
  const memberSet = new Set(members);
  const out = [];
  for (const id of raw) {
    if (memberSet.has(id) && !out.includes(id)) out.push(id);
  }
  for (const id of members) {
    if (!out.includes(id)) out.push(id);
  }
  return out;
}

async function saveRelayOrder(nextOrder) {
  if (!state.activeRoomId || !state.activeRoom) return;
  state.activeRoom.relay_order = [...nextOrder];
  renderRelayOrderBar();
  try {
    await api(`/api/rooms/${state.activeRoomId}`, {
      method: "PATCH",
      body: JSON.stringify({ relay_order: nextOrder, emit_divider: false }),
    });
  } catch (err) {
    showToast("保存接力顺序失败：" + err.message);
  }
}

function renderRelayOrderBar() {
  const bar = $("relay-order-bar");
  if (!bar) return;
  const r = state.activeRoom;
  const modeVal = r?.collab_mode === "relay" || r?.collab_mode === "pipeline" ? "relay" : "natural";
  if (!r || r.members.length <= 1 || modeVal !== "relay") {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }

  const order = getNormalizedRelayOrder(r);
  const total = order.length;
  const roleLabel = (idx) => (idx === 0 ? "首发" : idx === total - 1 ? "收口" : "深化");

  bar.classList.remove("hidden");
  bar.innerHTML = `
    <div class="relay-order-inner">
      <span class="relay-order-label" title="成员将严格按此顺序依次接力发言，可拖动卡片或点左右箭头自由调整">接力顺序</span>
      <div class="relay-order-chain">
        ${order.map((engId, idx) => {
          const am = agentMeta(engId);
          const num = CIRCLED_NUMS[idx] || `${idx + 1}.`;
          const role = roleLabel(idx);
          return `
            <div class="relay-chip chip-${am.cls}" draggable="true" data-relay-idx="${idx}" title="第 ${idx + 1}/${total} 棒（${role}）· 拖动或点击箭头可调序">
              <span class="relay-step-num">${num}</span>
              <span class="relay-chip-icon">${am.icon}</span>
              <span class="relay-chip-name">${escapeHtml(am.name)}</span>
              <span class="relay-chip-role">${role}</span>
              <span class="relay-chip-moves">
                <button class="relay-move-btn" data-move-idx="${idx}" data-dir="-1" title="前移一位" ${idx === 0 ? "disabled" : ""}>${SVG.chevLeft}</button>
                <button class="relay-move-btn" data-move-idx="${idx}" data-dir="1" title="后移一位" ${idx === total - 1 ? "disabled" : ""}>${SVG.chevRight}</button>
              </span>
            </div>
            ${idx < total - 1 ? `<span class="relay-arrow" aria-hidden="true">→</span>` : ""}
          `;
        }).join("")}
      </div>
      <span class="relay-order-hint">拖动或点箭头调序</span>
    </div>
  `;

  bar.querySelectorAll("[data-move-idx]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const idx = Number(btn.dataset.moveIdx);
      const dir = Number(btn.dataset.dir);
      const target = idx + dir;
      if (target < 0 || target >= order.length) return;
      const next = [...order];
      [next[idx], next[target]] = [next[target], next[idx]];
      saveRelayOrder(next);
    });
  });

  bar.querySelectorAll(".relay-chip").forEach((chip) => {
    const idx = Number(chip.dataset.relayIdx);
    chip.addEventListener("dragstart", (e) => {
      state.relayDragIndex = idx;
      chip.classList.add("dragging");
      try { e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", String(idx)); } catch {}
    });
    chip.addEventListener("dragover", (e) => {
      if (state.relayDragIndex < 0) return;
      e.preventDefault();
      e.stopPropagation();
      if (state.relayDragIndex !== idx) chip.classList.add("drag-over");
    });
    chip.addEventListener("dragleave", () => chip.classList.remove("drag-over"));
    chip.addEventListener("drop", (e) => {
      if (state.relayDragIndex < 0) return;
      e.preventDefault();
      e.stopPropagation();
      chip.classList.remove("drag-over");
      const from = state.relayDragIndex;
      state.relayDragIndex = -1;
      if (from < 0 || from === idx || from >= order.length) return;
      const next = [...order];
      const [moved] = next.splice(from, 1);
      next.splice(idx, 0, moved);
      saveRelayOrder(next);
    });
    chip.addEventListener("dragend", () => {
      state.relayDragIndex = -1;
      bar.querySelectorAll(".relay-chip").forEach((c) => c.classList.remove("dragging", "drag-over"));
    });
  });
}

function renderRoomHeader() {
  const r = state.activeRoom;
  if (!r) return;
  $("active-room-title").textContent = r.title;
  const isGroup = r.members.length > 1;
  $("active-room-badge").textContent = isGroup ? `${r.members.length} 位伙伴` : agentMeta(r.members[0]).name;
  const inviteBtn = $("btn-invite-peer");
  const remainCount = AGENT_REGISTRY.filter((ag) => !r.members.includes(ag.id)).length;
  inviteBtn.classList.remove("hidden");
  inviteBtn.textContent = remainCount > 0 ? "+ 邀请成员" : "管理成员";
  inviteBtn.title = remainCount > 0
    ? "邀请其他智能体加入当前对话，共享历史上下文继续协作"
    : "查看或管理当前群聊成员";
  $("active-workspace").textContent = r.workspace_dir;
  const modeVal = r.collab_mode === "relay" || r.collab_mode === "pipeline" ? "relay" : "natural";
  const shareVal = ["facts", "digest", "off"].includes(r.thought_share) ? r.thought_share : "facts";
  renderHeaderModeControls(isGroup, modeVal, shareVal);
  $("btn-cross-review").classList.toggle("hidden", !isGroup);
  if (!isGroup && state.crossReviewMode) {
    setCrossReviewMode(false, { focus: false });
  } else if (state.crossReviewMode) {
    renderCrossReviewBar();
  }
  renderRelayOrderBar();
  renderRoutingPreview();
  const mobSub = $("mob-room-sub");
  if (mobSub) {
    const names = r.members.map((id) => agentMeta(id).name).slice(0, 3).join(" · ");
    const extra = r.members.length > 3 ? ` +${r.members.length - 3}` : "";
    const modeTxt = isGroup ? (modeVal === "relay" ? "接力" : "并行") : "单聊";
    mobSub.textContent = `${names}${extra} · ${modeTxt} ▾`;
  }
}

const COLLAB_MODE_LABELS = {
  natural: { label: "自然并行", tip: "全员同步思考、谁快谁先答；有成员忙碌时默认自动避让只发给空闲伙伴" },
  relay: { label: "接力串联", tip: "严格按顶部自定义顺序依次发言，后一位承接并审校前一位产出" },
};
const THOUGHT_SHARE_LABELS = {
  facts: { label: "纯净 · 同步态势", tip: "不互灌主观思绪，仅同步 1～2 行客观步骤进度与涉及文件，防冲突便统合" },
  digest: { label: "思绪摘要共享", tip: "纯本地 0ms 共享伙伴近期推理要点（≤280字），交叉评审时自动屏蔽" },
  off: { label: "完全隔离", tip: "不同步任何实时态势或思绪摘要，各位伙伴彻底独立思考" },
};

function closeHeaderMenus() {
  state.openHeaderMenu = null;
  $("menu-collab-mode")?.classList.add("hidden");
  $("menu-thought-share")?.classList.add("hidden");
  $("select-collab-mode")?.classList.remove("open");
  $("select-thought-share")?.classList.remove("open");
}

function renderHeaderModeControls(isGroup, modeVal, shareVal) {
  const cw = $("wrap-collab-mode");
  const sw = $("wrap-thought-share");
  if (cw) cw.classList.toggle("hidden", !isGroup);
  if (sw) sw.classList.toggle("hidden", !isGroup);

  const cm = COLLAB_MODE_LABELS[modeVal] || COLLAB_MODE_LABELS.natural;
  const cBtn = $("select-collab-mode");
  if (cBtn) {
    cBtn.dataset.value = modeVal;
    cBtn.title = `协作方式：${cm.label} — ${cm.tip}（点击切换）`;
  }
  const cLbl = $("lbl-collab-mode");
  if (cLbl) cLbl.textContent = cm.label;
  document.querySelectorAll("[data-collab-opt]").forEach((opt) => {
    opt.classList.toggle("active", opt.dataset.collabOpt === modeVal);
  });

  const sm = THOUGHT_SHARE_LABELS[shareVal] || THOUGHT_SHARE_LABELS.facts;
  const sBtn = $("select-thought-share");
  if (sBtn) {
    sBtn.dataset.value = shareVal;
    sBtn.title = `思绪策略：${sm.label} — ${sm.tip}（点击切换）`;
  }
  const sLbl = $("lbl-thought-share");
  if (sLbl) sLbl.textContent = sm.label;
  document.querySelectorAll("[data-thought-opt]").forEach((opt) => {
    opt.classList.toggle("active", opt.dataset.thoughtOpt === shareVal);
  });
}

const DRAFT_MENTION_PATTERNS = {
  codex: /@(?:codex|gpt)\b/i,
  antigravity: /@(?:antigravity|agy|gemini)\b/i,
  claude: /@(?:claude|claude\s*code)\b/i,
  muse: /@(?:muse|muse\s*code|muse\s*spark)\b/i,
  deepseek: /@(?:deepseek|ds|深度求索)\b/i,
  doubao: /@(?:doubao|豆包)/i,
};
const DRAFT_MENTION_ALL_RE = /@(?:全体|all|everyone|both)\b/i;

function parseDraftMentions(text, members) {
  const s = String(text || "");
  if (DRAFT_MENTION_ALL_RE.test(s)) return [...members];
  return members.filter((m) => DRAFT_MENTION_PATTERNS[m] && DRAFT_MENTION_PATTERNS[m].test(s));
}

function parseSpecificDraftMentions(text, members) {
  const s = String(text || "");
  return members.filter((m) => DRAFT_MENTION_PATTERNS[m] && DRAFT_MENTION_PATTERNS[m].test(s));
}

const DEFAULT_COMPOSER_PLACEHOLDER = "发消息给星屿… 输入 @ 可指定伙伴或引用工作区文件，支持拖拽与 Ctrl+V 贴图";
const CROSS_REVIEW_PLACEHOLDER = "请输入要交叉评审的目标、范围或关注重点（也可拖拽文件或引用历史消息），按 Enter 发起同步只读盲评…";
const CROSS_REVIEW_STARTERS = [
  { label: "审查最新代码改动", text: "请严格审查当前工作区最新的代码改动，重点排查逻辑缺陷、边界条件与潜在回归。" },
  { label: "审查上一轮方案与结论", text: "请独立审查上一轮讨论中给出的方案与结论，找出遗漏前提、推理漏洞或更优替代思路。" },
  { label: "排查性能与并发隐患", text: "请重点排查核心链路的性能瓶颈、并发竞态与异常处理隐患，并给出可落地的改进建议。" },
];

function setCrossReviewMode(enabled, { focus = true } = {}) {
  const r = state.activeRoom;
  const canEnable = Boolean(enabled && r && Array.isArray(r.members) && r.members.length > 1);
  state.crossReviewMode = canEnable;
  if (canEnable) {
    state.crossReviewTargets = new Set(r.members);
  } else {
    state.crossReviewTargets.clear();
  }
  const btn = $("btn-cross-review");
  if (btn) {
    btn.classList.toggle("cross-review-on", canEnable);
    btn.setAttribute("aria-pressed", canEnable ? "true" : "false");
    btn.title = canEnable
      ? "当前处于交叉评审模式（点击退出，或按 Esc 退出）"
      : "进入 / 退出交叉评审模式：输入评审目标与关注点后，由所选伙伴同步以只读权限独立盲评";
  }
  const card = $("composer-card");
  if (card) card.classList.toggle("cross-review-active", canEnable);
  const inp = $("composer-input");
  if (inp) {
    inp.placeholder = canEnable ? CROSS_REVIEW_PLACEHOLDER : DEFAULT_COMPOSER_PLACEHOLDER;
    if (canEnable && focus) inp.focus();
  }
  updateAtChipTitles();
  renderCrossReviewBar(true);
  updateComposerActionBtn();
  renderRoutingPreview();
}

function renderCrossReviewBar(force = true) {
  const bar = $("cross-review-bar");
  if (!bar) return;
  const r = state.activeRoom;
  if (!state.crossReviewMode || !r || r.members.length <= 1) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    delete bar.dataset.renderKey;
    return;
  }
  const mems = r.members;
  for (const id of [...state.crossReviewTargets]) {
    if (!mems.includes(id)) state.crossReviewTargets.delete(id);
  }
  if (state.crossReviewTargets.size === 0) {
    for (const id of mems) state.crossReviewTargets.add(id);
  }
  const draft = $("composer-input")?.value || "";
  const mentionedSpecific = parseSpecificDraftMentions(draft, mems);
  const mentionAll = DRAFT_MENTION_ALL_RE.test(draft);
  const selSorted = [...state.crossReviewTargets].sort().join(",");
  const renderKey = [r.id, mems.join(","), selSorted, mentionedSpecific.join(","), mentionAll ? "1" : "0"].join("|");
  if (!force && bar.dataset.renderKey === renderKey) {
    return;
  }
  bar.dataset.renderKey = renderKey;

  const selCnt = state.crossReviewTargets.size;
  const peersHtml = mems.map((id) => {
    const am = agentMeta(id);
    const on = state.crossReviewTargets.has(id);
    return `<button type="button" class="cr-peer-chip ${on ? "selected" : ""}" data-cr-peer="${escapeHtml(id)}" title="${on ? `点击取消让 ${escapeHtml(am.name)} 参与本次评审` : `点击加入 ${escapeHtml(am.name)} 参与本次评审`}"><span class="cr-peer-check">${on ? "✓" : "○"}</span><span>${escapeHtml(am.name)}</span></button>`;
  }).join("");
  const allBtn = selCnt < mems.length
    ? `<button type="button" class="cr-select-all" id="btn-cr-select-all">全选</button>`
    : "";
  const startersHtml = CROSS_REVIEW_STARTERS.map((s, idx) =>
    `<button type="button" class="cr-quick-chip" data-cr-starter="${idx}" title="点击填入输入框，可修改后再发送">${escapeHtml(s.label)}</button>`
  ).join("");

  let mentionWarnHtml = "";
  if (mentionedSpecific.length > 0) {
    const mentionedNames = mentionedSpecific.map((id) => agentMeta(id).name).join("、");
    const others = mems.filter((id) => !mentionedSpecific.includes(id));
    const isOnlyMentioned = selCnt === mentionedSpecific.length && mentionedSpecific.every((id) => state.crossReviewTargets.has(id));
    const isExcludingMentioned = others.length > 0 && selCnt === others.length && others.every((id) => state.crossReviewTargets.has(id));
    let warnTxt = `检测到正文含 @${mentionedNames}：交叉评审以「上方勾选名单」为准，不会因 @ 取消其他参评者。`;
    if (isOnlyMentioned) {
      warnTxt = `正文含 @${mentionedNames}，当前已设为仅由 ${mentionedNames} 评审（如需全员盲评可点上方「全选」）。`;
    } else if (isExcludingMentioned) {
      warnTxt = `正文含 @${mentionedNames}，当前已排除 TA，由其余 ${others.length} 位伙伴独立盲评 TA 的产出。`;
    }
    const onlyBtn = !isOnlyMentioned
      ? `<button type="button" class="cr-mention-act" data-cr-only-mentioned="1">仅让 ${escapeHtml(mentionedNames)} 评审</button>`
      : "";
    const exclBtn = others.length > 0 && !isExcludingMentioned
      ? `<button type="button" class="cr-mention-act" data-cr-exclude-mentioned="1">排除 ${escapeHtml(mentionedNames)}（让其余伙伴盲评）</button>`
      : "";
    mentionWarnHtml = `
      <div class="cr-mention-warn">
        <span class="cr-mention-warn-txt">💡 ${escapeHtml(warnTxt)}</span>
        ${onlyBtn}
        ${exclBtn}
      </div>`;
  } else if (mentionAll && selCnt < mems.length) {
    mentionWarnHtml = `
      <div class="cr-mention-warn">
        <span class="cr-mention-warn-txt">💡 检测到正文含 @全体，但当前仅勾选 ${selCnt}/${mems.length} 位参评伙伴（交叉评审以上方勾选名单为准）。</span>
        <button type="button" class="cr-mention-act" data-cr-select-all-mentioned="1">一键全选参评</button>
      </div>`;
  }

  bar.classList.remove("hidden");
  bar.innerHTML = `
    <div class="cr-bar-head">
      <div class="cr-bar-title-wrap">
        <span class="cr-badge">交叉评审模式 · 只读盲评</span>
        <span class="cr-desc">请先描述要评审的目标与关注点，发送后所选伙伴同步独立盲评（屏蔽彼此思绪、严禁改文件），发完自动退出</span>
      </div>
      <button type="button" id="btn-exit-cross-review" class="cr-exit-btn" title="退出交叉评审模式 (Esc)">退出评审 ×</button>
    </div>
    <div class="cr-bar-row">
      <span class="cr-row-label">参评伙伴（${selCnt}/${mems.length}）：</span>
      ${peersHtml}
      ${allBtn}
    </div>
    ${mentionWarnHtml}
    <div class="cr-bar-row">
      <span class="cr-row-label">快速填入：</span>
      ${startersHtml}
    </div>
  `;

  $("btn-exit-cross-review")?.addEventListener("click", () => setCrossReviewMode(false, { focus: false }));
  $("btn-cr-select-all")?.addEventListener("click", () => {
    for (const id of mems) state.crossReviewTargets.add(id);
    renderCrossReviewBar(true);
    $("composer-input")?.focus();
  });
  bar.querySelector("[data-cr-only-mentioned]")?.addEventListener("click", () => {
    state.crossReviewTargets = new Set(mentionedSpecific);
    renderCrossReviewBar(true);
    $("composer-input")?.focus();
  });
  bar.querySelector("[data-cr-exclude-mentioned]")?.addEventListener("click", () => {
    const others = mems.filter((id) => !mentionedSpecific.includes(id));
    if (others.length) state.crossReviewTargets = new Set(others);
    renderCrossReviewBar(true);
    $("composer-input")?.focus();
  });
  bar.querySelector("[data-cr-select-all-mentioned]")?.addEventListener("click", () => {
    for (const id of mems) state.crossReviewTargets.add(id);
    renderCrossReviewBar(true);
    $("composer-input")?.focus();
  });
  bar.querySelectorAll("[data-cr-peer]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.crPeer;
      if (state.crossReviewTargets.has(id)) {
        if (state.crossReviewTargets.size <= 1) {
          showToast("至少需要保留 1 位参评伙伴", 2000);
          return;
        }
        state.crossReviewTargets.delete(id);
      } else {
        state.crossReviewTargets.add(id);
      }
      renderCrossReviewBar(true);
      $("composer-input")?.focus();
    });
  });
  bar.querySelectorAll("[data-cr-starter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const s = CROSS_REVIEW_STARTERS[Number(btn.dataset.crStarter)];
      if (!s) return;
      const inp = $("composer-input");
      if (!inp) return;
      inp.value = s.text;
      autoGrowInput();
      inp.focus();
      inp.setSelectionRange(inp.value.length, inp.value.length);
    });
  });
}

function isStopActionMode() {
  const hasDraft = Boolean(($("composer-input")?.value || "").trim() || state.pendingAttachments.length || (state.crossReviewMode && state.pendingReply));
  return (state.busyEngines || []).length > 0 && !hasDraft;
}

function updateComposerActionBtn() {
  const btn = $("btn-send");
  if (!btn) return;
  const stopMode = isStopActionMode();
  btn.classList.toggle("stop", stopMode);
  btn.classList.toggle("cross-review", !stopMode && state.crossReviewMode);
  btn.innerHTML = stopMode ? SVG.stop : SVG.send;
  btn.title = stopMode
    ? "中止全部正在运行的伙伴（输入文字将自动切换为发送）"
    : (state.crossReviewMode ? "发起交叉评审 (Enter)" : "发送 (Enter)");
}

function renderRoutingPreview() {
  const bar = $("routing-preview-bar");
  if (!bar) return;
  if (state.crossReviewMode) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  const r = state.activeRoom;
  const busySet = new Set(state.busyEngines || []);
  // Prune any extra queued toggles that are no longer busy
  for (const id of [...state.extraQueuedTargets]) {
    if (!busySet.has(id)) state.extraQueuedTargets.delete(id);
  }
  if (!r || r.members.length <= 1 || busySet.size === 0) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }

  const members = r.members;
  const draft = $("composer-input")?.value || "";
  const explicit = parseDraftMentions(draft, members);
  const idleMems = members.filter((m) => !busySet.has(m));
  const busyMems = members.filter((m) => busySet.has(m));

  bar.classList.remove("hidden");
  if (explicit.length > 0) {
    const chips = explicit.map((m) => {
      const am = agentMeta(m);
      const isB = busySet.has(m);
      return `<span class="route-pill ${isB ? "queued" : "now"}">${isB ? "⏳" : "✓"} ${escapeHtml(am.name)} · ${isB ? "完成后排队" : "立即"}</span>`;
    }).join("");
    const untouched = members.filter((m) => !explicit.includes(m)).map((m) => agentMeta(m).name);
    bar.innerHTML = `
      <span class="route-label">将发给：</span>
      ${chips}
      ${untouched.length ? `<span class="route-muted">${escapeHtml(untouched.join("、"))} 不受打扰</span>` : ""}
    `;
    return;
  }

  if (idleMems.length > 0) {
    const idleChips = idleMems.map((m) => `<span class="route-pill now">✓ ${escapeHtml(agentMeta(m).name)} · 立即</span>`).join("");
    const busyControls = busyMems.map((m) => {
      const am = agentMeta(m);
      const included = state.extraQueuedTargets.has(m);
      if (included) {
        return `<button type="button" class="route-pill queued clickable" data-toggle-extra="${escapeHtml(m)}" title="点击取消排队，改回免打扰">⏳ ${escapeHtml(am.name)} · 完成后排队 ×</button>`;
      }
      return `<span class="route-muted">${escapeHtml(am.name)} 工作中已免打扰</span><button type="button" class="route-add-btn" data-toggle-extra="${escapeHtml(m)}" title="将本次消息同时加入 ${escapeHtml(am.name)} 的待发队列（不打断当前任务）">+ 加入排队</button>`;
    }).join("");
    bar.innerHTML = `<span class="route-label">将发给：</span>${idleChips}<span class="route-sep">·</span>${busyControls}`;
    bar.querySelectorAll("[data-toggle-extra]").forEach((el) => {
      el.addEventListener("click", () => {
        const id = el.dataset.toggleExtra;
        if (state.extraQueuedTargets.has(id)) state.extraQueuedTargets.delete(id);
        else state.extraQueuedTargets.add(id);
        renderRoutingPreview();
        $("composer-input")?.focus();
      });
    });
    return;
  }

  // All members busy
  bar.innerHTML = `
    <span class="route-label">将发给：</span>
    <span class="route-pill queued">⏳ 全员完成后自动排队</span>
    <span class="route-muted">默认做完当前任务再读；发出后可在上方编辑、撤回或点「⚡ 实时引导」插队</span>
  `;
}

async function setQueueItemEditingLock(qid, editing) {
  if (!state.activeRoomId || !qid) return;
  try {
    await api(`/api/rooms/${state.activeRoomId}/queue/${qid}`, {
      method: "PATCH",
      body: JSON.stringify({ editing: Boolean(editing) }),
    });
  } catch {}
}

async function triggerQueueSteer(qid, engines, triggerBtn = null) {
  if (!state.activeRoomId || !qid) return;
  const restore = setBtnLoading(triggerBtn, "引导中…");
  try {
    await api(`/api/rooms/${state.activeRoomId}/queue/${qid}/steer`, {
      method: "POST",
      body: JSON.stringify({ engines }),
    });
    state.openSteerPopoverId = null;
  } catch (err) {
    showToast(err.message || "实时引导失败");
    renderPendingQueueStrip();
  } finally {
    restore();
  }
}

function renderPendingQueueStrip(forceRebuild = false) {
  const strip = $("pending-queue-strip");
  if (!strip) return;
  const items = state.queueItems || [];
  if (!items.length) {
    state.editingQueueId = null;
    state.openSteerPopoverId = null;
    strip.classList.add("hidden");
    strip.innerHTML = "";
    return;
  }

  // Never clobber an active focused inline edit input when background room_busy events arrive!
  if (!forceRebuild && state.editingQueueId) {
    const activeInp = strip.querySelector(`[data-qedit-input="${CSS.escape(state.editingQueueId)}"]`);
    if (activeInp && items.some((x) => x.id === state.editingQueueId)) {
      return;
    }
  }
  if (state.openSteerPopoverId && !items.some((x) => x.id === state.openSteerPopoverId)) {
    state.openSteerPopoverId = null;
  }

  strip.classList.remove("hidden");
  const hintHtml = `
    <div class="queue-header-hint">
      <span>⏳ <strong>排队</strong>：等伙伴做完当前任务再读取 · <strong>⚡ 实时引导</strong>：立即插队边做边读（不丢原任务）</span>
    </div>`;

  const rowsHtml = items.map((it) => {
    const names = (it.targets || []).map((id) => agentMeta(id).name).join(" · ");
    const tag = it.is_relay ? `待接力（${names}）` : `待 ${names}`;
    const startedNames = (it.started_targets || []).map((id) => agentMeta(id).name).join("、");
    const startedBadge = startedNames ? `<span class="queue-started-note">${escapeHtml(startedNames)} 已开始</span>` : "";
    const isEditing = state.editingQueueId === it.id;

    if (isEditing) {
      return `
        <div class="queue-item editing" data-qid="${escapeHtml(it.id)}">
          <span class="queue-tag">⏳ ${escapeHtml(tag)}</span>
          <span class="queue-lock-badge" title="编辑期间已暂停自动发送，保存或取消后恢复">编辑锁定中</span>
          <input type="text" class="queue-edit-input" data-qedit-input="${escapeHtml(it.id)}" value="${escapeHtml(it.content)}" />
          <div class="queue-acts">
            <button type="button" class="queue-btn primary" data-qsave="${escapeHtml(it.id)}">保存</button>
            <button type="button" class="queue-btn" data-qcancel="${escapeHtml(it.id)}">取消</button>
          </div>
        </div>`;
    }

    const steerable = Array.isArray(it.steerable_engines)
      ? it.steerable_engines
      : it.can_steer_codex
      ? ["codex"]
      : [];
    const nonSteerable = (it.targets || []).filter((e) => !steerable.includes(e));

    let steerHtml = "";
    if (steerable.length === 1) {
      const sEng = steerable[0];
      const sName = agentMeta(sEng).name;
      steerHtml = `<button type="button" class="queue-btn steer" data-qsteer-one="${escapeHtml(it.id)}" data-qsteer-eng="${escapeHtml(sEng)}" title="立即插队引导运行中的 ${escapeHtml(sName)}：边做手头任务边读取此消息，不丢原进度">⚡ 实时引导 ${escapeHtml(sName)}</button>`;
    } else if (steerable.length >= 2) {
      const popOpen = state.openSteerPopoverId === it.id;
      if (!state.steerPickerChecks[it.id]) {
        state.steerPickerChecks[it.id] = new Set(steerable);
      }
      const checkedSet = state.steerPickerChecks[it.id];
      const allNames = steerable.map((e) => agentMeta(e).name).join(" + ");
      const popHtml = popOpen
        ? `
          <div class="steer-popover" data-steer-pop="${escapeHtml(it.id)}">
            <button type="button" class="steer-pop-all" data-qsteer-all="${escapeHtml(it.id)}">⚡ 全部立即引导（${escapeHtml(allNames)}）</button>
            <div class="steer-pop-sub">或只引导选中的运行中伙伴：</div>
            <div class="steer-pop-list">
              ${steerable.map((e) => `
                <label class="steer-pop-row">
                  <input type="checkbox" data-qsteer-chk="${escapeHtml(it.id)}" value="${escapeHtml(e)}" ${checkedSet.has(e) ? "checked" : ""} />
                  <span>${escapeHtml(agentMeta(e).name)}</span>
                </label>`).join("")}
              ${nonSteerable.map((e) => `
                <div class="steer-pop-row muted">${escapeHtml(agentMeta(e).name)} · 单轮引擎，本轮完成后自动执行</div>`).join("")}
            </div>
            <div class="steer-pop-foot">
              <span class="steer-pop-tip">边做边读，不丢当前进度</span>
              <button type="button" class="queue-btn primary" data-qsteer-sel="${escapeHtml(it.id)}">引导所选</button>
            </div>
          </div>`
        : "";
      steerHtml = `
        <div class="queue-steer-wrap">
          <button type="button" class="queue-btn steer" data-qsteer-toggle="${escapeHtml(it.id)}" title="选择实时引导单个、多个或全部运行中的伙伴">⚡ 实时引导 ▾</button>
          ${popHtml}
        </div>`;
    }

    return `
      <div class="queue-item" data-qid="${escapeHtml(it.id)}">
        <span class="queue-tag">⏳ ${escapeHtml(tag)}</span>
        ${startedBadge}
        <span class="queue-text" title="${escapeHtml(it.content)}">${escapeHtml(it.content)}</span>
        <div class="queue-acts">
          ${steerHtml}
          <button type="button" class="queue-btn" data-qedit="${escapeHtml(it.id)}" title="修改排队消息内容（编辑期间不会自动抢发）">编辑</button>
          <button type="button" class="queue-btn danger" data-qdel="${escapeHtml(it.id)}" title="撤回这条排队消息">${SVG.close}</button>
        </div>
      </div>`;
  }).join("");

  strip.innerHTML = hintHtml + rowsHtml;

  strip.querySelectorAll("[data-qedit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const qid = btn.dataset.qedit;
      state.editingQueueId = qid;
      state.openSteerPopoverId = null;
      setQueueItemEditingLock(qid, true);
      renderPendingQueueStrip(true);
      const inp = strip.querySelector(`[data-qedit-input="${CSS.escape(qid)}"]`);
      if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
    });
  });
  const cancelEdit = (qid) => {
    state.editingQueueId = null;
    setQueueItemEditingLock(qid, false);
    renderPendingQueueStrip(true);
  };
  strip.querySelectorAll("[data-qcancel]").forEach((btn) => {
    btn.addEventListener("click", () => cancelEdit(btn.dataset.qcancel));
  });
  const saveEdit = async (qid, saveBtn = null) => {
    const inp = strip.querySelector(`[data-qedit-input="${CSS.escape(qid)}"]`);
    const txt = (inp?.value || "").trim();
    if (!txt) { showToast("排队消息内容不能为空"); return; }
    const btn = saveBtn || strip.querySelector(`[data-qsave="${CSS.escape(qid)}"]`);
    const restore = setBtnLoading(btn, "保存中…");
    state.editingQueueId = null;
    try {
      await api(`/api/rooms/${state.activeRoomId}/queue/${qid}`, {
        method: "PATCH",
        body: JSON.stringify({ content: txt, editing: false }),
      });
    } catch (err) {
      showToast("修改失败：" + err.message);
      renderPendingQueueStrip(true);
    } finally {
      restore();
    }
  };
  strip.querySelectorAll("[data-qsave]").forEach((btn) => {
    btn.addEventListener("click", () => saveEdit(btn.dataset.qsave, btn));
  });
  strip.querySelectorAll("[data-qedit-input]").forEach((inp) => {
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); saveEdit(inp.dataset.qeditInput); }
      else if (e.key === "Escape") { e.stopPropagation(); cancelEdit(inp.dataset.qeditInput); }
    });
  });
  strip.querySelectorAll("[data-qdel]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const restore = setBtnLoading(btn, "");
      try {
        await api(`/api/rooms/${state.activeRoomId}/queue/${btn.dataset.qdel}`, { method: "DELETE" });
      } catch (err) {
        showToast("撤回失败：" + err.message);
      } finally {
        restore();
      }
    });
  });
  strip.querySelectorAll("[data-qsteer-one]").forEach((btn) => {
    btn.addEventListener("click", () => {
      triggerQueueSteer(btn.dataset.qsteerOne, [btn.dataset.qsteerEng], btn);
    });
  });
  strip.querySelectorAll("[data-qsteer-toggle]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      closeHeaderMenus();
      const qid = btn.dataset.qsteerToggle;
      state.openSteerPopoverId = state.openSteerPopoverId === qid ? null : qid;
      renderPendingQueueStrip(true);
    });
  });
  strip.querySelectorAll("[data-steer-pop]").forEach((pop) => {
    pop.addEventListener("click", (e) => e.stopPropagation());
  });
  strip.querySelectorAll("[data-qsteer-chk]").forEach((chk) => {
    chk.addEventListener("change", () => {
      const qid = chk.dataset.qsteerChk;
      if (!state.steerPickerChecks[qid]) state.steerPickerChecks[qid] = new Set();
      if (chk.checked) state.steerPickerChecks[qid].add(chk.value);
      else state.steerPickerChecks[qid].delete(chk.value);
    });
  });
  strip.querySelectorAll("[data-qsteer-all]").forEach((btn) => {
    btn.addEventListener("click", () => {
      triggerQueueSteer(btn.dataset.qsteerAll, ["all"], btn);
    });
  });
  strip.querySelectorAll("[data-qsteer-sel]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const qid = btn.dataset.qsteerSel;
      const chosen = [...(state.steerPickerChecks[qid] || [])];
      if (!chosen.length) {
        showToast("请至少勾选一位要引导的伙伴");
        return;
      }
      triggerQueueSteer(qid, chosen, btn);
    });
  });
}

function renderBusyBar() {
  const busyList = state.busyEngines || [];
  const qMap = state.queuedEngines || {};
  const busy = busyList.length > 0;
  $("busy-bar").classList.toggle("hidden", !busy);
  $("btn-stop-top").textContent = busyList.length > 1 ? "全部中止" : "中止";
  updateComposerActionBtn();
  renderRoutingPreview();
  renderPendingQueueStrip();
  if (!busy) {
    const pills = $("busy-pills");
    if (pills) pills.innerHTML = "";
    return;
  }
  const pills = $("busy-pills");
  if (!pills) return;
  pills.innerHTML = busyList.map((eng) => {
    const am = agentMeta(eng);
    const qCnt = Number(qMap[eng] || 0);
    return `
      <span class="busy-eng-pill pill-${am.cls}" title="点击 × 仅中止 ${escapeHtml(am.name)}（不影响其他正在运行的伙伴）">
        <span class="pulse-dot"></span>
        <span class="busy-eng-name">${escapeHtml(am.name)}</span>
        <span class="busy-eng-state">${qCnt > 0 ? `运行中 · 排队 ${qCnt}` : "运行中"}</span>
        <button class="busy-eng-stop" type="button" data-stop-eng="${escapeHtml(eng)}" title="仅中止 ${escapeHtml(am.name)}">${SVG.close}</button>
      </span>
    `;
  }).join("");
  pills.querySelectorAll("[data-stop-eng]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      if (!state.activeRoomId) return;
      const restore = setBtnLoading(btn, "");
      try {
        await api(`/api/rooms/${state.activeRoomId}/stop`, {
          method: "POST",
          body: JSON.stringify({ engine: btn.dataset.stopEng }),
        });
      } catch (err) {
        showToast("中止失败：" + (err.message || err));
      } finally {
        restore();
      }
    });
  });
}

// ---------- Daily Curated Suggestions & Welcome Canvas ----------

function getDailySuggestions() {
  const r = state.activeRoom;
  const key = !r || r.members.length > 1 ? "group" : r.members[0] === "codex" ? "codex" : "antigravity";
  const pool = SUGGESTION_POOLS[key] || SUGGESTION_POOLS.group;
  const d = new Date();
  const daySeed = d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate();
  const start = ((daySeed % pool.length) + state.suggestionOffset * 3) % pool.length;
  const picked = [];
  for (let i = 0; i < 3; i++) picked.push(pool[(start + i) % pool.length]);
  return picked;
}

function renderAllMessages() {
  const list = $("message-list");
  list.innerHTML = "";
  if (!state.messages.length) {
    list.appendChild(buildWelcomeEl());
    $("btn-scroll-bottom")?.classList.add("hidden");
    return;
  }
  for (const m of state.messages) appendMessageEl(m);
  scrollToBottom(true);
}

function buildWelcomeEl() {
  const r = state.activeRoom;
  const isGroup = !r || r.members.length > 1;
  const memberNames = r
    ? r.members.map((m) => agentMeta(m).name).join(" 与 ")
    : "Codex 与 Antigravity";
  const isRelay = r && (r.collab_mode === "relay" || r.collab_mode === "pipeline");
  const subText = isGroup
    ? isRelay
      ? `${memberNames} 接力串联 · 严格按顶部自定义顺序依次深化与收口，点击箭头或拖拽即可调整顺序。`
      : `${memberNames} 同席并行 · 提问后全员同步思考作答，互见发言并支持随时引用任意消息或 @ 指定伙伴。`
    : `正在与 ${memberNames} 一对一对话 · 完整保留其原生工具、模型与上下文能力。`;

  const suggestions = getDailySuggestions();
  const div = document.createElement("div");
  div.className = "welcome-canvas";
  div.innerHTML = `
    <img class="welcome-logo" src="/static/favicon.svg" alt="星屿" />
    <div class="welcome-title">星屿 · Aether</div>
    <div class="welcome-sub">${escapeHtml(subText)}</div>
    <div class="welcome-chips-wrap">
      <div class="welcome-chips">
        ${suggestions.map((s) => `<button class="welcome-chip" data-seed="${escapeHtml(s.prompt)}">${escapeHtml(s.label)}</button>`).join("")}
      </div>
      <button class="welcome-shuffle" id="btn-shuffle-prompts" title="换一组推荐话题">${SVG.refresh}<span>换一组灵感</span></button>
    </div>
  `;
  div.querySelectorAll("[data-seed]").forEach((btn) => {
    btn.addEventListener("click", () => {
      $("composer-input").value = btn.dataset.seed;
      autoGrowInput();
      $("composer-input").focus();
    });
  });
  div.querySelector("#btn-shuffle-prompts").addEventListener("click", () => {
    state.suggestionOffset += 1;
    renderAllMessages();
  });
  return div;
}

function appendMessageEl(m) {
  $("message-list").appendChild(buildMessageEl(m));
}

function updateMessageDom(m) {
  const existing = document.querySelector(`[data-msg-id="${m.id}"]`);
  const next = buildMessageEl(m);
  if (existing) {
    const oldMap = new Map();
    existing.querySelectorAll("details[data-drawer-key]").forEach((d) => {
      oldMap.set(d.dataset.drawerKey, { open: d.open, streaming: existing.dataset.status === "streaming" });
    });
    next.querySelectorAll("details[data-drawer-key]").forEach((d) => {
      const key = d.dataset.drawerKey;
      const prev = oldMap.get(key);
      if (!prev) return;
      // Auto-collapse live steps checklist cleanly once message finishes streaming
      if (key === "steps" && prev.streaming && m.status !== "streaming") {
        d.open = false;
      } else {
        d.open = prev.open;
      }
    });
    existing.replaceWith(next);
  } else {
    appendMessageEl(m);
  }
}

function shortToolName(raw) {
  const s = String(raw || "工具").replace(/\s+/g, " ").trim();
  return s.length > 28 ? s.slice(0, 28) + "…" : s;
}

function buildMessageEl(m) {
  if (m.kind === "divider") {
    const div = document.createElement("div");
    div.className = "system-divider";
    div.dataset.msgId = m.id;
    const tip = m.meta?.tooltip ? `<span class="divider-info" title="${escapeHtml(m.meta.tooltip)}">i</span>` : "";
    div.innerHTML = `<span class="divider-pill">${SVG.cube}<span>${escapeHtml(m.content)}</span>${tip}</span>`;
    return div;
  }

  if (m.kind === "plan_card") {
    const card = document.createElement("div");
    card.className = "plan-card";
    card.dataset.msgId = m.id;
    const st = m.meta?.plan_status || "waiting";
    card.innerHTML = `
      <div class="plan-card-title">分工方案已对齐</div>
      <div class="plan-card-desc">${escapeHtml(m.content)}</div>
      <div class="plan-card-actions">
        ${
          st === "waiting"
            ? `<button class="mini-btn" data-approve="normal">批准开工并交叉核验</button>
               <button class="mini-btn ghost" data-approve="swap">互换角色开工</button>`
            : `<span class="dot-pill ok">${st === "swapped_running" ? "已互换角色开工" : "已批准执行"}</span>`
        }
      </div>
    `;
    card.querySelectorAll("[data-approve]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const siblings = [...card.querySelectorAll("[data-approve]")];
        siblings.forEach((b) => { if (b !== btn) b.disabled = true; });
        const restore = setBtnLoading(btn, "启动中…");
        try {
          await api(`/api/rooms/${state.activeRoomId}/approve-plan`, {
            method: "POST",
            body: JSON.stringify({ card_msg_id: m.id, swap_roles: btn.dataset.approve === "swap" }),
          });
        } catch (err) {
          showToast("批准失败：" + (err.message || err));
          siblings.forEach((b) => { if (b !== btn) b.disabled = false; });
        } finally {
          restore();
        }
      });
    });
    return card;
  }

  const row = document.createElement("div");
  row.className = `msg-row ${m.sender}`;
  row.dataset.msgId = m.id;
  row.dataset.status = m.status || "done";
  const isUser = m.sender === "user";
  const timeStr = new Date((m.created_at || Date.now() / 1000) * 1000).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });

  // Unified live progress (Antigravity / Codex / Claude / Muse / DeepSeek / Doubao)
  const isStreaming = m.status === "streaming";
  const runningTool = (m.tool_calls || []).find((t) => t.status === "running");
  const prog = m.meta?.progress || {};
  const progFocus = String(prog.focus || "").trim();
  const progSteps = Array.isArray(prog.steps) ? prog.steps : [];
  const progUpdates = Array.isArray(prog.updates) ? prog.updates : [];
  const progLiveStage = String(prog.live_stage || "").trim();

  let focusHtml = "";
  if (isStreaming && progFocus && (runningTool || !m.content || progLiveStage)) {
    focusHtml = `
      <div class="progress-focus-line" title="${escapeHtml(progFocus)}">
        <span class="pulse-dot"></span>
        <span class="progress-focus-text">${escapeHtml(progFocus)}</span>
      </div>`;
  }

  // Always-visible stage commentary timeline during work, preserved neatly after completion!
  let stageHtml = "";
  if (isStreaming && (progUpdates.length || progLiveStage)) {
    const itemsHtml = progUpdates.map((u, idx) => `
      <div class="stage-update-item">
        <span class="stage-update-tag">阶段 ${idx + 1}</span>${renderMarkdown(String(u.text || ""))}
      </div>`).join("");
    const liveHtml = progLiveStage
      ? `<div class="stage-update-item"><span class="stage-update-tag">当前进展</span>${renderMarkdown(progLiveStage)}</div>`
      : "";
    stageHtml = `
      <div class="stage-updates-live">
        <div class="stage-updates-head"><span class="pulse-dot"></span><span>阶段进展与小结</span></div>
        ${itemsHtml}${liveHtml}
      </div>`;
  } else if (!isStreaming && progUpdates.length) {
    const deduped = progUpdates.filter((u, idx) => {
      if (idx === progUpdates.length - 1 && m.content && String(u.text || "").trim() === String(m.content || "").trim()) {
        return false;
      }
      return Boolean(String(u.text || "").trim());
    });
    if (deduped.length) {
      const itemsHtml = deduped.map((u, idx) => `
        <div class="stage-update-item">
          <span class="stage-update-tag">阶段 ${idx + 1}</span>${renderMarkdown(String(u.text || ""))}
        </div>`).join("");
      stageHtml = `
        <details class="drawer stage-drawer" data-drawer-key="stages">
          <summary>${SVG.chev}<span class="drawer-summary-text">阶段进展小结 · ${deduped.length} 条</span></summary>
          <div class="stage-list">${itemsHtml}</div>
        </details>`;
    }
  }

  let stepsHtml = "";
  if (progSteps.length) {
    const doneCnt = progSteps.filter((s) => s.status === "done").length;
    const activeStep = progSteps.find((s) => s.status === "in_progress");
    const stepSummary = isStreaming
      ? activeStep
        ? `执行进度 · ${doneCnt}/${progSteps.length}（${escapeHtml(shortToolName(activeStep.title))}）`
        : `执行进度 · ${doneCnt}/${progSteps.length}`
      : `任务清单 · 已完成 ${doneCnt}/${progSteps.length} 步`;
    const stepItems = progSteps.map((s) => {
      const st = s.status || "pending";
      const icon = st === "done" ? "✓" : st === "in_progress" ? "●" : st === "failed" ? "✕" : st === "skipped" ? "–" : "○";
      return `<div class="step-row st-${escapeHtml(st)}"><span class="step-glyph">${icon}</span><span class="step-title">${escapeHtml(s.title)}</span></div>`;
    }).join("");
    stepsHtml = `
      <details class="drawer steps-drawer" data-drawer-key="steps" ${isStreaming ? "open" : ""}>
        <summary>${SVG.chev}${isStreaming ? `<span class="pulse-dot"></span>` : ""}<span class="drawer-summary-text">${stepSummary}</span></summary>
        <div class="steps-list">${stepItems}</div>
      </details>`;
  }

  // Thinking drawer: ALWAYS collapsed by default!
  // Both Antigravity & Codex (and all engines) show the pulsing blue dot while actively thinking/working!
  let thinkingHtml = "";
  if (m.thinking) {
    const isThinkingNow = isStreaming && !m.content;
    const label = isThinkingNow ? `思考中 · ${m.thinking.length} 字` : `已思考 · ${m.thinking.length} 字`;
    thinkingHtml = `
      <details class="drawer" data-drawer-key="thinking">
        <summary>${SVG.chev}${isThinkingNow ? `<span class="pulse-dot"></span>` : ""}<span class="drawer-summary-text">${label}</span></summary>
        <div class="thinking-body">${escapeHtml(m.thinking)}</div>
      </details>`;
  }

  // Tool calls drawer: ALWAYS collapsed by default, strictly concise single-line summary!
  let toolsHtml = "";
  if (m.tool_calls && m.tool_calls.length) {
    const toolActive = Boolean(runningTool) || (isStreaming && !m.content && !m.thinking);
    const toolSummary = runningTool
      ? `正在运行 ${escapeHtml(shortToolName(runningTool.name))}（共 ${m.tool_calls.length} 步）`
      : toolActive
      ? `执行中 · 已完成 ${m.tool_calls.length} 项操作`
      : `已执行 ${m.tool_calls.length} 项操作`;
    const items = m.tool_calls.map((tc) => {
      const badge = tc.status === "running" ? "进行中" : tc.status === "failed" ? "失败" : "完成";
      return `<div class="tool-item"><div class="tool-head"><span>${escapeHtml(shortToolName(tc.name))}</span><span class="muted-text">· ${badge}</span></div>${tc.detail ? `<div class="tool-detail">${escapeHtml(tc.detail)}</div>` : ""}</div>`;
    }).join("");
    toolsHtml = `
      <details class="drawer" data-drawer-key="tools">
        <summary>${SVG.chev}${toolActive ? `<span class="pulse-dot"></span>` : ""}<span class="drawer-summary-text">${toolSummary}</span></summary>
        <div class="tool-list">${items}</div>
      </details>`;
  }

  let attHtml = "";
  if (m.attachments && m.attachments.length) {
    const remoteClient = isRemoteWebClient();
    attHtml = `<div class="att-grid">${m.attachments.map((a) => {
      const pUrl = buildAuthedFsUrl(`/api/fs/preview?path=${encodeURIComponent(a.path)}`);
      const dUrl = buildAuthedFsUrl(`/api/fs/preview?path=${encodeURIComponent(a.path)}&download=1`);
      const thumb = a.is_inline_image
        ? `<img class="att-thumb" src="${escapeHtml(pUrl)}" data-preview-file="${escapeHtml(a.path)}" />`
        : `<span>${a.is_dir ? SVG.folder : SVG.file}</span>`;
      const routeBadge = a.routing_mode === "local_path_tool" ? " · 主机本地" : "";
      const btns = remoteClient
        ? (a.is_dir
          ? `<button class="msg-act-btn" data-browse-dir="${escapeHtml(a.path)}">浏览</button>`
          : `<button class="msg-act-btn" data-preview-file="${escapeHtml(a.path)}">预览</button>
             <button class="msg-act-btn" data-dl-url="${escapeHtml(dUrl)}" data-dl-name="${escapeHtml(a.name || "")}">下载</button>`)
        : `${a.is_dir ? "" : `<button class="msg-act-btn" data-preview-file="${escapeHtml(a.path)}">预览</button>`}
           <button class="msg-act-btn" data-reveal="${escapeHtml(a.path)}">定位</button>
           <button class="msg-act-btn" data-open="${escapeHtml(a.path)}">打开</button>`;
      return `
        <div class="att-card">
          ${thumb}
          <div class="att-info">
            <div class="att-name" title="${escapeHtml(a.path)}">${escapeHtml(a.name)}</div>
            <div class="att-sub">${escapeHtml(a.size_label || "")}${routeBadge}</div>
          </div>
          <div class="att-btns">${btns}</div>
        </div>`;
    }).join("")}</div>`;
  }

  const contentHtml = m.content
    ? renderMarkdown(m.content)
    : isStreaming && !m.thinking && !(m.tool_calls && m.tool_calls.length) && !progFocus && !progSteps.length && !progUpdates.length && !progLiveStage
    ? `<span class="streaming-inline-hint"><span class="pulse-dot"></span><span>正在思考…</span></span>`
    : "";

  if (isUser) {
    const liveTag = m.meta?.live ? `<span class="msg-badge" style="margin-right:6px">语音</span>` : "";
    const isCrossReview = Boolean(m.meta?.cross_review);
    const revEngs = isCrossReview && Array.isArray(m.meta?.review_targets) ? m.meta.review_targets : [];
    const tEngs = !isCrossReview && m.meta?.is_targeted && Array.isArray(m.meta?.target_engines) ? m.meta.target_engines : [];
    let targetRowHtml = "";
    if (isCrossReview) {
      const chips = revEngs.map((id) => {
        const am = agentMeta(id);
        return `<span class="msg-target-chip chip-${am.cls}">${escapeHtml(am.name)}</span>`;
      }).join("");
      targetRowHtml = `
        <div class="msg-review-row" title="由标注的伙伴同步以只读权限独立盲评（自动屏蔽彼此思绪摘要）">
          <span class="msg-review-badge">交叉评审 · 只读盲评</span>
          ${chips}
        </div>`;
    } else if (tEngs.length) {
      const chips = tEngs.map((id) => {
        const am = agentMeta(id);
        return `<span class="msg-target-chip chip-${am.cls}">${escapeHtml(am.name)}</span>`;
      }).join("");
      targetRowHtml = `
        <div class="msg-target-row" title="仅由标注的伙伴执行本条请求；群内其他伙伴可见该消息作为背景参考，但不会代为执行">
          <span class="msg-target-label">定向给</span>
          ${chips}
          <span class="msg-target-note">其他伙伴仅可见</span>
        </div>`;
    }
    const rt = m.meta?.reply_to;
    let quoteChipHtml = "";
    if (rt && (rt.msg_id || rt.selected_text)) {
      const qcls = rt.sender === "user" ? "user" : agentMeta(rt.sender).cls;
      const selTag = rt.is_selection
        ? `<span class="msg-quote-tag">${rt.from_thinking ? "思考选段" : "选段"}</span>`
        : "";
      quoteChipHtml = `
        <button class="msg-quote-chip quote-sender-${qcls}" type="button" data-jump-msg="${escapeHtml(rt.msg_id || "")}" title="${rt.msg_id ? "点击定位到原消息" : ""}">
          <span class="msg-quote-head">${SVG.reply}<span class="msg-quote-who">${escapeHtml(rt.sender_name || "历史消息")}</span>${selTag}${rt.include_thinking ? `<span class="msg-quote-tag">含思考</span>` : ""}</span>
          <span class="msg-quote-excerpt">${escapeHtml(rt.excerpt || rt.selected_text || "")}</span>
        </button>`;
    }
    row.innerHTML = `
      <div class="msg-col">
        <div class="msg-bubble">${targetRowHtml}${quoteChipHtml}<div class="msg-content">${liveTag}${contentHtml}</div>${attHtml}</div>
        <div class="msg-actions">
          <button class="msg-act-btn" data-copy-msg>${SVG.copy}<span>复制</span></button>
          <button class="msg-act-btn" data-reply-msg>${SVG.reply}<span>引用</span></button>
        </div>
      </div>`;
  } else {
    const am = agentMeta(m.sender);
    const actionsHtml = m.status !== "streaming"
      ? `<div class="msg-actions">
           <button class="msg-act-btn" data-copy-msg>${SVG.copy}<span>复制</span></button>
           <button class="msg-act-btn" data-reply-msg>${SVG.reply}<span>引用</span></button>
         </div>`
      : "";
    row.innerHTML = `
      <div class="msg-avatar avatar-${am.cls}">${am.icon}</div>
      <div class="msg-col">
        <div class="msg-meta">
          <span class="msg-sender-name">${escapeHtml(am.name)}</span>
          ${m.model_badge ? `<span class="msg-badge">${escapeHtml(m.model_badge)}</span>` : ""}
          ${isStreaming && m.content ? `<span class="streaming-meta-pill"><span class="pulse-dot"></span><span>输出中</span></span>` : ""}
          <span>${timeStr}</span>
        </div>
        <div class="msg-bubble">${focusHtml}${stepsHtml}${thinkingHtml}${toolsHtml}${stageHtml}${contentHtml ? `<div class="msg-content">${contentHtml}</div>` : ""}${attHtml}</div>
        ${actionsHtml}
      </div>`;
  }

  row.querySelectorAll("[data-reveal]").forEach((b) => b.addEventListener("click", () => api("/api/fs/reveal", { method: "POST", body: JSON.stringify({ path: b.dataset.reveal }) })));
  row.querySelectorAll("[data-open]").forEach((b) => b.addEventListener("click", () => api("/api/fs/open", { method: "POST", body: JSON.stringify({ path: b.dataset.open }) })));
  row.querySelectorAll("[data-preview-file]").forEach((b) => b.addEventListener("click", () => openFilePreviewModal(b.dataset.previewFile)));
  row.querySelectorAll("[data-browse-dir]").forEach((b) => b.addEventListener("click", () => openFileExplorerAt(b.dataset.browseDir)));
  row.querySelectorAll("[data-dl-url]").forEach((b) => b.addEventListener("click", () => triggerFileDownload(b.dataset.dlUrl, b.dataset.dlName)));
  row.querySelectorAll(".path-chip").forEach((chip) => {
    if (isRemoteWebClient()) {
      chip.title = `${chip.dataset.path}（点击在线预览 / 下载到本地）`;
      chip.addEventListener("click", () => openFilePreviewModal(chip.dataset.path));
    } else {
      chip.addEventListener("click", () => api("/api/fs/reveal", { method: "POST", body: JSON.stringify({ path: chip.dataset.path }) }));
      chip.addEventListener("contextmenu", (e) => { e.preventDefault(); openFilePreviewModal(chip.dataset.path); });
    }
  });
  row.querySelectorAll("[data-copy-code]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const codeEl = row.querySelector(`[data-code-slot="${btn.dataset.copyCode}"]`);
      if (codeEl) {
        navigator.clipboard?.writeText(codeEl.textContent || "");
        btn.textContent = "已复制";
        setTimeout(() => (btn.textContent = "复制"), 1200);
      }
    });
  });
  row.querySelectorAll("[data-preview-src]").forEach((img) => {
    img.addEventListener("click", () => { $("lightbox-img").src = img.dataset.previewSrc; $("lightbox").classList.remove("hidden"); });
    img.addEventListener("load", () => { if (state.stickToBottom) scrollToBottom(); });
  });
  const copyBtn = row.querySelector("[data-copy-msg]");
  if (copyBtn) {
    copyBtn.addEventListener("click", () => {
      navigator.clipboard?.writeText(m.content || "");
      const sp = copyBtn.querySelector("span");
      if (sp) sp.textContent = "已复制";
      setTimeout(() => { if (sp) sp.textContent = "复制"; }, 1200);
    });
  }
  const replyBtn = row.querySelector("[data-reply-msg]");
  if (replyBtn) {
    replyBtn.addEventListener("click", () => setPendingReply(m));
  }
  const jumpBtn = row.querySelector("[data-jump-msg]");
  if (jumpBtn) {
    jumpBtn.addEventListener("click", () => jumpToMessage(jumpBtn.dataset.jumpMsg));
  }
  return row;
}

function setPendingReply(m, opts = {}) {
  const selectedText = String(opts.selectedText || "").trim();
  const fromThinking = Boolean(opts.fromThinking);
  if ((!m || !m.id) && !selectedText) return;
  const sender = m?.sender || "system";
  const senderName = sender === "user" ? "我" : agentMeta(sender).name;
  const raw = selectedText
    ? selectedText.replace(/\s+/g, " ").trim()
    : String(m?.content || m?.thinking || "").replace(/\s+/g, " ").trim();
  const excerpt = raw.length > 130 ? raw.slice(0, 130) + "…" : raw || "（无文本内容）";
  state.pendingReply = {
    msg_id: m?.id || "",
    sender,
    sender_name: senderName,
    excerpt,
    selected_text: selectedText,
    is_selection: Boolean(selectedText),
    from_thinking: fromThinking,
    has_thinking: Boolean((m?.thinking || "").trim()) && !fromThinking,
    include_thinking: false,
  };
  renderPendingReply();
  $("composer-input")?.focus();
}

function clearPendingReply() {
  if (!state.pendingReply) return;
  state.pendingReply = null;
  setCrossReviewMode(false, { focus: false });
  renderPendingReply();
}

function renderPendingReply() {
  const bar = $("quote-reply-bar");
  if (!bar) return;
  const r = state.pendingReply;
  if (!r) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  const cls = r.sender === "user" ? "user" : agentMeta(r.sender).cls;
  const whoLabel = r.is_selection
    ? `引用 ${r.sender_name} ${r.from_thinking ? "思考选段" : "选段"}：`
    : `引用 ${r.sender_name}：`;
  bar.classList.remove("hidden");
  bar.innerHTML = `
    <div class="quote-bar-inner quote-sender-${cls}">
      <span class="quote-bar-icon">${SVG.reply}</span>
      <span class="quote-bar-body" title="${escapeHtml(r.selected_text || r.excerpt)}">
        <span class="quote-bar-who">${escapeHtml(whoLabel)}</span>
        <span class="quote-bar-excerpt">${escapeHtml(r.excerpt)}</span>
      </span>
      ${r.has_thinking ? `
        <label class="quote-think-toggle" title="发送时一并附上该消息的思考过程">
          <input type="checkbox" id="chk-quote-think" ${r.include_thinking ? "checked" : ""} />
          <span>附带思考</span>
        </label>` : ""}
      <button id="btn-clear-quote" class="quote-bar-close" type="button" title="取消引用 (Esc)">${SVG.close}</button>
    </div>
  `;
  const chk = $("chk-quote-think");
  if (chk) {
    chk.onchange = () => {
      if (state.pendingReply) state.pendingReply.include_thinking = chk.checked;
    };
  }
  const clr = $("btn-clear-quote");
  if (clr) clr.onclick = clearPendingReply;
}

// ---------- Unlock Native Text Selection + Floating Selection Action Toolbar ----------

function unlockPywebviewTextSelect() {
  // PyWebView injects `<style>body { ... user-select: none; cursor: default; }</style>` when text_select=False.
  // Remove that injected rule immediately so native drag-select, Ctrl+C, and right-click copy work everywhere!
  try {
    document.head.querySelectorAll("style").forEach((st) => {
      const txt = st.textContent || "";
      if (txt.includes("user-select: none") && txt.includes("body") && !st.dataset.aetherKeep) {
        st.remove();
      }
    });
  } catch {}
}

async function copyTextToClipboard(text) {
  const s = String(text || "");
  if (!s) return false;
  try {
    if (window.pywebview?.api?.clipboard_write) {
      const ok = await window.pywebview.api.clipboard_write(s);
      if (ok) return true;
    }
  } catch {}
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(s);
      return true;
    }
  } catch {}
  try {
    const ta = document.createElement("textarea");
    ta.value = s;
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    return ok;
  } catch {
    return false;
  }
}

async function readTextFromClipboard() {
  try {
    if (window.pywebview?.api?.clipboard_read) {
      const txt = await window.pywebview.api.clipboard_read();
      return String(txt || "");
    }
  } catch {}
  try {
    if (navigator.clipboard?.readText) {
      return String((await navigator.clipboard.readText()) || "");
    }
  } catch {}
  return null;
}

// ---------- Antigravity-Style Input Right-Click Context Menu (Cut / Copy / Paste / Select All) ----------

let _activeCtxMenu = null;

function closeInputContextMenu() {
  if (_activeCtxMenu) {
    _activeCtxMenu.remove();
    _activeCtxMenu = null;
  }
}

function _isEditableTextControl(el) {
  if (!el || el.nodeType !== 1) return false;
  const tag = el.tagName;
  if (tag === "TEXTAREA") return true;
  if (tag === "INPUT") {
    const t = (el.type || "text").toLowerCase();
    return ["text", "search", "url", "email", "password", "tel", "number"].includes(t);
  }
  return Boolean(el.isContentEditable);
}

function _insertTextIntoEditable(el, text) {
  if (!el || text == null) return;
  el.focus();
  if (el.isContentEditable) {
    document.execCommand("insertText", false, text);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    return;
  }
  const start = typeof el.selectionStart === "number" ? el.selectionStart : el.value.length;
  const end = typeof el.selectionEnd === "number" ? el.selectionEnd : el.value.length;
  try {
    el.setRangeText(text, start, end, "end");
  } catch {
    el.value = el.value.slice(0, start) + text + el.value.slice(end);
    const pos = start + text.length;
    el.setSelectionRange?.(pos, pos);
  }
  el.dispatchEvent(new Event("input", { bubbles: true }));
  el.dispatchEvent(new Event("change", { bubbles: true }));
}

function installInputContextMenu() {
  if (window.__aetherCtxMenuInstalled) return;
  window.__aetherCtxMenuInstalled = true;
  const isMac = /mac/i.test(navigator.platform || navigator.userAgent || "");
  const mod = isMac ? "⌘" : "Ctrl+";

  const showMenuAt = (x, y, items) => {
    closeInputContextMenu();
    const menu = document.createElement("div");
    menu.className = "aether-ctx-menu";
    menu.setAttribute("role", "menu");
    for (const it of items) {
      if (it.sep) {
        const sep = document.createElement("div");
        sep.className = "aether-ctx-sep";
        menu.appendChild(sep);
        continue;
      }
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "aether-ctx-item";
      btn.disabled = Boolean(it.disabled);
      btn.innerHTML = `<span>${escapeHtml(it.label)}</span>${it.kbd ? `<span class="aether-ctx-kbd">${escapeHtml(it.kbd)}</span>` : ""}`;
      btn.addEventListener("mousedown", (ev) => ev.preventDefault());
      btn.addEventListener("click", async () => {
        closeInputContextMenu();
        await it.action?.();
      });
      menu.appendChild(btn);
    }
    document.body.appendChild(menu);
    const rect = menu.getBoundingClientRect();
    const left = Math.max(8, Math.min(x, window.innerWidth - rect.width - 8));
    const top = Math.max(8, Math.min(y, window.innerHeight - rect.height - 8));
    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
    _activeCtxMenu = menu;
  };

  document.addEventListener("contextmenu", (e) => {
    const rawTarget = e.target;
    const editable = rawTarget?.closest?.('input, textarea, [contenteditable="true"]');
    if (editable && _isEditableTextControl(editable)) {
      e.preventDefault();
      editable.focus();
      const readOnly = Boolean(editable.readOnly || editable.disabled);
      let selText = "";
      let selStart = 0;
      let selEnd = 0;
      if (editable.isContentEditable) {
        selText = String(window.getSelection()?.toString() || "");
      } else {
        selStart = typeof editable.selectionStart === "number" ? editable.selectionStart : 0;
        selEnd = typeof editable.selectionEnd === "number" ? editable.selectionEnd : 0;
        selText = (editable.value || "").slice(selStart, selEnd);
      }
      const hasSel = selText.length > 0;
      const hasVal = editable.isContentEditable ? Boolean((editable.textContent || "").length) : Boolean((editable.value || "").length);

      showMenuAt(e.clientX, e.clientY, [
        {
          label: "剪切",
          kbd: `${mod}X`,
          disabled: !hasSel || readOnly,
          action: async () => {
            await copyTextToClipboard(selText);
            if (!editable.isContentEditable) {
              editable.setSelectionRange?.(selStart, selEnd);
            }
            _insertTextIntoEditable(editable, "");
          },
        },
        {
          label: "复制",
          kbd: `${mod}C`,
          disabled: !hasSel,
          action: async () => {
            await copyTextToClipboard(selText);
          },
        },
        {
          label: "粘贴",
          kbd: `${mod}V`,
          disabled: readOnly,
          action: async () => {
            const clip = await readTextFromClipboard();
            if (clip === null) {
              showToast(`浏览器安全限制无法直接读取剪贴板，请按 ${mod}V 粘贴`);
              return;
            }
            if (!editable.isContentEditable) {
              editable.setSelectionRange?.(selStart, selEnd);
            }
            _insertTextIntoEditable(editable, clip);
          },
        },
        { sep: true },
        {
          label: "全选",
          kbd: `${mod}A`,
          disabled: !hasVal,
          action: () => {
            editable.focus();
            if (editable.isContentEditable) {
              const range = document.createRange();
              range.selectNodeContents(editable);
              const sel = window.getSelection();
              sel?.removeAllRanges();
              sel?.addRange(range);
            } else {
              editable.select?.();
            }
          },
        },
      ]);
      return;
    }

    // Outside inputs: if user right-clicked selected text (and not a path-chip which has its own menu), offer Copy
    if (rawTarget?.closest?.(".path-chip")) return;
    const pageSel = String(window.getSelection()?.toString() || "");
    if (pageSel.trim()) {
      e.preventDefault();
      showMenuAt(e.clientX, e.clientY, [
        {
          label: "复制选中内容",
          kbd: `${mod}C`,
          action: async () => {
            await copyTextToClipboard(pageSel);
            showToast("已复制到剪贴板");
          },
        },
      ]);
    }
  });

  document.addEventListener("mousedown", (e) => {
    if (_activeCtxMenu && !_activeCtxMenu.contains(e.target)) closeInputContextMenu();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeInputContextMenu();
  });
  window.addEventListener("scroll", closeInputContextMenu, true);
  window.addEventListener("blur", closeInputContextMenu);
}

function hideSelectionToolbar() {
  const tb = $("selection-toolbar");
  state.selectionCtx = null;
  if (!tb) return;
  tb.classList.add("hidden");
  tb.classList.remove("ask-mode");
  tb.innerHTML = "";
}

function positionSelectionToolbar(rect, tb) {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const bw = tb.offsetWidth || 210;
  const bh = tb.offsetHeight || 38;
  let left = rect.left + rect.width / 2 - bw / 2;
  left = Math.max(12, Math.min(vw - bw - 12, left));
  let top = rect.top - bh - 10;
  if (top < 52) {
    top = Math.min(vh - bh - 12, rect.bottom + 10);
  }
  tb.style.left = `${Math.round(left)}px`;
  tb.style.top = `${Math.round(top)}px`;
}

function showSelectionToolbarForRange(selText, msg, fromThinking, rect) {
  const tb = $("selection-toolbar");
  if (!tb) return;
  state.selectionCtx = {
    text: selText,
    msg,
    fromThinking,
    rect: { left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height },
    askMode: false,
    askTarget: "auto",
  };
  tb.classList.remove("hidden", "ask-mode");
  tb.innerHTML = `
    <button type="button" class="sel-act-btn" data-sel-act="copy" title="复制选中文字 (Ctrl+C)">${SVG.copy}<span>复制</span></button>
    <span class="sel-act-sep"></span>
    <button type="button" class="sel-act-btn" data-sel-act="quote" title="将选中片段引用到下方输入框">${SVG.reply}<span>引用</span></button>
    <span class="sel-act-sep"></span>
    <button type="button" class="sel-act-btn ask" data-sel-act="ask" title="就地针对选中片段快速提问或请求解释">${SVG.ask}<span>询问</span></button>
  `;
  positionSelectionToolbar(rect, tb);

  tb.querySelectorAll(".sel-act-btn").forEach((btn) => {
    btn.addEventListener("mousedown", (e) => e.preventDefault());
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const ctx = state.selectionCtx;
      if (!ctx) return;
      const act = btn.dataset.selAct;
      if (act === "copy") {
        await copyTextToClipboard(ctx.text);
        showToast("已复制选中内容", 1800);
        window.getSelection()?.removeAllRanges();
        hideSelectionToolbar();
      } else if (act === "quote") {
        setPendingReply(ctx.msg, { selectedText: ctx.text, fromThinking: ctx.fromThinking });
        window.getSelection()?.removeAllRanges();
        hideSelectionToolbar();
      } else if (act === "ask") {
        openSelectionAskMode();
      }
    });
  });
}

function openSelectionAskMode() {
  const tb = $("selection-toolbar");
  const ctx = state.selectionCtx;
  if (!tb || !ctx) return;
  ctx.askMode = true;
  const compact = ctx.text.replace(/\s+/g, " ").trim();
  const excerpt = compact.length > 72 ? compact.slice(0, 72) + "…" : compact;
  const roomMems = state.activeRoom?.members || [];
  const targetChipsHtml = roomMems.length > 1
    ? `
      <div class="sel-ask-targets">
        <button type="button" class="sel-ask-tchip active" data-ask-target="auto" title="按当前房间路由自动发送（有成员忙碌时自动避让）">默认路由</button>
        ${roomMems.map((id) => `<button type="button" class="sel-ask-tchip" data-ask-target="${escapeHtml(id)}">@${escapeHtml(agentMeta(id).name)}</button>`).join("")}
        <button type="button" class="sel-ask-tchip" data-ask-target="all">@全体</button>
      </div>`
    : "";

  tb.classList.remove("hidden");
  tb.classList.add("ask-mode");
  tb.innerHTML = `
    <div class="sel-ask-head">
      <span>${ctx.fromThinking ? "思考选段" : "已选中"}：</span>
      <span class="sel-ask-excerpt" title="${escapeHtml(ctx.text)}">「${escapeHtml(excerpt)}」</span>
      <button type="button" class="sel-ask-close" id="btn-sel-ask-close" title="关闭 (Esc)">${SVG.close}</button>
    </div>
    ${targetChipsHtml}
    <div class="sel-ask-row">
      <input type="text" id="sel-ask-input" class="sel-ask-input" placeholder="输入问题回车发送（留空回车将自动请伙伴解释）" />
      <button type="button" class="queue-btn primary" id="btn-sel-ask-send" style="height:30px;padding:0 11px">发送</button>
    </div>
    <div class="sel-ask-foot">
      <span class="sel-ask-hint">发送后自动附带该选段，伙伴精准针对此处作答</span>
      <button type="button" class="queue-btn" id="btn-sel-ask-explain" title="一键让伙伴详细解释这段内容">直接解释</button>
    </div>
  `;
  positionSelectionToolbar(ctx.rect, tb);

  const inp = $("sel-ask-input");
  const submitAsk = async (forcedQuestion = null) => {
    if (!state.activeRoomId || !state.selectionCtx) return;
    const c = state.selectionCtx;
    const rawQ = forcedQuestion !== null ? forcedQuestion : (inp?.value || "").trim();
    const question = rawQ || "请结合上下文详细解释并分析上面选中的这段内容。";
    let targets = null;
    if (c.askTarget === "all") {
      targets = [...(state.activeRoom?.members || [])];
    } else if (c.askTarget && c.askTarget !== "auto") {
      targets = [c.askTarget];
    }
    const replyPayload = {
      msg_id: c.msg?.id || "",
      sender: c.msg?.sender || "",
      sender_name: c.msg ? (c.msg.sender === "user" ? "我" : agentMeta(c.msg.sender).name) : "",
      selected_text: c.text,
      from_thinking: Boolean(c.fromThinking),
      include_thinking: false,
    };
    window.getSelection()?.removeAllRanges();
    hideSelectionToolbar();
    scrollToBottom(true);
    await api(`/api/rooms/${state.activeRoomId}/messages`, {
      method: "POST",
      body: JSON.stringify({
        content: question,
        attachments: [],
        targets,
        live_mode: state.live.active,
        reply_to: replyPayload,
      }),
    });
    scrollToBottom(true);
  };

  tb.querySelectorAll("[data-ask-target]").forEach((chip) => {
    chip.addEventListener("click", (e) => {
      e.stopPropagation();
      ctx.askTarget = chip.dataset.askTarget;
      tb.querySelectorAll("[data-ask-target]").forEach((x) => x.classList.toggle("active", x === chip));
      inp?.focus();
    });
  });
  $("btn-sel-ask-close")?.addEventListener("click", (e) => { e.stopPropagation(); hideSelectionToolbar(); });
  $("btn-sel-ask-send")?.addEventListener("click", (e) => { e.stopPropagation(); submitAsk(null); });
  $("btn-sel-ask-explain")?.addEventListener("click", (e) => { e.stopPropagation(); submitAsk("请结合上下文详细解释并分析上面选中的这段内容。"); });
  inp?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submitAsk(null); }
    else if (e.key === "Escape") { e.stopPropagation(); hideSelectionToolbar(); }
  });
  inp?.focus();
}

function setupSelectionToolbar() {
  const msgList = $("message-list");
  const tb = $("selection-toolbar");
  if (!msgList || !tb) return;

  let selTimer = null;
  const evaluateSelection = () => {
    if (state.selectionCtx?.askMode) return;
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed || sel.rangeCount === 0) {
      hideSelectionToolbar();
      return;
    }
    const text = sel.toString().trim();
    if (!text) {
      hideSelectionToolbar();
      return;
    }
    const range = sel.getRangeAt(0);
    const anc = range.commonAncestorContainer;
    const ancEl = anc?.nodeType === 1 ? anc : anc?.parentElement;
    if (!ancEl || !msgList.contains(ancEl)) {
      hideSelectionToolbar();
      return;
    }
    if (ancEl.closest("input, textarea, #selection-toolbar")) {
      hideSelectionToolbar();
      return;
    }
    const anchorEl = sel.anchorNode?.nodeType === 1 ? sel.anchorNode : sel.anchorNode?.parentElement;
    const focusEl = sel.focusNode?.nodeType === 1 ? sel.focusNode : sel.focusNode?.parentElement;
    const row = ancEl.closest(".msg-row[data-msg-id]") || anchorEl?.closest(".msg-row[data-msg-id]") || focusEl?.closest(".msg-row[data-msg-id]");
    const msgId = row?.dataset?.msgId || "";
    const msg = msgId ? state.messages.find((x) => x.id === msgId) || null : null;
    const fromThinking = Boolean(anchorEl?.closest(".thinking-body") || focusEl?.closest(".thinking-body"));
    const rect = range.getBoundingClientRect();
    if (!rect || (rect.width === 0 && rect.height === 0)) {
      hideSelectionToolbar();
      return;
    }
    showSelectionToolbarForRange(text, msg, fromThinking, rect);
  };

  const scheduleEval = () => {
    clearTimeout(selTimer);
    selTimer = setTimeout(evaluateSelection, 24);
  };

  msgList.addEventListener("mouseup", scheduleEval);
  msgList.addEventListener("keyup", (e) => {
    if (e.shiftKey || e.key === "a" || e.key === "A") scheduleEval();
  });
  msgList.addEventListener("scroll", () => {
    if (state.selectionCtx && !state.selectionCtx.askMode) hideSelectionToolbar();
  }, { passive: true });

  tb.addEventListener("mousedown", (e) => e.stopPropagation());
  tb.addEventListener("click", (e) => e.stopPropagation());

  document.addEventListener("mousedown", (e) => {
    if (tb.classList.contains("hidden")) return;
    if (!tb.contains(e.target)) {
      hideSelectionToolbar();
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && state.selectionCtx) {
      hideSelectionToolbar();
    }
  });
}

function jumpToMessage(msgId) {
  if (!msgId) return;
  const target = document.querySelector(`[data-msg-id="${CSS.escape(msgId)}"]`);
  if (!target) {
    showToast("原消息不在当前列表中");
    return;
  }
  target.scrollIntoView({ behavior: "smooth", block: "center" });
  target.classList.remove("msg-flash-highlight");
  void target.offsetWidth;
  target.classList.add("msg-flash-highlight");
  setTimeout(() => target.classList.remove("msg-flash-highlight"), 1700);
}

let _scrollPinRaf = 0;

function updateScrollBottomBtn() {
  const list = $("message-list");
  const btn = $("btn-scroll-bottom");
  if (!list || !btn) return;
  const distFromBottom = list.scrollHeight - list.scrollTop - list.clientHeight;
  state.stickToBottom = distFromBottom < 90;
  const show = distFromBottom > 120;
  btn.classList.toggle("hidden", !show);
  if (!show) btn.classList.remove("has-new");
}

function scrollToBottom(force = false, smooth = false) {
  const list = $("message-list");
  const btn = $("btn-scroll-bottom");
  if (!list) return;
  if (!force && !state.stickToBottom) {
    if (btn && !btn.classList.contains("hidden")) btn.classList.add("has-new");
    return;
  }
  state.stickToBottom = true;
  const pinNow = () => {
    if (!state.stickToBottom) return;
    list.scrollTop = list.scrollHeight;
  };
  if (smooth) {
    list.scrollTo({ top: list.scrollHeight, behavior: "smooth" });
  } else {
    pinNow();
    if (_scrollPinRaf) cancelAnimationFrame(_scrollPinRaf);
    _scrollPinRaf = requestAnimationFrame(() => {
      _scrollPinRaf = 0;
      pinNow();
      if (force) {
        requestAnimationFrame(pinNow);
      }
    });
  }
  if (btn) {
    btn.classList.add("hidden");
    btn.classList.remove("has-new");
  }
}

function setupMessageListAutoPin() {
  const list = $("message-list");
  if (!list || typeof ResizeObserver === "undefined") return;
  // When composer / busy-bar / routing-preview / queue-strip expands, message-list shrinks in height.
  // Keep scroll pinned to the exact bottom pixel whenever stickToBottom is active!
  const ro = new ResizeObserver(() => {
    if (state.stickToBottom) {
      list.scrollTop = list.scrollHeight;
    }
  });
  ro.observe(list);
}

// ---------- Approvals & Attachments ----------

function renderApprovals() {
  const dock = $("approval-dock");
  if (!state.pendingApprovals.length) {
    dock.classList.add("hidden");
    dock.innerHTML = "";
    return;
  }
  dock.classList.remove("hidden");
  dock.innerHTML = state.pendingApprovals.map((a) => `
    <div class="approval-item">
      <div><div><strong>${escapeHtml(a.title)}</strong></div><div class="approval-detail">${escapeHtml(a.detail)}</div></div>
      <div class="approval-btns">
        ${(a.options || []).map((o) => `<button class="mini-btn ${o.id.includes("decline") || o.id.includes("cancel") ? "ghost" : ""}" data-aid="${a.id}" data-dec="${escapeHtml(o.id)}">${escapeHtml(o.label)}</button>`).join("")}
      </div>
    </div>`).join("");
  dock.querySelectorAll("[data-aid]").forEach((btn) => btn.addEventListener("click", async () => {
    const aid = btn.dataset.aid;
    const siblings = [...dock.querySelectorAll(`[data-aid="${CSS.escape(aid)}"]`)];
    siblings.forEach((b) => { if (b !== btn) b.disabled = true; });
    const restore = setBtnLoading(btn, "处理中…");
    try {
      await api(`/api/approvals/${aid}`, { method: "POST", body: JSON.stringify({ decision: btn.dataset.dec }) });
    } catch (err) {
      showToast("审批提交失败：" + (err.message || err));
      siblings.forEach((b) => { if (b !== btn) b.disabled = false; });
    } finally {
      restore();
    }
  }));
}

function renderPendingAttachments() {
  const box = $("pending-attachments");
  if (!state.pendingAttachments.length) {
    box.classList.add("hidden");
    box.innerHTML = "";
    updateComposerActionBtn();
    return;
  }
  box.classList.remove("hidden");
  box.innerHTML = state.pendingAttachments.map((a, idx) => `
    <span class="pending-att-pill" title="${escapeHtml(a.path)}">
      ${a.is_dir ? SVG.folder : SVG.file}
      <span>${escapeHtml(a.name)} · ${escapeHtml(a.size_label)}</span>
      <button data-rm-att="${idx}">×</button>
    </span>`).join("");
  box.querySelectorAll("[data-rm-att]").forEach((b) => b.addEventListener("click", () => {
    state.pendingAttachments.splice(Number(b.dataset.rmAtt), 1);
    renderPendingAttachments();
  }));
  updateComposerActionBtn();
}

async function attachLocalPath(path) {
  if (!path) return;
  const res = await api("/api/attachments/local-path", { method: "POST", body: JSON.stringify({ path }) });
  state.pendingAttachments.push(res.attachment);
  renderPendingAttachments();
}

async function uploadFileObj(file) {
  const fd = new FormData();
  fd.append("file", file, file.name || "paste.png");
  const res = await api("/api/attachments/upload", { method: "POST", body: fd });
  state.pendingAttachments.push(res.attachment);
  renderPendingAttachments();
}

// ---------- In-App Custom Modals (ZERO 127.0.0.1 browser popups!) ----------

function openModal(title, html, opts = {}) {
  const bd = $("modal-backdrop");
  const card = bd?.querySelector(".modal-card");
  const wasHidden = bd.classList.contains("hidden");
  $("modal-title").textContent = title;
  $("modal-body").innerHTML = html;
  if (card) {
    card.style.transition = "";
    card.style.transform = "";
    card.classList.toggle("engine-sheet", Boolean(opts.engineSheet));
  }
  bd.style.opacity = "";
  bd.style.transition = "";
  // Globally suppress browser/WebView2 '保存的信息' autofill popups on all modal inputs!
  $("modal-body").querySelectorAll("input").forEach((inp) => {
    const t = (inp.type || "text").toLowerCase();
    if (["text", "url", "search", "email", "tel", "password"].includes(t)) {
      inp.setAttribute("autocomplete", "new-password");
      inp.setAttribute("autocorrect", "off");
      inp.setAttribute("autocapitalize", "off");
      inp.setAttribute("spellcheck", "false");
      inp.setAttribute("data-lpignore", "true");
      inp.setAttribute("data-form-type", "other");
    }
  });
  bd.classList.remove("hidden");
  if (wasHidden) {
    // Only animate card slide-in on fresh open (NEVER re-flash when refreshing an already-open modal!)
    bd.classList.add("modal-entering");
    setTimeout(() => bd.classList.remove("modal-entering"), 240);
  }
}

function closeModal() {
  state.updateModalOpen = false;
  state.engineModalOpen = null;
  state.remoteModalOpen = false;
  const bd = $("modal-backdrop");
  const card = bd?.querySelector(".modal-card");
  if (card) {
    card.style.transition = "";
    card.style.transform = "";
    card.classList.remove("engine-sheet");
  }
  bd.style.opacity = "";
  bd.style.transition = "";
  bd.classList.remove("modal-entering");
  bd.classList.add("hidden");
}

function setupMobileModalSwipeDown() {
  const bd = $("modal-backdrop");
  const card = bd?.querySelector(".modal-card");
  const body = $("modal-body");
  if (!bd || !card) return;
  let dragging = false;
  let locked = false;
  let startX = 0;
  let startY = 0;
  let curDy = 0;
  let startT = 0;
  let rafId = 0;

  card.addEventListener("touchstart", (e) => {
    if (!isMobileViewport() || e.touches.length !== 1) return;
    if (bd.classList.contains("hidden")) return;
    const onHead = Boolean(e.target.closest(".modal-head")) || e.target === card;
    const atTop = !body || body.scrollTop <= 1;
    if (!onHead && !atTop) return;
    const t = e.touches[0];
    startX = t.clientX;
    startY = t.clientY;
    curDy = 0;
    startT = performance.now();
    dragging = true;
    locked = false;
  }, { passive: true });

  card.addEventListener("touchmove", (e) => {
    if (!dragging || e.touches.length !== 1) return;
    const t = e.touches[0];
    const dx = t.clientX - startX;
    const dy = t.clientY - startY;
    if (!locked) {
      if (Math.abs(dy) < 8 && Math.abs(dx) < 8) return;
      if (dy > 0 && dy > Math.abs(dx) * 1.15) {
        locked = true;
        card.style.transition = "none";
        bd.style.transition = "none";
      } else {
        dragging = false;
        return;
      }
    }
    if (e.cancelable) e.preventDefault();
    curDy = Math.max(0, dy);
    if (!rafId) {
      rafId = requestAnimationFrame(() => {
        rafId = 0;
        card.style.transform = `translate3d(0,${curDy}px,0)`;
        const ratio = Math.max(0.15, 1 - curDy / 360);
        bd.style.opacity = String(ratio);
      });
    }
  }, { passive: false });

  const finishModalDrag = () => {
    if (!dragging) return;
    dragging = false;
    if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
    if (!locked) return;
    const dt = Math.max(1, performance.now() - startT);
    const vy = curDy / dt;
    if (curDy > 72 || (curDy > 28 && vy > 0.42)) {
      card.style.transition = "transform 0.18s cubic-bezier(0.22, 1, 0.36, 1)";
      bd.style.transition = "opacity 0.18s ease";
      card.style.transform = "translate3d(0,100%,0)";
      bd.style.opacity = "0";
      setTimeout(() => closeModal(), 185);
    } else {
      card.style.transition = "transform 0.2s cubic-bezier(0.22, 1, 0.36, 1)";
      bd.style.transition = "opacity 0.2s ease";
      card.style.transform = "translate3d(0,0,0)";
      bd.style.opacity = "1";
      setTimeout(() => {
        card.style.transition = "";
        card.style.transform = "";
        bd.style.transition = "";
        bd.style.opacity = "";
      }, 210);
    }
  };

  card.addEventListener("touchend", finishModalDrag, { passive: true });
  card.addEventListener("touchcancel", finishModalDrag, { passive: true });
}

// ---------- In-App Online Updater (Antigravity / Codex Style) ----------

function formatBytes(b) {
  const n = Number(b || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function applyUpdateState(u) {
  if (
    u &&
    typeof u.seq === "number" &&
    typeof state.updateState?.seq === "number" &&
    u.seq < state.updateState.seq
  ) {
    return;
  }
  state.updateState = u;
  renderUpdateButton();
  if (u.status === "ready" && u.latest_version && state.updateNotifiedVersion !== `ready:${u.latest_version}`) {
    state.updateNotifiedVersion = `ready:${u.latest_version}`;
    showToast(`新版本 v${u.latest_version} 已在后台下载就绪，随时点击右上角「重启更新」即可升级`, 4800);
  } else if (
    u.status === "available" &&
    u.latest_version &&
    u.config?.auto_download === false &&
    state.updateNotifiedVersion !== u.latest_version
  ) {
    state.updateNotifiedVersion = u.latest_version;
    showToast(`发现新版本 v${u.latest_version}，点击右上角按钮即可下载更新`, 4800);
  }
  if (state.updateModalOpen) {
    renderUpdateDynamicSlot();
  }
}

async function loadUpdateState() {
  try {
    const u = await api("/api/update/state");
    applyUpdateState(u);
  } catch {}
}

function renderUpdateButton() {
  const btn = $("btn-update");
  const lbl = $("btn-update-label");
  if (!btn || !lbl) return;
  const u = state.updateState;
  btn.classList.remove("has-update", "downloading", "ready");
  if (!u) {
    lbl.classList.add("hidden");
    return;
  }
  const ver = u.current_version || "";
  if (u.status === "available") {
    btn.classList.add("has-update");
    lbl.textContent = `更新 v${u.latest_version}`;
    lbl.classList.remove("hidden");
    btn.title = `发现新版本 v${u.latest_version}（当前 v${ver}），点击下载更新`;
  } else if (u.status === "downloading") {
    btn.classList.add("downloading");
    lbl.textContent = `下载 ${Math.round(u.percent || 0)}%`;
    lbl.classList.remove("hidden");
    btn.title = `正在下载 v${u.latest_version} (${Math.round(u.percent || 0)}%)`;
  } else if (u.status === "verifying") {
    btn.classList.add("downloading");
    lbl.textContent = "校验中…";
    lbl.classList.remove("hidden");
    btn.title = "正在校验安装包 SHA-256 完整性";
  } else if (u.status === "ready") {
    btn.classList.add("ready");
    lbl.textContent = "重启更新";
    lbl.classList.remove("hidden");
    btn.title = `v${u.latest_version} 已下载就绪，点击立即重启并完成更新`;
  } else if (u.status === "installing") {
    btn.classList.add("ready");
    lbl.textContent = "正在更新…";
    lbl.classList.remove("hidden");
    btn.title = "正在静默安装更新并自动重启";
  } else {
    lbl.classList.add("hidden");
    btn.title = `版本与在线更新（当前 v${ver}）`;
  }
}

function renderUpdateDynamicSlot() {
  const slot = $("upd-dynamic-slot");
  if (!slot) return;
  const u = state.updateState || { status: "idle", current_version: "1.0.10" };

  // Fast flicker-free in-place DOM update while downloading / verifying (never rebuild innerHTML!)
  if (
    (u.status === "downloading" || u.status === "verifying") &&
    slot.dataset.renderedStatus === "downloading_progress" &&
    $("upd-prog-fill")
  ) {
    const pct = Math.min(100, Math.max(0, Number(u.percent || 0)));
    const isVerify = u.status === "verifying";
    const fill = $("upd-prog-fill");
    const indet = !isVerify && pct < 0.5 && !u.downloaded_bytes;
    fill.classList.toggle("indeterminate", indet);
    fill.style.width = `${isVerify ? 100 : pct}%`;
    const badge = $("upd-prog-badge");
    if (badge) badge.textContent = isVerify ? "SHA-256 校验中" : `下载中 ${pct.toFixed(1)}%`;
    const desc = $("upd-prog-desc");
    if (desc) {
      desc.textContent = isVerify
        ? "下载完成，正在验证更新包完整性…"
        : `正在下载 v${u.latest_version}${u.route_label ? `（${u.route_label}）` : ""}…`;
    }
    const bytesEl = $("upd-prog-bytes");
    if (bytesEl) bytesEl.textContent = `${formatBytes(u.downloaded_bytes)} / ${u.total_bytes ? formatBytes(u.total_bytes) : "计算中"}`;
    const speedEl = $("upd-prog-speed");
    if (speedEl) speedEl.textContent = isVerify ? "100%" : (u.speed_bps ? `${formatBytes(u.speed_bps)}/s` : `${pct.toFixed(0)}%`);
    return;
  }

  let statusBadge = `<span class="update-ver-pill">v${escapeHtml(u.current_version)}</span>`;
  let statusDesc = "点击「检查更新」获取最新版本。";
  let extraHtml = "";
  let actionsHtml = `<button id="upd-btn-check" class="mini-btn ghost" type="button">检查更新</button>`;

  if (u.status === "checking") {
    statusDesc = "正在连接更新源检查最新版本…";
    actionsHtml = `<button class="mini-btn ghost" type="button" disabled><span class="btn-spinner"></span><span>检查中…</span></button>`;
  } else if (u.status === "up_to_date") {
    statusBadge += `<span class="update-ver-pill ok">已是最新</span>`;
    statusDesc = `当前已是最新版本（v${escapeHtml(u.latest_version || u.current_version)}）。`;
  } else if (u.status === "unconfigured") {
    statusBadge += `<span class="update-ver-pill">未配置更新源</span>`;
    statusDesc = u.error || "请稍后重试检查更新。";
  } else if (u.status === "available") {
    const kindTag = u.update_kind === "hotpatch"
      ? "极速微补丁 · 秒更"
      : u.update_kind === "patch"
      ? "增量补丁"
      : "完整升级包";
    statusBadge += `<span class="update-ver-pill new">新版本 v${escapeHtml(u.latest_version)} · ${kindTag}</span>`;
    statusDesc = `检测到新版本 v${escapeHtml(u.latest_version)}${u.total_bytes ? `（约 ${formatBytes(u.total_bytes)}）` : ""}，点击下方按钮不限速满载下载。`;
    if (u.release_notes) {
      extraHtml += `<div class="update-notes-box">${escapeHtml(u.release_notes)}</div>`;
    }
    actionsHtml = `
      <button id="upd-btn-check" class="mini-btn ghost" type="button">重新检查</button>
      <button id="upd-btn-download" class="mini-btn" type="button">立即下载更新</button>
    `;
  } else if (u.status === "downloading" || u.status === "verifying") {
    const pct = Math.min(100, Math.max(0, Number(u.percent || 0)));
    const isVerify = u.status === "verifying";
    const indet = !isVerify && pct < 0.5 && !u.downloaded_bytes;
    statusBadge += `<span id="upd-prog-badge" class="update-ver-pill new">${isVerify ? "SHA-256 校验中" : `下载中 ${pct.toFixed(1)}%`}</span>`;
    statusDesc = isVerify
      ? "下载完成，正在验证更新包完整性…"
      : `正在下载 v${escapeHtml(u.latest_version)}${u.route_label ? `（${u.route_label}）` : ""}…`;
    extraHtml += `
      <div class="update-progress-wrap">
        <div class="update-progress-track"><div id="upd-prog-fill" class="update-progress-fill ${indet ? "indeterminate" : ""}" style="width:${isVerify ? 100 : pct}%"></div></div>
        <div class="update-progress-meta">
          <span id="upd-prog-bytes">${formatBytes(u.downloaded_bytes)} / ${u.total_bytes ? formatBytes(u.total_bytes) : "计算中"}</span>
          <span id="upd-prog-speed">${isVerify ? "100%" : (u.speed_bps ? `${formatBytes(u.speed_bps)}/s` : `${pct.toFixed(0)}%`)}</span>
        </div>
      </div>
    `;
    actionsHtml = `<button id="upd-btn-cancel" class="mini-btn ghost" type="button">取消下载</button>`;
  } else if (u.status === "ready") {
    statusBadge += `<span class="update-ver-pill ok">v${escapeHtml(u.latest_version)} 已就绪</span>`;
    statusDesc = `安装包已下载${u.sha256_verified ? "并通过 SHA-256 完整性校验 ✓" : ""}。点击下方按钮将自动静默升级并重启，您的聊天记录与配置会完整保留。`;
    if (u.release_notes) {
      extraHtml += `<div class="update-notes-box">${escapeHtml(u.release_notes)}</div>`;
    }
    actionsHtml = `
      <button id="upd-btn-check" class="mini-btn ghost" type="button">重新检查</button>
      <button id="upd-btn-install" class="mini-btn" type="button">重启并立即更新</button>
    `;
  } else if (u.status === "installing") {
    statusBadge += `<span class="update-ver-pill ok">正在安装重启…</span>`;
    statusDesc = "正在关闭当前窗口并静默升级到新版本，几秒后将自动重新打开「星屿 · Aether」…";
    actionsHtml = `<button class="mini-btn" type="button" disabled>重启更新中…</button>`;
  } else if (u.status === "error") {
    statusBadge += `<span class="update-ver-pill" style="color:var(--err-dot)">检查/下载失败</span>`;
    statusDesc = u.error || "更新过程中发生错误，请检查网络或切换下载线路后重试。";
    actionsHtml = `
      <button id="upd-btn-check" class="mini-btn ghost" type="button">重试检查</button>
      ${u.download_url ? `<button id="upd-btn-download" class="mini-btn" type="button">重试下载</button>` : ""}
    `;
  }

  slot.dataset.renderedStatus = (u.status === "downloading" || u.status === "verifying") ? "downloading_progress" : u.status;
  slot.innerHTML = `
    <div class="update-hero">
      <div style="display:flex;flex-direction:column;gap:5px;min-width:0;flex:1">
        <div class="update-ver-row">
          <strong>星屿 · Aether</strong>
          ${statusBadge}
        </div>
        <div id="upd-prog-desc" class="muted-text" style="line-height:1.5">${escapeHtml(statusDesc)}</div>
      </div>
    </div>
    ${extraHtml}
    <div class="auth-row" style="justify-content:flex-end">${actionsHtml}</div>
  `;

  const btnCheck = $("upd-btn-check");
  if (btnCheck) btnCheck.onclick = async () => {
    const restore = setBtnLoading(btnCheck, "检查中…");
    try {
      const r = await api("/api/update/check", { method: "POST" });
      applyUpdateState(r);
    } catch (e) {
      showToast("检查失败：" + e.message);
    } finally {
      restore();
    }
  };
  const btnDl = $("upd-btn-download");
  if (btnDl) btnDl.onclick = async () => {
    const restore = setBtnLoading(btnDl, "准备下载…");
    try {
      const r = await api("/api/update/download", { method: "POST" });
      applyUpdateState(r);
    } catch (e) {
      showToast("开始下载失败：" + e.message);
    } finally {
      restore();
    }
  };
  const btnCancel = $("upd-btn-cancel");
  if (btnCancel) btnCancel.onclick = async () => {
    const restore = setBtnLoading(btnCancel, "取消中…");
    try {
      const r = await api("/api/update/cancel", { method: "POST" });
      applyUpdateState(r);
    } catch {
      restore();
    } finally {
      restore();
    }
  };
  const btnInstall = $("upd-btn-install");
  if (btnInstall) btnInstall.onclick = async () => {
    const restore = setBtnLoading(btnInstall, "正在重启安装…");
    try {
      const r = await api("/api/update/install", { method: "POST" });
      if (!r.restarting) {
        restore();
        showToast("当前为源码调试模式，已拉起安装向导窗口");
      }
    } catch (e) {
      restore();
      showToast("启动更新失败：" + e.message);
      renderUpdateDynamicSlot();
    }
  };
}

async function openUpdateModal() {
  await loadUpdateState();
  const u = state.updateState || { config: {} };
  const cfg = u.config || {};
  const presets = cfg.mirror_presets || [
    { id: "auto", name: "智能自动（直连优先，无代理自动切国内加速）" },
    { id: "direct", name: "直连 GitHub（代理环境推荐）" },
    { id: "ghfast", name: "国内加速 · ghfast.top" },
    { id: "ghproxy", name: "国内加速 · gh-proxy.com" },
  ];
  const mirrorOptions = presets
    .map((p) => `<option value="${escapeHtml(p.id)}" ${(cfg.mirror_mode || "auto") === p.id ? "selected" : ""}>${escapeHtml(p.name)}</option>`)
    .join("");

  state.updateModalOpen = true;
  openModal("版本与在线更新", `
    <div id="upd-dynamic-slot" style="display:flex;flex-direction:column;gap:10px"></div>
    <details class="drawer update-settings-drawer" open>
      <summary>${SVG.chev}<span>更新设置（下载线路）</span></summary>
      <div class="update-settings-body">
        <div class="field-group">
          <label class="field-label">下载线路（默认智能满速，自动聚合最快节点）</label>
          <select id="upd-mirror-mode" class="field-input">${mirrorOptions}</select>
        </div>
        <label class="update-check-row">
          <input id="upd-auto-check" type="checkbox" ${cfg.auto_check !== false ? "checked" : ""} />
          <span>每次打开「星屿 · Aether」时自动静默检查更新</span>
        </label>
        <label class="update-check-row">
          <input id="upd-auto-download" type="checkbox" ${cfg.auto_download !== false ? "checked" : ""} />
          <span>检测到新版本后自动在后台静默下载（下完随时点一下重启升级）</span>
        </label>
      </div>
    </details>
  `);

  renderUpdateDynamicSlot();

  const savePrefs = async () => {
    try {
      const r = await api("/api/update/config", {
        method: "POST",
        body: JSON.stringify({
          mirror_mode: $("upd-mirror-mode").value,
          auto_check: $("upd-auto-check").checked,
          auto_download: $("upd-auto-download").checked,
          check_now: false,
        }),
      });
      applyUpdateState(r);
      showToast("更新偏好已保存");
    } catch (err) {
      showToast("保存失败：" + err.message);
    }
  };
  $("upd-mirror-mode").onchange = savePrefs;
  $("upd-auto-check").onchange = savePrefs;
  $("upd-auto-download").onchange = savePrefs;

  // Auto-trigger a fresh check when user opens the modal and idle/up_to_date/error
  if (["idle", "up_to_date", "error"].includes(u.status)) {
    api("/api/update/check", { method: "POST" }).then(applyUpdateState).catch(() => {});
  }
}

function openInviteMemberModal() {
  const room = state.activeRoom;
  if (!room) return;
  const currentMembers = [...(room.members || [])];
  const selectedNew = new Set();

  const renderBody = () => {
    const existingHtml = currentMembers.map((id) => {
      const ag = agentMeta(id);
      const canRemove = currentMembers.length > 1;
      return `
        <div class="member-current-row">
          <span class="engine-emblem ${ag.cls}">${ag.icon}</span>
          <div style="flex:1;min-width:0">
            <div style="font-weight:600;font-size:13px">${escapeHtml(ag.name)}</div>
            <div class="muted-text">已在当前对话中</div>
          </div>
          ${canRemove
            ? `<button class="subtle-pill" type="button" data-remove-member="${ag.id}">移出</button>`
            : `<span class="dot-pill ok">当前成员</span>`}
        </div>`;
    }).join("");

    const candidates = AGENT_REGISTRY.filter((ag) => !currentMembers.includes(ag.id));
    const candidatesHtml = candidates.length
      ? candidates.map((ag) => {
          const isReady = !!state.engines[ag.id]?.ready;
          const isSel = selectedNew.has(ag.id);
          return `
            <div class="agent-pick-card multi ${isSel ? "selected" : ""} ${!isReady ? "disabled" : ""}" data-invite-pick="${ag.id}">
              <span class="agent-pick-check">${isSel ? "✓" : ""}</span>
              <span class="engine-emblem ${ag.cls}">${ag.icon}</span>
              <div style="flex:1;min-width:0">
                <div style="font-weight:600;font-size:13px">${escapeHtml(ag.name)}</div>
                <div class="muted-text">${escapeHtml(ag.desc)}</div>
              </div>
              ${isReady
                ? `<span class="dot-pill ok">在线可邀请</span>`
                : `<button class="subtle-pill" type="button" data-invite-login="${ag.id}">去登录</button>`}
            </div>`;
        }).join("")
      : `<div class="muted-text" style="padding:8px 2px">所有可用智能体均已加入当前群聊。</div>`;

    const canSubmit = selectedNew.size > 0;
    openModal("邀请新智能体加入对话", `
      <div class="field-group">
        <label class="field-label">当前会话成员（${currentMembers.length} 位）</label>
        <div class="agent-picker-list">${existingHtml}</div>
      </div>
      <div class="field-group">
        <label class="field-label">选择要邀请的新伙伴（可多选，加入后自动读取当前历史上下文）</label>
        <div class="agent-picker-list">${candidatesHtml}</div>
      </div>
      <div class="modal-footer">
        <button id="inv-cancel" class="mini-btn ghost" type="button">关闭</button>
        ${candidates.length ? `<button id="inv-submit" class="mini-btn" type="button" ${canSubmit ? "" : "disabled"}>确认邀请${selectedNew.size ? `（${selectedNew.size} 位）` : ""}</button>` : ""}
      </div>
    `);

    document.querySelectorAll("[data-invite-login]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openEngineModal(btn.dataset.inviteLogin);
      });
    });

    document.querySelectorAll("[data-remove-member]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const targetId = btn.dataset.removeMember;
        const nextMembers = currentMembers.filter((m) => m !== targetId);
        if (!nextMembers.length) return;
        const restore = setBtnLoading(btn, "移出中…");
        try {
          const res = await api(`/api/rooms/${state.activeRoomId}`, {
            method: "PATCH",
            body: JSON.stringify({ members: nextMembers, emit_divider: true }),
          });
          if (res.room) {
            state.activeRoom = res.room;
            renderRoomHeader();
            syncBottomControls();
            if (state.live.active) renderLiveOrbs();
          }
          showToast(`已将 ${agentMeta(targetId).name} 移出当前对话`);
          openInviteMemberModal();
        } catch (err) {
          showToast("移出失败：" + err.message);
        } finally {
          restore();
        }
      });
    });

    document.querySelectorAll("[data-invite-pick]").forEach((card) => {
      card.addEventListener("click", () => {
        if (card.classList.contains("disabled")) {
          showToast("该引擎尚未登录，请先点击右侧「去登录」完成配置");
          return;
        }
        const id = card.dataset.invitePick;
        if (selectedNew.has(id)) selectedNew.delete(id);
        else selectedNew.add(id);
        renderBody();
      });
    });

    $("inv-cancel").onclick = closeModal;
    const subBtn = $("inv-submit");
    if (subBtn) {
      subBtn.onclick = async () => {
        if (!selectedNew.size) return;
        const nextMembers = [...currentMembers, ...selectedNew];
        const joinedNames = [...selectedNew].map((m) => agentMeta(m).name).join("、");
        const restore = setBtnLoading(subBtn, "邀请中…");
        try {
          const res = await api(`/api/rooms/${state.activeRoomId}`, {
            method: "PATCH",
            body: JSON.stringify({ members: nextMembers, emit_divider: true }),
          });
          if (res.room) {
            state.activeRoom = res.room;
            renderRoomHeader();
            syncBottomControls();
            if (state.live.active) renderLiveOrbs();
          }
          closeModal();
          showToast(`已邀请 ${joinedNames} 加入当前对话`, 3600);
        } catch (err) {
          showToast("邀请失败：" + err.message);
        } finally {
          restore();
        }
      };
    }
  };

  renderBody();
}

function openCreateRoomModal(mode) {
  const isGroup = mode === "group";
  // Default empty selection for BOTH group and single chat; only online logged-in agents can be selected
  const selected = new Set();
  let roomTitle = "";
  let wsDir = state.activeRoom?.workspace_dir || "";

  const renderBody = (focusTitle = false) => {
    const prevScroll = $("modal-body")?.scrollTop || 0;
    // Never allow any offline / logged-out engine to stay selected
    for (const id of [...selected]) {
      if (!state.engines[id]?.ready) selected.delete(id);
    }
    const onlineCount = AGENT_REGISTRY.filter((ag) => !!state.engines[ag.id]?.ready).length;

    const cardsHtml = AGENT_REGISTRY.map((ag) => {
      const stObj = state.engines[ag.id];
      const isReady = !!stObj?.ready;
      const isStarting = !!stObj?.starting || (!state.enginesInitialized && !stObj);
      const isSel = isReady && selected.has(ag.id);
      const badge = isReady ? "在线" : (isStarting ? "连接中…" : "未登录");
      return `
        <div class="agent-pick-card ${isGroup ? "multi" : "single"} ${isSel ? "selected" : ""} ${!isReady ? "disabled" : ""}" data-agent-pick="${ag.id}" title="${isReady ? (isSel ? "点击取消选择" : "点击选择该伙伴") : (isStarting ? "正在连接检测该伙伴，请稍候…" : "该伙伴尚未登录，请先点击右侧「去登录」")}">
          <span class="agent-pick-check">${isSel ? "✓" : ""}</span>
          <span class="engine-emblem ${ag.cls}">${ag.icon}</span>
          <div style="flex:1;min-width:0">
            <div style="font-weight:600;font-size:13px">${escapeHtml(ag.name)}</div>
            <div class="muted-text">${escapeHtml(ag.desc)}</div>
          </div>
          ${isReady
            ? `<span class="dot-pill ok">${badge}</span>`
            : (isStarting
                ? `<span class="dot-pill loading">连接中…</span>`
                : `<button class="subtle-pill" type="button" data-goto-login="${ag.id}">去登录</button>`)}
        </div>`;
    }).join("");

    const canSubmit = selected.size > 0;
    const pickerLabel = isGroup
      ? `选择加入群聊的智能体（已选 ${selected.size} 位 · 当前在线 ${onlineCount} 位，可选 1 位或多位）`
      : `选择对话智能体（单选 · 当前在线 ${onlineCount} 位${selected.size ? " · 已选 1 位" : " · 请点选 1 位"}）`;
    const emptyOnlineHint = onlineCount === 0
      ? `<div class="muted-text" style="color:var(--err-dot)">当前暂无已登录在线的智能体，请先点击任意伙伴右侧的「去登录」完成接入。</div>`
      : "";
    const submitTitle = canSubmit
      ? (isGroup ? "创建所选智能体的群聊" : "与所选智能体开始单聊")
      : "请先至少选择 1 位已登录在线的智能体";

    openModal(
      isGroup ? "新建群聊" : "新建单聊",
      `
        <div class="field-group">
          <label class="field-label">${isGroup ? "群聊昵称" : "会话名称（可选）"}</label>
          <input id="cr-title" class="field-input" type="text" value="${escapeHtml(roomTitle)}" placeholder="${isGroup ? "例如：代码评审组、论文工作室（留空自动命名）" : "留空则默认使用伙伴名称"}" />
        </div>
        <div class="field-group">
          <label class="field-label">${pickerLabel}</label>
          ${emptyOnlineHint}
          <div class="agent-picker-list">${cardsHtml}</div>
        </div>
        <div class="field-group">
          <label class="field-label">绑定工作区目录</label>
          <div class="auth-row">
            <input id="cr-ws" class="field-input" style="flex:1" type="text" value="${escapeHtml(wsDir)}" />
            <button id="cr-pick-ws" class="mini-btn ghost" type="button">浏览</button>
          </div>
        </div>
        <div class="modal-footer">
          <button id="cr-cancel" class="mini-btn ghost" type="button">取消</button>
          <button id="cr-submit" class="mini-btn" type="button" ${canSubmit ? "" : "disabled"} title="${escapeHtml(submitTitle)}">${isGroup ? "创建群聊" : "开始对话"}</button>
        </div>
      `
    );

    const modalBody = $("modal-body");
    if (modalBody && prevScroll > 0) modalBody.scrollTop = prevScroll;
    const titleEl = $("cr-title");
    if (focusTitle && titleEl) titleEl.focus();

    document.querySelectorAll("[data-goto-login]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openEngineModal(btn.dataset.gotoLogin);
      });
    });

    document.querySelectorAll("[data-agent-pick]").forEach((card) => {
      card.addEventListener("click", () => {
        const id = card.dataset.agentPick;
        if (!state.engines[id]?.ready) {
          showToast(`${agentMeta(id).name} 尚未登录，请先点击右侧「去登录」完成接入`);
          return;
        }
        roomTitle = $("cr-title").value;
        wsDir = $("cr-ws").value;
        if (isGroup) {
          if (selected.has(id)) selected.delete(id);
          else selected.add(id);
        } else {
          if (selected.has(id)) selected.delete(id);
          else {
            selected.clear();
            selected.add(id);
          }
        }
        renderBody(false);
      });
    });

    $("cr-pick-ws").onclick = async () => {
      if (window.pywebview?.api?.pick_folder) {
        const picked = await window.pywebview.api.pick_folder();
        if (picked) { wsDir = picked; $("cr-ws").value = picked; }
      }
    };
    $("cr-cancel").onclick = closeModal;
    $("cr-submit").onclick = async () => {
      const members = [...selected].filter((id) => !!state.engines[id]?.ready);
      if (!members.length) return;
      let title = $("cr-title").value.trim();
      if (!title) {
        title = members.map((m) => agentMeta(m).name).join(" · ");
      }
      const btn = $("cr-submit");
      const restore = setBtnLoading(btn, "创建中…");
      try {
        const res = await api("/api/rooms", {
          method: "POST",
          body: JSON.stringify({
            title,
            kind: members.length > 1 ? "group" : members[0],
            members,
            workspace_dir: $("cr-ws").value.trim(),
            collab_mode: "natural",
          }),
        });
        closeModal();
        await loadRooms();
        await selectRoom(res.room.id);
      } catch (err) {
        showToast("创建会话失败：" + (err.message || err));
      } finally {
        restore();
      }
    };
  };

  renderBody(true);
}

function openRenameRoomModal() {
  const r = state.activeRoom;
  if (!r) return;
  openModal("修改会话名称", `
    <div class="field-group">
      <label class="field-label">新的会话 / 群聊昵称</label>
      <input id="rn-input" class="field-input" type="text" value="${escapeHtml(r.title)}" />
    </div>
    <div class="modal-footer">
      <button id="rn-cancel" class="mini-btn ghost">取消</button>
      <button id="rn-save" class="mini-btn">保存</button>
    </div>
  `);
  const inp = $("rn-input");
  inp.focus();
  inp.select();
  const doSave = async () => {
    const val = inp.value.trim();
    if (!val) return;
    const restore = setBtnLoading($("rn-save"), "保存中…");
    try {
      await api(`/api/rooms/${r.id}`, { method: "PATCH", body: JSON.stringify({ title: val, emit_divider: false }) });
      closeModal();
      showToast("会话名称已更新");
    } catch (err) {
      showToast("保存失败：" + (err.message || err));
    } finally {
      restore();
    }
  };
  $("rn-cancel").onclick = closeModal;
  $("rn-save").onclick = doSave;
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") doSave(); });
}

function openDeleteRoomModal(room) {
  openModal("删除会话", `
    <div class="muted-text" style="color:var(--text-secondary)">确定要删除会话「<strong>${escapeHtml(room.title)}</strong>」及其本地聊天记录吗？此操作无法撤销。</div>
    <div class="modal-footer">
      <button id="dl-cancel" class="mini-btn ghost">取消</button>
      <button id="dl-ok" class="mini-btn danger">确认删除</button>
    </div>
  `);
  $("dl-cancel").onclick = closeModal;
  $("dl-ok").onclick = async () => {
    const restore = setBtnLoading($("dl-ok"), "删除中…");
    try {
      await api(`/api/rooms/${room.id}`, { method: "DELETE" });
      closeModal();
      if (state.activeRoomId === room.id) {
        state.activeRoomId = null;
        state.activeRoom = null;
      }
      await loadRooms();
      showToast("会话已删除");
    } catch (err) {
      showToast("删除失败：" + (err.message || err));
    } finally {
      restore();
    }
  };
}

function openQuickSearchModal() {
  openModal("快速切换会话", `
    <input id="qs-input" class="field-input" type="text" placeholder="输入关键词搜索会话名称或目录…" />
    <div id="qs-list" class="search-results"></div>
  `);
  const render = (q) => {
    const ql = (q || "").toLowerCase();
    const matches = state.rooms.filter((r) => !ql || r.title.toLowerCase().includes(ql) || r.workspace_dir.toLowerCase().includes(ql));
    $("qs-list").innerHTML = matches.length
      ? matches.map((r) => `<div class="search-row" data-qs-id="${r.id}"><span>${escapeHtml(r.title)}</span><span class="muted-text">${escapeHtml(r.workspace_dir.split(/[\\/]/).pop() || "")}</span></div>`).join("")
      : `<div class="muted-text" style="padding:10px;text-align:center">未找到匹配的会话</div>`;
    $("qs-list").querySelectorAll("[data-qs-id]").forEach((el) => el.addEventListener("click", () => {
      closeModal();
      selectRoom(el.dataset.qsId);
    }));
  };
  render("");
  $("qs-input").focus();
  $("qs-input").addEventListener("input", (e) => render(e.target.value));
}

function _formatUsageSummary(engine, prof) {
  const rows = prof.usage || [];
  if (!rows.length) return "";
  if (engine === "antigravity") {
    const hasPrimarySummary = prof.short_pct != null || prof.weekly_pct != null;
    const parts = [];
    for (const r of rows) {
      const isGemini = (r.group || "").toLowerCase().includes("gemini");
      if (hasPrimarySummary && isGemini) continue;
      const g = isGemini ? "Gemini" : "Claude/GPT";
      const w = (r.window || "").toLowerCase().includes("five") ? "5h" : ((r.window || "").toLowerCase().includes("week") ? "周" : r.window);
      parts.push(`${g} ${w}: ${r.remaining}`);
    }
    return parts.slice(0, 4).map((t) => `<span>${escapeHtml(t)}</span>`).join("");
  }
  const hasSummary = prof.short_pct != null || prof.weekly_pct != null;
  if (hasSummary) return "";
  return rows.map((r) => `<span>${escapeHtml(r.window || r.group)}: ${escapeHtml(r.remaining)}</span>`).join("");
}

function scrollIntoModalView(el) {
  if (!el) return;
  requestAnimationFrame(() => {
    const body = $("modal-body");
    if (!body) {
      el.scrollIntoView({ behavior: "smooth", block: "nearest" });
      return;
    }
    const bRect = body.getBoundingClientRect();
    const eRect = el.getBoundingClientRect();
    const pad = 18;
    if (eRect.bottom + pad > bRect.bottom) {
      body.scrollTo({
        top: body.scrollTop + (eRect.bottom - bRect.bottom) + pad,
        behavior: "smooth",
      });
    } else if (eRect.top - pad < bRect.top) {
      body.scrollTo({
        top: Math.max(0, body.scrollTop - (bRect.top - eRect.top) - pad),
        behavior: "smooth",
      });
    }
  });
}

function setBtnLoading(btn, label) {
  if (!btn) return () => {};
  if (btn.dataset.loadingActive === "1") return () => {};
  const prevHtml = btn.innerHTML;
  const prevMinWidth = btn.style.minWidth;
  const rect = btn.getBoundingClientRect?.();
  if (rect && rect.width > 0) {
    btn.style.minWidth = `${Math.ceil(rect.width)}px`;
  }
  btn.dataset.loadingActive = "1";
  btn.disabled = true;
  btn.classList.add("is-loading");
  btn.innerHTML = `<span class="btn-spinner"></span>${label ? `<span>${escapeHtml(label)}</span>` : ""}`;
  let restored = false;
  return () => {
    if (restored) return;
    restored = true;
    delete btn.dataset.loadingActive;
    btn.classList.remove("is-loading");
    btn.style.minWidth = prevMinWidth;
    if (btn.isConnected) {
      btn.innerHTML = prevHtml;
      btn.disabled = false;
    }
  };
}

function renderWslSandboxBanner() {
  const box = $("acc-wsl-slot");
  if (!box) return;
  const st = state.wslStatus;
  if (!st) {
    box.innerHTML = `<div class="acc-wsl-head"><div class="acc-wsl-title"><span>🔒 WSL 2 原生多号隔离沙盒</span><span class="acc-badge">检测中…</span></div></div>`;
    return;
  }
  const init = st.init || {};
  const isRunning = !!init.running;
  const isReady = !!st.sandbox_ready && !isRunning;
  const wslOk = !!st.wsl_available;

  let badgeHtml = `<span class="acc-badge">未初始化</span>`;
  if (isRunning) badgeHtml = `<span class="acc-badge ready">初始化中 ${Number(init.pct || 0)}%</span>`;
  else if (isReady) badgeHtml = `<span class="acc-badge active">已就绪 · Linux agy ${escapeHtml(st.agy_version || "")}</span>`;
  else if (!wslOk) badgeHtml = `<span class="acc-badge warn">未启用 WSL 2</span>`;

  let descHtml = "";
  if (isRunning) {
    descHtml = `<div class="muted-text">${escapeHtml(init.detail || "正在自动部署轻量 WSL 2 沙盒与官方 Linux agy…")}</div>
      <div class="acc-wsl-prog-track"><div class="acc-wsl-prog-fill" style="width:${Math.max(4, Math.min(100, Number(init.pct || 5)))}%"></div></div>`;
  } else if (isReady) {
    const mbTxt = st.disk_mb ? ` · 占用 ${st.disk_mb} MB` : "";
    const proxyTxt = st.proxy_detected ? " · 已自动桥接本机代理" : "";
    descHtml = `<div class="muted-text">支持无限个官方 Pro 账号在独立 Linux 密钥环中永久常驻、互不串号、绝不影响本机 Windows 桌面版${mbTxt}${proxyTxt}。在下方任意辅号点「🔒 独立登录 (WSL2)」即可绑定。</div>`;
  } else if (wslOk) {
    descHtml = `<div class="muted-text">${init.error ? `<span style="color:#ef4444">${escapeHtml(init.error)}</span> · ` : ""}已检测到本机已开启 WSL 2！点击右侧按钮全自动部署精简沙盒与官方 Linux agy（保存在星屿数据目录，不占 C 盘）。</div>`;
  } else {
    descHtml = `<div class="muted-text">${escapeHtml(st.hint || "本机尚未启用 WSL 2。点击右侧「一键启用 WSL 2」，按系统提示重启电脑一次后即可一键部署多号原生隔离。")}</div>`;
  }

  let actionsHtml = "";
  if (isRunning) {
    actionsHtml = `<button type="button" class="mini-btn ghost" disabled><span class="btn-spinner"></span><span>自动部署中…</span></button>`;
  } else if (isReady) {
    actionsHtml = `<button type="button" id="wsl-btn-recheck" class="mini-btn ghost">重新检测</button>`;
  } else if (wslOk) {
    actionsHtml = `<button type="button" id="wsl-btn-init" class="mini-btn">一键初始化隔离环境</button>`;
  } else {
    actionsHtml = `<button type="button" id="wsl-btn-enable" class="mini-btn">一键启用 WSL 2</button>
      <button type="button" id="wsl-btn-recheck" class="mini-btn ghost">重新检测</button>`;
  }

  box.innerHTML = `
    <div class="acc-wsl-head">
      <div class="acc-wsl-title"><span>🔒 WSL 2 原生多号隔离沙盒</span>${badgeHtml}</div>
      <div class="acc-wsl-actions">${actionsHtml}</div>
    </div>
    ${descHtml}
  `;

  const btnInit = $("wsl-btn-init");
  if (btnInit) {
    btnInit.onclick = async () => {
      const restore = setBtnLoading(btnInit, "启动部署中…");
      try {
        state.wslStatus = await api("/api/wsl/init", { method: "POST" });
        renderWslSandboxBanner();
        showToast("已开始一键部署 WSL 2 隔离沙盒与官方 Linux agy，请稍候…");
      } catch (e) {
        showToast(`启动初始化失败：${e.message || e}`, 4200);
        restore();
      }
    };
  }
  const btnEnable = $("wsl-btn-enable");
  if (btnEnable) {
    btnEnable.onclick = async () => {
      const restore = setBtnLoading(btnEnable, "正在调起…");
      try {
        const res = await api("/api/wsl/enable", { method: "POST" });
        showToast(res.message || "已调起 Windows 官方 WSL 2 启用程序", 5500);
      } catch (e) {
        showToast(`启用失败：${e.message || e}`, 4500);
      } finally {
        restore();
      }
    };
  }
  const btnRecheck = $("wsl-btn-recheck");
  if (btnRecheck) {
    btnRecheck.onclick = async () => {
      const restore = setBtnLoading(btnRecheck, "检测中…");
      try {
        state.wslStatus = await api("/api/wsl/status?force=true");
        renderWslSandboxBanner();
      } catch (e) {
        showToast(`检测失败：${e.message || e}`);
        restore();
      }
    };
  }
}

const ENGINE_POOL_META = {
  antigravity: {
    title: "Antigravity 多账号池与无感切换",
    hasCli: true,
    hasOauth: true,
    hasQuotaPct: true,
    hasWsl: true,
    cliTitle: "Antigravity 官方 CLI (agy.exe)",
    cliEstSize: "约 90 MB",
    oauthTag: "跟随本机桌面端",
    oauthBtn: "本机 Google 登录",
    currency: "$",
    apiPlaceholder: "粘贴 Google AI Studio 的 Gemini API Key (AIza...)",
    defaultBase: "",
    defaultProto: "gemini",
    addPlaceholder: "新辅号备注（如：Pro 辅号 2 / WSL2 独立号 / Sub2API）",
    isolationSummary: "主号复用本机官方 Google 登录；每个辅号支持 <strong>WSL 2 官方原生独立隔离（无限多 Pro 号永久常驻、零干扰桌面版）/ 官方 API Key / Sub2API 或第三方中转</strong>。",
    defaultEmptyHint: "本机默认槽位（跟随桌面端，也可点「🔒 独立登录 (WSL2)」彻底锁定隔离）",
    backupEmptyHint: "点击「🔒 独立登录 (WSL2)」零干扰常驻 Pro 账号；也支持 API Key 或 Sub2API 中转",
    officialUrl: "https://antigravity.google/",
  },
  codex: {
    title: "Codex 多账号池与无感切换",
    hasCli: true,
    hasOauth: true,
    hasQuotaPct: true,
    hasWsl: false,
    cliTitle: "Codex 官方 CLI (codex.exe)",
    cliEstSize: "约 195 MB",
    oauthTag: "ChatGPT 账号",
    oauthBtn: "ChatGPT 登录",
    currency: "$",
    apiPlaceholder: "粘贴 OpenAI API Key (sk-...)",
    defaultBase: "",
    defaultProto: "openai",
    addPlaceholder: "新辅号备注（如：ChatGPT 辅号 / Sub2API 中转）",
    isolationSummary: "主号与每个辅号均支持 <strong>ChatGPT 账号登录（Windows 原生 <code>CODEX_HOME</code> 独立文件隔离，无需 WSL 2、不影响 Codex 桌面端）/ OpenAI API Key / Sub2API 或第三方中转</strong>。",
    defaultEmptyHint: "本机默认 Codex 配置（支持 ChatGPT 账号 / API Key / Sub2API）",
    backupEmptyHint: "支持独立 ChatGPT 账号 / OpenAI API Key / Sub2API 中转三种方式",
    officialUrl: "https://github.com/openai/codex/releases",
  },
  claude: {
    title: "Claude Code 多账号池与无感切换",
    hasCli: true,
    hasOauth: true,
    hasQuotaPct: true,
    hasWsl: false,
    cliTitle: "Claude Code 官方 CLI (claude.exe)",
    cliEstSize: "约 302 MB",
    oauthTag: "Claude 官方账号",
    oauthBtn: "Claude 官方登录",
    currency: "$",
    apiPlaceholder: "粘贴 Anthropic API Key (sk-ant-...)",
    defaultBase: "https://api.anthropic.com",
    defaultProto: "anthropic",
    addPlaceholder: "新辅号备注（如：Claude Max 辅号 / Anthropic API / Sub2API）",
    isolationSummary: "原生支持 <strong><code>CLAUDE_CONFIG_DIR</code> 独立目录隔离（无需 WSL 2，多 Pro/Max 账号互不干扰）</strong>，同时支持 Anthropic 官方 API Key 与 Sub2API / 兼容中转池自动无缝切换。",
    defaultEmptyHint: "主号自动识别本机 Claude 官方 OAuth 登录态，也可绑定 Anthropic API Key 或 Sub2API",
    backupEmptyHint: "点击「Claude 官方登录」将在独立目录完成 OAuth 授权（零干扰主号），也支持 API Key / 中转",
    officialUrl: "https://claude.ai/login",
  },
  muse: {
    title: "Muse 多账号池与无感切换",
    hasCli: true,
    hasOauth: true,
    hasQuotaPct: true,
    hasWsl: false,
    cliTitle: "Muse Code 官方 CLI (muse)",
    cliEstSize: "约 393 MB",
    oauthTag: "Meta 官方账号",
    oauthBtn: "Meta 官方登录",
    currency: "$",
    apiPlaceholder: "粘贴 Meta Model API Key",
    defaultBase: "https://api.meta.ai/v1",
    defaultProto: "openai",
    addPlaceholder: "新辅号备注（如：Meta 辅号 2 / Meta Model API / Sub2API）",
    isolationSummary: "对接 Meta 开发者端 <strong>Muse Code CLI / Meta Model API</strong>，原生支持 <code>XDG_CONFIG_HOME / MUSE_AUTH_PATH</code> 独立目录多号隔离（无需 WSL 2）。<br/>提示：消费端「Muse 免费版桌面端（含每周 1 亿及邀请码 10 亿词元）」与开发者端额度体系独立、暂不互通；CLI 浏览器登录需开发者端订阅（Everyday $5/月起），也可直接接入 Meta Model API Key 或 Sub2API 中转。",
    defaultEmptyHint: "主号支持 Meta 开发者端 CLI OAuth 登录（需开发者端订阅）、Meta Model API Key 或 Sub2API 中转",
    backupEmptyHint: "点击「Meta 官方登录」将在独立目录完成开发者端 CLI 授权（零干扰主号），也支持 API Key / 中转",
    officialUrl: "https://dev.meta.ai/",
  },
  deepseek: {
    title: "DeepSeek Harness 多账号池与无感切换",
    hasCli: false,
    hasOauth: false,
    hasQuotaPct: false,
    hasWsl: false,
    cliTitle: "",
    cliEstSize: "",
    oauthTag: "官方 API Key",
    oauthBtn: "",
    currency: "¥",
    apiPlaceholder: "粘贴 DeepSeek 官方 API Key (sk-...)",
    defaultBase: "https://api.deepseek.com/v1",
    defaultProto: "openai",
    addPlaceholder: "新辅号备注（如：DeepSeek 备用 Key / Sub2API 中转）",
    isolationSummary: "DeepSeek 官方暂未开放 OAuth；本工作台原生支持<strong>多组官方 API Key（自动实测 <code>/user/balance</code> 人民币/美元余额）+ Sub2API / 兼容中转池</strong>，余额低于下限或遇 402/429 自动无缝切换续跑。",
    defaultEmptyHint: "点击下方「API Key」粘贴 DeepSeek 官方 sk-... 密钥，或「Sub2API / 中转」接入兼容网关",
    backupEmptyHint: "可绑定独立 DeepSeek API Key 或 Sub2API 中转作为备用池，余额低时自动切入",
    officialUrl: "https://platform.deepseek.com/api_keys",
  },
  doubao: {
    title: "豆包 (Doubao) 多账号池与无感切换",
    hasCli: false,
    hasOauth: false,
    hasQuotaPct: false,
    hasWsl: false,
    cliTitle: "",
    cliEstSize: "",
    oauthTag: "火山方舟 API",
    oauthBtn: "",
    currency: "¥",
    apiPlaceholder: "粘贴火山方舟 API Key",
    defaultBase: "https://ark.cn-beijing.volces.com/api/v3",
    defaultProto: "openai",
    addPlaceholder: "新辅号备注（如：方舟备用 Key / Seed 接入点 / Sub2API）",
    isolationSummary: "豆包暂未开放 OAuth；本工作台原生支持<strong>多组火山方舟 API Key（每个槽位可独立绑定推理接入点 <code>ep-...</code>）+ Sub2API / 兼容中转池</strong>，遇 402/429 限流或欠费自动无缝切换续跑。",
    defaultEmptyHint: "点击下方「API Key」填写火山方舟密钥与模型/接入点 ID，或「Sub2API / 中转」接入兼容网关",
    backupEmptyHint: "可绑定独立火山方舟 API Key / 接入点或 Sub2API 中转作为备用池",
    officialUrl: "https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
  },
};

function formatEta(sec) {
  if (sec == null || !isFinite(sec) || sec <= 0) return "";
  const s = Math.round(Number(sec));
  if (s < 60) return `约剩 ${Math.max(1, s)} 秒`;
  const m = Math.floor(s / 60);
  const r = s % 60;
  return r > 0 ? `约剩 ${m} 分 ${r} 秒` : `约剩 ${m} 分钟`;
}

async function triggerCliInstall(engine, { autoLogin = true, profileId = "default", triggerBtn = null, loadingLabel = "正在启动…" } = {}) {
  const restore = setBtnLoading(triggerBtn, loadingLabel);
  try {
    const res = await api(`/api/cli/install/${engine}`, {
      method: "POST",
      body: JSON.stringify({ auto_login: autoLogin, profile_id: profileId }),
    });
    if (res.state) state.cliInstallers[engine] = res.state;
    if (state.engineModalOpen === engine) {
      renderCliInstallerBanner(engine);
      scrollIntoModalView($("acc-cli-slot"));
    }
    renderEngineCards();
  } catch (e) {
    showToast(`启动 CLI 安装失败：${e.message || e}`, 4500);
  } finally {
    restore();
  }
}

function renderCliInstallerBanner(engine) {
  const box = $("acc-cli-slot");
  const meta = ENGINE_POOL_META[engine];
  if (!box || !meta || !meta.hasCli) return;

  const info = state.engines[engine] || {};
  const cliFound = info.cli_found === true || Boolean(info.cli_exe);
  const cliExe = info.cli_exe || info.exe || "";
  const st = state.cliInstallers[engine] || { stage: "idle" };
  const stage = st.stage || "idle";
  const isRunning = ["resolving", "downloading", "verifying", "installing"].includes(stage);

  const buildStageBadge = () => {
    if (stage === "resolving") return "获取官方版本…";
    if (stage === "downloading") return `下载中 ${Number(st.percent || 0).toFixed(1)}%`;
    if (stage === "verifying") return "校验完整性…";
    if (stage === "installing") return "配置安装中…";
    return "安装中…";
  };
  const buildBytesText = () => {
    if (stage === "resolving") return "正在连接官方分发服务器解析文件大小…";
    const dl = formatBytes(st.downloaded_bytes || 0);
    const tot = st.total_bytes ? formatBytes(st.total_bytes) : "获取总大小中…";
    return `${dl} / ${tot}`;
  };
  const buildSpeedText = () => {
    if (stage === "verifying" || stage === "installing") return "100%";
    if (stage === "resolving") return "";
    const parts = [];
    if (st.speed_bps) parts.push(`${formatBytes(st.speed_bps)}/s`);
    const eta = formatEta(st.eta_sec);
    if (eta) parts.push(eta);
    return parts.join(" · ") || `${Math.round(Number(st.percent || 0))}%`;
  };

  // Fast flicker-free in-place DOM update while actively downloading / installing!
  if (isRunning && box.dataset.renderedMode === "running" && $("cli-prog-fill")) {
    const pct = Math.min(100, Math.max(0, Number(st.percent || 0)));
    const indet = stage === "resolving" || (stage === "downloading" && !st.total_bytes && !st.downloaded_bytes);
    const fill = $("cli-prog-fill");
    fill.classList.toggle("indeterminate", indet);
    fill.style.width = `${(stage === "verifying" || stage === "installing") ? 100 : pct}%`;
    const bEl = $("cli-prog-badge");
    if (bEl) bEl.textContent = buildStageBadge();
    const dEl = $("cli-prog-desc");
    if (dEl) dEl.textContent = st.message || `正在下载安装 ${meta.cliTitle}…`;
    const bytesEl = $("cli-prog-bytes");
    if (bytesEl) bytesEl.textContent = buildBytesText();
    const spdEl = $("cli-prog-speed");
    if (spdEl) spdEl.textContent = buildSpeedText();
    return;
  }

  if (isRunning) {
    const pct = Math.min(100, Math.max(0, Number(st.percent || 0)));
    const indet = stage === "resolving" || (stage === "downloading" && !st.total_bytes && !st.downloaded_bytes);
    box.dataset.renderedMode = "running";
    box.className = "acc-cli-card active-dl";
    box.innerHTML = `
      <div class="acc-wsl-head">
        <div class="acc-wsl-title">
          <span>⬇️ ${escapeHtml(meta.cliTitle)}</span>
          <span id="cli-prog-badge" class="acc-badge ready">${escapeHtml(buildStageBadge())}</span>
        </div>
        <div class="acc-wsl-actions">
          <button type="button" id="cli-btn-cancel" class="mini-btn ghost">取消下载</button>
        </div>
      </div>
      <div id="cli-prog-desc" class="muted-text" style="color:var(--text-primary)">${escapeHtml(st.message || `正在下载安装 ${meta.cliTitle}…`)}</div>
      <div class="update-progress-wrap">
        <div class="update-progress-track">
          <div id="cli-prog-fill" class="update-progress-fill ${indet ? "indeterminate" : ""}" style="width:${(stage === "verifying" || stage === "installing") ? 100 : pct}%"></div>
        </div>
        <div class="update-progress-meta">
          <span id="cli-prog-bytes">${escapeHtml(buildBytesText())}</span>
          <span id="cli-prog-speed">${escapeHtml(buildSpeedText())}</span>
        </div>
      </div>
    `;
    const btnCliCancel = $("cli-btn-cancel");
    btnCliCancel.onclick = async () => {
      const restore = setBtnLoading(btnCliCancel, "取消中…");
      try {
        const r = await api(`/api/cli/install/${engine}/cancel`, { method: "POST" });
        if (r.state) state.cliInstallers[engine] = r.state;
        renderCliInstallerBanner(engine);
        renderEngineCards();
      } catch {
      } finally {
        restore();
      }
    };
    return;
  }

  if (!cliFound) {
    box.dataset.renderedMode = "missing";
    box.className = "acc-cli-card missing";
    const storeHint = engine === "muse" && info.muse_store_detected
      ? `<div class="muted-text" style="padding:6px 8px;border-radius:7px;background:var(--agy-soft);color:var(--text-primary);line-height:1.5">
           💡 检测到本机已安装消费端微软商店版 Muse 桌面端：该桌面端与开发者端 Muse Code CLI 属于两套独立额度体系，消费端免费额度（含 10 亿邀请词元）暂不互通；若已开通开发者端 Muse Code 订阅，可点击右侧一键安装 CLI 登录，否则请使用下方 API Key 或 Sub2API 中转。
         </div>`
      : "";
    const errLine = stage === "error" && st.error
      ? `<div class="muted-text" style="color:#ef4444;line-height:1.45">⚠️ 上次安装失败：${escapeHtml(st.error)}</div>`
      : "";
    box.innerHTML = `
      <div class="acc-wsl-head">
        <div class="acc-wsl-title">
          <span>⚡ ${escapeHtml(meta.cliTitle)}</span>
          <span class="acc-badge warn">未检测到本机 CLI</span>
        </div>
        <div class="acc-wsl-actions">
          <button type="button" id="cli-btn-install" class="mini-btn">⚡ 一键安装并登录（${escapeHtml(meta.cliEstSize)}）</button>
        </div>
      </div>
      <div class="muted-text" style="line-height:1.5">尚未在本机检测到官方 OAuth 运行组件。点击上方按钮直连官方源高速下载并自动配置 PATH（实时显示文件总大小、进度条、下载速度与剩余时间），装完自动拉起官方账号登录。</div>
      ${storeHint}
      ${errLine}
    `;
    const btnCliInstall = $("cli-btn-install");
    btnCliInstall.onclick = () => triggerCliInstall(engine, { autoLogin: true, profileId: "default", triggerBtn: btnCliInstall, loadingLabel: "正在启动…" });
    return;
  }

  // CLI already installed: compact 1-line bar with optional 1-click update / reinstall!
  box.dataset.renderedMode = "ready";
  box.className = "acc-cli-card ready";
  const doneNote = stage === "done" && st.version
    ? `<span class="acc-badge active">已更新 v${escapeHtml(st.version)}${st.sha_verified ? " · 校验通过" : ""}</span>`
    : `<span class="acc-badge active">已就绪</span>`;
  const errLine = stage === "error" && st.error
    ? `<div class="muted-text" style="color:#ef4444;line-height:1.4">⚠️ 更新失败：${escapeHtml(st.error)}</div>`
    : "";
  box.innerHTML = `
    <div class="acc-wsl-head">
      <div class="acc-wsl-title" style="min-width:0;flex:1">
        <span>✓ ${escapeHtml(meta.cliTitle)}</span>
        ${doneNote}
        ${cliExe ? `<span class="muted-text" style="font-family:var(--font-mono);font-size:11px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${escapeHtml(cliExe)}">${escapeHtml(cliExe)}</span>` : ""}
      </div>
      <div class="acc-wsl-actions">
        <button type="button" id="cli-btn-reinstall" class="mini-btn ghost" title="重新从官方源下载最新版 ${escapeHtml(meta.cliTitle)}（${escapeHtml(meta.cliEstSize)}，实时显示大小与进度）">更新 / 重装 CLI</button>
      </div>
    </div>
    ${errLine}
  `;
  const btnCliReinstall = $("cli-btn-reinstall");
  btnCliReinstall.onclick = () => triggerCliInstall(engine, { autoLogin: false, profileId: "default", triggerBtn: btnCliReinstall, loadingLabel: "准备更新…" });
}

function renderAccountPoolSlot(engine) {
  const slot = $("acc-pool-slot");
  if (!slot) return;
  const meta = ENGINE_POOL_META[engine] || ENGINE_POOL_META.codex;
  const info = state.engines[engine] || {};
  const cliFound = info.cli_found === true || Boolean(info.cli_exe);
  const isExtra = ["claude", "muse", "deepseek", "doubao"].includes(engine);
  const pool = state.accountPools[engine] || {
    active_id: "default",
    primary_id: "default",
    auto_switch: true,
    short_threshold_pct: 10,
    weekly_threshold_pct: 10,
    api_balance_threshold: 1.0,
    profiles: [],
  };
  const profiles = pool.profiles || [];
  const shortTh = Number(pool.short_threshold_pct ?? pool.threshold_pct ?? 10);
  const weeklyTh = Number(pool.weekly_threshold_pct ?? pool.threshold_pct ?? 10);
  const balTh = Number(pool.api_balance_threshold ?? 1.0);
  const curSym = meta.currency || "$";

  const policyEl = $("acc-policy-slot");
  if (policyEl) {
    const pctRowsHtml = meta.hasQuotaPct
      ? `
        <div class="acc-thresh-item">
          <span>5小时 / 短周期下限 <span class="muted-text">(含短周期订阅号生效，无短周期号自动跳过)</span></span>
          <div class="acc-thresh-ctrl">
            ${[5, 10, 15, 20].map((v) => `<button type="button" class="acc-thresh-chip ${shortTh === v ? "active" : ""}" data-short-th="${v}">${v}%</button>`).join("")}
            <input id="acc-short-input" class="acc-thresh-input" type="number" min="0" max="50" value="${shortTh}" />
            <span>%</span>
          </div>
        </div>
        <div class="acc-thresh-item">
          <span>周额度 / 长周期下限 <span class="muted-text">(Pro / Max / Ultra 等含周额度号生效)</span></span>
          <div class="acc-thresh-ctrl">
            ${[5, 10, 15, 20].map((v) => `<button type="button" class="acc-thresh-chip ${weeklyTh === v ? "active" : ""}" data-weekly-th="${v}">${v}%</button>`).join("")}
            <input id="acc-weekly-input" class="acc-thresh-input" type="number" min="0" max="50" value="${weeklyTh}" />
            <span>%</span>
          </div>
        </div>`
      : "";
    policyEl.innerHTML = `
      <div class="acc-policy-top">
        <label class="update-check-row" style="font-weight:600;color:var(--text-primary)">
          <input id="acc-auto-switch" type="checkbox" ${pool.auto_switch ? "checked" : ""} />
          <span>${meta.hasQuotaPct ? "多维额度 / 余额触达下限或限流时自动无缝切换" : "API / 中转余额触达下限或遇 402/429 限流时自动无缝切换"}</span>
        </label>
        <span class="acc-badge ready">在线 ${pool.signed_in_count || 0} / ${profiles.length}</span>
      </div>
      <div class="acc-thresh-grid">
        ${pctRowsHtml}
        <div class="acc-thresh-item">
          <span>API / 中转余额下限 <span class="muted-text">(${engine === "deepseek" ? "自动实时读取官方 /user/balance 与中转余额" : "API Key / Sub2API 余额可查询时生效"})</span></span>
          <div class="acc-thresh-ctrl">
            <span>${escapeHtml(curSym)}</span>
            <input id="acc-bal-input" class="acc-thresh-input" style="width:66px" type="number" min="0" max="10000" step="0.5" value="${balTh}" />
            <button id="acc-thresh-save" type="button" class="mini-btn">保存策略</button>
          </div>
        </div>
      </div>
      <div class="muted-text">任一维度触达下限或遇 429/402 限流即自动切换至余量最高的已登录账号并自动续跑当前任务；余量相同时优先使用 <strong>★ 主账号</strong>（随时支持手动切换）。</div>
    `;
    const savePolicy = async (autoSw, sVal, wVal, bVal, triggerBtn = null) => {
      const restore = setBtnLoading(triggerBtn, "保存中…");
      try {
        const res = await api(`/api/accounts/${engine}/policy`, {
          method: "POST",
          body: JSON.stringify({
            auto_switch: autoSw,
            short_threshold_pct: Math.max(0, Math.min(50, Math.round(Number(sVal)))),
            weekly_threshold_pct: Math.max(0, Math.min(50, Math.round(Number(wVal)))),
            api_balance_threshold: Math.max(0, Math.min(10000, Number(bVal))),
          }),
        });
        state.accountPools[engine] = res;
        renderAccountPoolSlot(engine);
        renderEngineCards();
        showToast(
          res.auto_switch
            ? (meta.hasQuotaPct
                ? `自动切换已开启（5h ≤ ${res.short_threshold_pct}% · 周 ≤ ${res.weekly_threshold_pct}% · 余额 ≤ ${curSym}${res.api_balance_threshold}）`
                : `自动切换已开启（余额 ≤ ${curSym}${res.api_balance_threshold} 或 402/429 自动切换）`)
            : "已关闭自动切换（仍可随时手动无缝切换）"
        );
      } catch (e) {
        showToast(`保存策略失败：${e.message || e}`, 4200);
      } finally {
        restore();
      }
    };
    const readInputs = () => [
      $("acc-auto-switch").checked,
      Number($("acc-short-input")?.value ?? shortTh),
      Number($("acc-weekly-input")?.value ?? weeklyTh),
      Number($("acc-bal-input")?.value ?? 1.0),
    ];
    $("acc-auto-switch").onchange = () => savePolicy(...readInputs(), $("acc-thresh-save"));
    policyEl.querySelectorAll("[data-short-th]").forEach((btn) => {
      btn.onclick = () => savePolicy($("acc-auto-switch").checked, Number(btn.dataset.shortTh), Number($("acc-weekly-input")?.value ?? weeklyTh), Number($("acc-bal-input")?.value ?? 1), $("acc-thresh-save"));
    });
    policyEl.querySelectorAll("[data-weekly-th]").forEach((btn) => {
      btn.onclick = () => savePolicy($("acc-auto-switch").checked, Number($("acc-short-input")?.value ?? shortTh), Number(btn.dataset.weeklyTh), Number($("acc-bal-input")?.value ?? 1), $("acc-thresh-save"));
    });
    $("acc-thresh-save").onclick = () => savePolicy(...readInputs(), $("acc-thresh-save"));
  }

  const isAgy = engine === "antigravity";

  slot.innerHTML = profiles.map((p) => {
    const pct = p.min_pct != null ? Number(p.min_pct) : null;
    const isShortLow = p.short_pct != null && Number(p.short_pct) <= shortTh;
    const isWeeklyLow = p.weekly_pct != null && Number(p.weekly_pct) <= weeklyTh;
    const isBalLow = p.balance != null && Number(p.balance) <= balTh;
    const fillCls = (isShortLow || isWeeklyLow) ? "low" : (pct != null && pct <= 25 ? "mid" : "");
    const statusBadge = p.active
      ? `<span class="acc-badge active">当前使用</span>`
      : p.in_cooldown
        ? `<span class="acc-badge warn">限流冷却 ${p.cooldown_remaining_s}s</span>`
        : p.signed_in
          ? `<span class="acc-badge ready">已登录待命</span>`
          : `<span class="acc-badge">未登录</span>`;
    const isAgyBackup = isAgy && !p.is_default;
    const authTagMap = {
      oauth: meta.oauthTag,
      wsl_oauth: "WSL2 独立隔离",
      api_key: "官方 API Key",
      gateway: "Sub2API / 中转",
    };
    const subParts = [];
    if (p.email) subParts.push(p.email);
    if (p.plan) subParts.push(p.plan);
    if (!subParts.length) {
      subParts.push(p.is_default ? meta.defaultEmptyHint : meta.backupEmptyHint);
    }
    const balBadge = p.balance != null
      ? `<span style="${isBalLow ? "color:#ef4444;font-weight:600" : ""}">余额 ${escapeHtml(p.balance_currency || curSym)}${Number(p.balance).toFixed(2)}</span>`
      : ((p.auth_type === "gateway" || (p.auth_type === "api_key" && isExtra)) && p.signed_in
          ? `<span class="muted-text">${p.auth_type === "gateway" ? "中转在线（余额接口未公开）" : "API 在线（遇 402/429 自动切换）"}</span>`
          : "");
    const quotaHtml = p.signed_in && (pct != null || (p.usage && p.usage.length) || balBadge)
      ? `
        <div class="acc-quota-bar-wrap">
          ${pct != null ? `<div class="acc-quota-track"><div class="acc-quota-fill ${fillCls}" style="width:${Math.max(2, Math.min(100, pct))}%"></div></div>` : ""}
          <div class="acc-quota-meta">
            ${p.short_pct != null ? `<span style="${isShortLow ? "color:#ef4444;font-weight:600" : ""}"><strong>5h 余 ${p.short_pct}%</strong></span>` : ""}
            ${p.weekly_pct != null ? `<span style="${isWeeklyLow ? "color:#ef4444;font-weight:600" : ""}"><strong>周余 ${p.weekly_pct}%</strong></span>` : ""}
            ${p.short_pct == null && p.weekly_pct == null && pct != null ? `<span><strong>余 ${pct}%</strong></span>` : ""}
            ${balBadge}
            ${_formatUsageSummary(engine, p)}
          </div>
        </div>
      `
      : "";
    const gwProto = p.gateway_protocol || meta.defaultProto || "openai";
    const apiProto = p.api_protocol || meta.defaultProto || "openai";
    const pendingWsl = isAgy ? state.wslPendingLogins[p.id] : null;
    const logoutWarn = p.auth_type === "wsl_oauth"
      ? "该槽位运行在独立 WSL 2 沙盒中，退出仅清除该槽位登录态，绝不影响 Windows 桌面版或其他槽位。"
      : (isAgy && p.is_default && p.auth_type === "oauth"
        ? "注意：该槽位与本机 Antigravity 桌面版共享 Windows 凭据，退出会同步登出桌面版！"
        : "退出后将清除该槽位已保存的登录态（不影响其他账号槽位）。");

    // Official OAuth button per engine
    let oauthBtnHtml = "";
    if (isAgy) {
      oauthBtnHtml = `<button type="button" class="mini-btn wsl-accent" data-acc-act="wsl-login" data-pid="${escapeHtml(p.id)}" title="在独立 WSL 2 Linux 沙盒中运行官方 agy 登录，永久常驻、绝不覆盖桌面端">🔒 独立登录 (WSL2)</button>`;
      if (p.is_default) {
        if (p.auth_type !== "oauth") {
          oauthBtnHtml += `<button type="button" class="mini-btn ghost" data-acc-act="follow-desktop" data-pid="${escapeHtml(p.id)}" title="直接切回读取本机 Windows Antigravity 桌面版已有登录态（不弹浏览器、不覆写桌面端）">跟随本机桌面端</button>`;
        } else if (!p.signed_in) {
          oauthBtnHtml += `<button type="button" class="mini-btn ghost" data-acc-act="login" data-pid="${escapeHtml(p.id)}" title="${cliFound ? "首次登录本机 Windows Antigravity 官方账号" : "一键安装官方 CLI 并登录"}">${cliFound ? "本机 Google 登录" : "⚡ 安装 CLI 并登录"}</button>`;
        }
      }
    } else if (meta.hasOauth) {
      const btnText = cliFound ? meta.oauthBtn : `⚡ 安装 CLI 并${meta.oauthBtn}`;
      const btnTip = cliFound
        ? (p.is_default
            ? `启动 ${meta.oauthTag} 浏览器 OAuth 登录`
            : `在独立隔离目录启动 ${meta.oauthTag} 登录（绝不影响主号）`)
        : `未检测到本机 CLI，点击一键安装（实时显示大小与进度）并拉起 ${meta.oauthTag} 登录`;
      oauthBtnHtml = `<button type="button" class="mini-btn ${!p.signed_in ? "wsl-accent" : "ghost"}" data-acc-act="login" data-pid="${escapeHtml(p.id)}" title="${escapeHtml(btnTip)}">${escapeHtml(btnText)}</button>`;
    }

    const apiKeyBoxHtml = (!isAgy || isAgyBackup)
      ? (isExtra
          ? `
            <div class="acc-gw-box hidden" data-key-box="${escapeHtml(p.id)}">
              <div class="acc-gw-row">
                <input class="auth-input" type="text" value="${escapeHtml(p.api_base_url || meta.defaultBase || "")}" data-api-base="${escapeHtml(p.id)}" placeholder="官方 API 地址（如 ${escapeHtml(meta.defaultBase || "https://...")}）" />
              </div>
              <div class="acc-gw-row">
                <input class="auth-input" type="password" data-key-input="${escapeHtml(p.id)}" placeholder="${p.has_api_key ? "留空保持原密钥，或粘贴新 API Key" : escapeHtml(meta.apiPlaceholder)}" />
              </div>
              <div class="acc-gw-row">
                <input class="auth-input" type="text" value="${escapeHtml(p.api_model || "")}" data-api-model="${escapeHtml(p.id)}" placeholder="${engine === "doubao" ? "模型或推理接入点 ID（如 ep-... 或 doubao-seed-2.1-pro）" : "默认模型 ID（留空自动同步接口最新模型）"}" />
                <select class="header-select" data-api-proto="${escapeHtml(p.id)}" title="API 协议">
                  <option value="openai" ${apiProto === "openai" ? "selected" : ""}>OpenAI 兼容</option>
                  <option value="anthropic" ${apiProto === "anthropic" ? "selected" : ""}>Anthropic 协议</option>
                </select>
              </div>
              <div class="acc-gw-row">
                <button type="button" class="mini-btn ghost" data-acc-act="test-key" data-pid="${escapeHtml(p.id)}">测试连接</button>
                <button type="button" class="mini-btn" data-acc-act="save-key" data-pid="${escapeHtml(p.id)}">保存并上线</button>
              </div>
            </div>`
          : `
            <div class="acc-inline-row hidden" data-key-box="${escapeHtml(p.id)}">
              <input class="auth-input" type="password" data-key-input="${escapeHtml(p.id)}" placeholder="${escapeHtml(meta.apiPlaceholder)}" />
              <button type="button" class="mini-btn" data-acc-act="save-key" data-pid="${escapeHtml(p.id)}">绑定 Key</button>
            </div>`)
      : "";

    return `
      <div class="acc-card ${p.active ? "active" : ""}" data-prof-id="${escapeHtml(p.id)}">
        <div class="acc-card-head">
          <div class="acc-card-title">
            <span>${escapeHtml(p.label)}</span>
            ${p.is_primary ? `<span class="acc-badge primary" title="已置顶 · 额度相同时优先使用主账号">★ 主账号</span>` : ""}
            ${p.signed_in && authTagMap[p.auth_type] ? `<span class="acc-badge">${escapeHtml(authTagMap[p.auth_type])}</span>` : ""}
          </div>
          ${statusBadge}
        </div>
        <div class="acc-card-sub">${escapeHtml(subParts.join(" · "))}</div>
        ${quotaHtml}
        <div class="acc-card-actions">
          ${!p.active && p.signed_in ? `<button type="button" class="mini-btn" data-acc-act="switch" data-pid="${escapeHtml(p.id)}">⚡ 立即无缝切换</button>` : ""}
          ${!p.is_primary ? `<button type="button" class="mini-btn ghost" data-acc-act="set-primary" data-pid="${escapeHtml(p.id)}" title="设为主账号并自动置顶（余量相同时优先使用）">★ 设为主账号</button>` : ""}
          ${oauthBtnHtml}
          ${(!isAgy || isAgyBackup) ? `<button type="button" class="mini-btn ${(!meta.hasOauth && !p.signed_in) ? "wsl-accent" : "ghost"}" data-acc-act="toggle-key" data-pid="${escapeHtml(p.id)}">API Key</button>` : ""}
          <button type="button" class="mini-btn ghost" data-acc-act="toggle-gw" data-pid="${escapeHtml(p.id)}">Sub2API / 中转</button>
          <button type="button" class="mini-btn ghost" data-acc-act="toggle-rename" data-pid="${escapeHtml(p.id)}">改名</button>
          ${p.signed_in ? `<button type="button" class="mini-btn ghost" data-acc-act="confirm-logout" data-pid="${escapeHtml(p.id)}">退出</button>` : ""}
          ${!p.is_default ? `<button type="button" class="mini-btn ghost" data-acc-act="confirm-delete" data-pid="${escapeHtml(p.id)}">删除</button>` : ""}
        </div>
        ${isAgy ? `
        <div class="acc-wsl-login-box ${pendingWsl ? "" : "hidden"}" data-wsl-login-box="${escapeHtml(p.id)}">
          <div class="muted-text" style="color:var(--text-primary)">🔒 已在浏览器打开官方 Google 授权页。完成授权后，请将页面给出的<strong>授权码</strong>（或完整回调链接）粘贴至下方：</div>
          <div class="acc-inline-row">
            <input class="auth-input" type="text" data-wsl-code="${escapeHtml(p.id)}" placeholder="粘贴 Google 授权码或回调链接 (https://antigravity.google/oauth-callback?...)" />
            <button type="button" class="mini-btn" data-acc-act="wsl-submit" data-pid="${escapeHtml(p.id)}">确认完成登录</button>
          </div>
          <div class="acc-wsl-loading-hint hidden" data-wsl-loading="${escapeHtml(p.id)}">
            <span class="btn-spinner"></span>
            <span>正在向 Google 校验授权码、写入独立密钥环并同步额度，请稍候…</span>
          </div>
          <div class="acc-gw-row">
            <button type="button" class="mini-btn ghost" data-acc-act="wsl-reopen" data-pid="${escapeHtml(p.id)}">重新打开授权页</button>
            <button type="button" class="mini-btn ghost" data-acc-act="wsl-cancel" data-pid="${escapeHtml(p.id)}">取消</button>
          </div>
        </div>` : ""}
        <div class="acc-confirm-box hidden" data-confirm-logout-box="${escapeHtml(p.id)}">
          <div class="acc-confirm-text">⚠️ 确认退出账号「<strong>${escapeHtml(p.label)}</strong>」？${logoutWarn}</div>
          <div class="acc-confirm-btns">
            <button type="button" class="mini-btn ghost" data-acc-act="cancel-confirm" data-pid="${escapeHtml(p.id)}">取消</button>
            <button type="button" class="mini-btn danger-outline" data-acc-act="logout" data-pid="${escapeHtml(p.id)}">确认退出</button>
          </div>
        </div>
        ${!p.is_default ? `
        <div class="acc-confirm-box hidden" data-confirm-delete-box="${escapeHtml(p.id)}">
          <div class="acc-confirm-text">⚠️ 确认永久删除槽位「<strong>${escapeHtml(p.label)}</strong>」？该槽位的独立隔离目录与保存的密钥将被彻底清除且无法恢复。</div>
          <div class="acc-confirm-btns">
            <button type="button" class="mini-btn ghost" data-acc-act="cancel-confirm" data-pid="${escapeHtml(p.id)}">取消</button>
            <button type="button" class="mini-btn danger-outline" data-acc-act="delete" data-pid="${escapeHtml(p.id)}">确认删除</button>
          </div>
        </div>` : ""}
        <div class="acc-inline-row hidden" data-rename-box="${escapeHtml(p.id)}">
          <input class="auth-input" type="text" value="${escapeHtml(p.label)}" data-rename-input="${escapeHtml(p.id)}" placeholder="输入账号备注名" />
          <button type="button" class="mini-btn" data-acc-act="save-rename" data-pid="${escapeHtml(p.id)}">保存</button>
        </div>
        ${apiKeyBoxHtml}
        <div class="acc-gw-box hidden" data-gw-box="${escapeHtml(p.id)}">
          <div class="acc-gw-row">
            <input class="auth-input" type="text" value="${escapeHtml(p.gateway_base_url || "")}" data-gw-base="${escapeHtml(p.id)}" placeholder="Sub2API / 中转 Base URL（如 http://你的地址/v1）" />
          </div>
          <div class="acc-gw-row">
            <input class="auth-input" type="password" data-gw-key="${escapeHtml(p.id)}" placeholder="${p.auth_type === "gateway" ? "留空保持原密钥，或粘贴新 API Key" : "粘贴 Sub2API / 中转 API Key"}" />
          </div>
          <div class="acc-gw-row">
            <select class="header-select" data-gw-proto="${escapeHtml(p.id)}" title="中转接口协议">
              <option value="openai" ${gwProto === "openai" ? "selected" : ""}>OpenAI 兼容 (/v1/chat/completions)</option>
              <option value="gemini" ${gwProto === "gemini" ? "selected" : ""}>Gemini 原生 (/v1beta)</option>
              <option value="anthropic" ${gwProto === "anthropic" ? "selected" : ""}>Anthropic 协议 (/v1/messages)</option>
            </select>
            <input class="auth-input" type="text" value="${escapeHtml(p.gateway_model || "")}" data-gw-model="${escapeHtml(p.id)}" placeholder="覆盖模型 ID（留空则沿用当前所选模型）" />
          </div>
          <div class="acc-gw-row">
            <button type="button" class="mini-btn ghost" data-acc-act="test-gw" data-pid="${escapeHtml(p.id)}">测试连通</button>
            <button type="button" class="mini-btn" data-acc-act="save-gw" data-pid="${escapeHtml(p.id)}">保存中转配置</button>
          </div>
        </div>
      </div>
    `;
  }).join("");

  slot.querySelectorAll("[data-acc-act]").forEach((btn) => {
    btn.onclick = async () => {
      const act = btn.dataset.accAct;
      const pid = btn.dataset.pid;
      const panelAttrs = [
        "data-rename-box",
        "data-key-box",
        "data-gw-box",
        "data-confirm-logout-box",
        "data-confirm-delete-box",
      ];
      if (act === "cancel-confirm") {
        for (const attr of panelAttrs) slot.querySelector(`[${attr}="${pid}"]`)?.classList.add("hidden");
        return;
      }
      if (
        act === "toggle-rename" ||
        act === "toggle-key" ||
        act === "toggle-gw" ||
        act === "confirm-logout" ||
        act === "confirm-delete"
      ) {
        const attrMap = {
          "toggle-rename": "data-rename-box",
          "toggle-key": "data-key-box",
          "toggle-gw": "data-gw-box",
          "confirm-logout": "data-confirm-logout-box",
          "confirm-delete": "data-confirm-delete-box",
        };
        const targetAttr = attrMap[act];
        const box = slot.querySelector(`[${targetAttr}="${pid}"]`);
        for (const attr of panelAttrs) {
          if (attr !== targetAttr) slot.querySelector(`[${attr}="${pid}"]`)?.classList.add("hidden");
        }
        if (box) {
          box.classList.toggle("hidden");
          if (!box.classList.contains("hidden")) {
            scrollIntoModalView(box);
            box.querySelector("input[type='password'], input")?.focus();
          }
        }
        return;
      }
      const loadingLabels = {
        switch: "切换中…",
        "set-primary": "设为主账号…",
        "follow-desktop": "切回桌面端…",
        login: "启动登录中…",
        "wsl-login": "启动授权中…",
        "wsl-reopen": "打开授权页…",
        "wsl-cancel": "取消中…",
        "wsl-submit": "校验登录中…",
        "test-key": "测试中…",
        "test-gw": "测速中…",
        "save-gw": "保存中…",
        "save-key": "保存中…",
        "save-rename": "保存中…",
        logout: "退出中…",
        delete: "删除中…",
      };
      const restoreBtn = loadingLabels[act] ? setBtnLoading(btn, loadingLabels[act]) : (() => { btn.disabled = true; return () => { btn.disabled = false; }; })();
      try {
        if (act === "switch") {
          showToast("正在无缝切换账号并同步状态…");
          const res = await api(`/api/accounts/${engine}/profiles/${pid}/switch`, { method: "POST" });
          if (res.pool) state.accountPools[engine] = res.pool;
          renderAccountPoolSlot(engine);
          loadEngines(true);
        } else if (act === "set-primary") {
          const poolRes = await api(`/api/accounts/${engine}/profiles/${pid}/primary`, { method: "POST" });
          state.accountPools[engine] = poolRes;
          renderAccountPoolSlot(engine);
          renderEngineCards();
          scrollIntoModalView($("acc-pool-slot")?.firstElementChild || $("acc-pool-slot"));
          showToast("已设为主账号并置顶显示（余量相同时优先使用）");
        } else if (act === "wsl-login") {
          let wst = state.wslStatus;
          if (!wst || !wst.sandbox_ready) {
            wst = await api("/api/wsl/status?force=true");
            state.wslStatus = wst;
            renderWslSandboxBanner();
          }
          if (!wst.wsl_available) {
            showToast("本机尚未启用 WSL 2，请先点击上方「一键启用 WSL 2」并在系统提示后重启电脑", 4500);
            scrollIntoModalView($("acc-wsl-slot"));
            return;
          }
          if (!wst.sandbox_ready) {
            if (!wst.init?.running) {
              state.wslStatus = await api("/api/wsl/init", { method: "POST" });
              renderWslSandboxBanner();
            }
            showToast("正在自动初始化 WSL 2 隔离沙盒，待上方进度条达到 100% 后再次点击「独立登录 (WSL2)」即可", 4800);
            scrollIntoModalView($("acc-wsl-slot"));
            return;
          }
          const res = await api(`/api/accounts/antigravity/profiles/${pid}/wsl-login/start`, { method: "POST" });
          state.wslPendingLogins[pid] = { auth_url: res.auth_url };
          const modalBody = $("modal-body");
          const savedScroll = modalBody ? modalBody.scrollTop : 0;
          renderAccountPoolSlot(engine);
          if (modalBody) modalBody.scrollTop = savedScroll;
          const wslBox = slot.querySelector(`[data-wsl-login-box="${pid}"]`);
          scrollIntoModalView(wslBox);
          slot.querySelector(`[data-wsl-code="${pid}"]`)?.focus();
          showToast(res.message || "请在浏览器授权后将授权码粘贴到卡片输入框", 5000);
        } else if (act === "wsl-reopen") {
          const pend = state.wslPendingLogins[pid];
          if (pend?.auth_url) {
            await api(`/api/accounts/antigravity/profiles/${pid}/wsl-login/reopen`, { method: "POST" });
            showToast("已在系统浏览器中重新打开 Google 官方授权页");
          } else {
            showToast("请重新点击「🔒 独立登录 (WSL2)」获取新授权链接");
          }
        } else if (act === "wsl-cancel") {
          delete state.wslPendingLogins[pid];
          await api(`/api/accounts/antigravity/profiles/${pid}/wsl-login/cancel`, { method: "POST" }).catch(() => {});
          renderAccountPoolSlot(engine);
        } else if (act === "wsl-submit") {
          const wslBox = slot.querySelector(`[data-wsl-login-box="${pid}"]`);
          const inp = slot.querySelector(`[data-wsl-code="${pid}"]`);
          const hintEl = slot.querySelector(`[data-wsl-loading="${pid}"]`);
          const code = (inp?.value || "").trim();
          if (!code) {
            showToast("请先粘贴浏览器回调页的授权码或完整回调 URL");
            inp?.focus();
            return;
          }
          if (inp) inp.disabled = true;
          wslBox?.querySelectorAll("button").forEach((b) => { b.disabled = true; });
          hintEl?.classList.remove("hidden");
          scrollIntoModalView(hintEl || wslBox);
          try {
            const res = await api(`/api/accounts/antigravity/profiles/${pid}/wsl-login/submit`, {
              method: "POST",
              body: JSON.stringify({ code }),
            });
            delete state.wslPendingLogins[pid];
            if (res.pool) state.accountPools[engine] = res.pool;
            renderAccountPoolSlot(engine);
            renderEngineCards();
            showToast(`✅ WSL 2 独立账号${res.email ? `（${res.email}）` : ""}登录成功并已永久保存！`, 4200);
            loadEngines(true);
            return;
          } catch (subErr) {
            if (inp) inp.disabled = false;
            wslBox?.querySelectorAll("button").forEach((b) => { b.disabled = false; });
            hintEl?.classList.add("hidden");
            throw subErr;
          }
        } else if (act === "follow-desktop") {
          const res = await api(`/api/accounts/antigravity/profiles/${pid}/login`, {
            method: "POST",
            body: JSON.stringify({ mode: "follow_desktop" }),
          });
          if (res.pool) state.accountPools[engine] = res.pool;
          renderAccountPoolSlot(engine);
          renderEngineCards();
          loadEngines(true);
          showToast(
            res.signed_in
              ? `已切回跟随本机桌面端${res.email ? `（${res.email}）` : ""}`
              : "已切回跟随本机桌面端（当前本机桌面端尚未登录，可点击「本机 Google 登录」）"
          );
        } else if (act === "login") {
          // If the official CLI isn't installed yet on this PC, automatically run the live-progress CLI installer + login!
          if (meta.hasCli && !cliFound) {
            await triggerCliInstall(engine, { autoLogin: true, profileId: pid });
            return;
          }
          const res = await api(`/api/accounts/${engine}/profiles/${pid}/login`, {
            method: "POST",
            body: JSON.stringify({ mode: "oauth" }),
          });
          showToast(res.message || "已启动官方网页授权，完成后自动刷新状态", 4500);
        } else if (act === "test-key") {
          const key = (slot.querySelector(`[data-key-input="${pid}"]`)?.value || "").trim();
          const base = (slot.querySelector(`[data-api-base="${pid}"]`)?.value || "").trim();
          const model = (slot.querySelector(`[data-api-model="${pid}"]`)?.value || "").trim();
          const proto = slot.querySelector(`[data-api-proto="${pid}"]`)?.value || meta.defaultProto;
          const res = await api(`/api/accounts/${engine}/profiles/${pid}/test-gateway`, {
            method: "POST",
            body: JSON.stringify({ mode: "api_key", base_url: base, api_key: key, protocol: proto, model }),
          });
          showToast((res.ok ? "✅ " : "⚠️ ") + (res.detail || (res.ok ? "连接成功" : "连接失败")), 4200);
        } else if (act === "save-key") {
          const inp = slot.querySelector(`[data-key-input="${pid}"]`);
          const k = (inp?.value || "").trim();
          const profObj = profiles.find((x) => x.id === pid);
          if (!k && !(isExtra && profObj?.has_api_key)) {
            showToast("请先输入有效的 API Key");
            inp?.focus();
            return;
          }
          const payload = { mode: "api_key", api_key: k };
          if (isExtra) {
            payload.base_url = (slot.querySelector(`[data-api-base="${pid}"]`)?.value || "").trim();
            payload.model = (slot.querySelector(`[data-api-model="${pid}"]`)?.value || "").trim();
            payload.protocol = slot.querySelector(`[data-api-proto="${pid}"]`)?.value || meta.defaultProto;
          }
          const res = await api(`/api/accounts/${engine}/profiles/${pid}/login`, {
            method: "POST",
            body: JSON.stringify(payload),
          });
          if (res.pool) state.accountPools[engine] = res.pool;
          renderAccountPoolSlot(engine);
          renderEngineCards();
          loadEngines(true);
          showToast("已保存 API Key 并加入多账号切换池");
        } else if (act === "test-gw") {
          const base = (slot.querySelector(`[data-gw-base="${pid}"]`)?.value || "").trim();
          const key = (slot.querySelector(`[data-gw-key="${pid}"]`)?.value || "").trim();
          const proto = slot.querySelector(`[data-gw-proto="${pid}"]`)?.value || "openai";
          const res = await api(`/api/accounts/${engine}/profiles/${pid}/test-gateway`, {
            method: "POST",
            body: JSON.stringify({ mode: "gateway", base_url: base, api_key: key, protocol: proto }),
          });
          showToast((res.ok ? "✅ " : "⚠️ ") + (res.detail || (res.ok ? "网关连通正常" : "连通失败")), 4000);
        } else if (act === "save-gw") {
          const base = (slot.querySelector(`[data-gw-base="${pid}"]`)?.value || "").trim();
          const key = (slot.querySelector(`[data-gw-key="${pid}"]`)?.value || "").trim();
          const proto = slot.querySelector(`[data-gw-proto="${pid}"]`)?.value || "openai";
          const model = (slot.querySelector(`[data-gw-model="${pid}"]`)?.value || "").trim();
          const profObj = profiles.find((x) => x.id === pid);
          if (!base || (!key && profObj?.auth_type !== "gateway")) {
            showToast("请填写中转网关地址与 API Key", 3500);
            return;
          }
          const res = await api(`/api/accounts/${engine}/profiles/${pid}/login`, {
            method: "POST",
            body: JSON.stringify({ mode: "gateway", base_url: base, api_key: key, protocol: proto, model }),
          });
          if (res.pool) state.accountPools[engine] = res.pool;
          renderAccountPoolSlot(engine);
          renderEngineCards();
          loadEngines(true);
          showToast("已接入 Sub2API / 中转网关并加入自动切换池");
        } else if (act === "save-rename") {
          const inp = slot.querySelector(`[data-rename-input="${pid}"]`);
          const lbl = (inp?.value || "").trim();
          if (!lbl) return;
          const poolRes = await api(`/api/accounts/${engine}/profiles/${pid}`, {
            method: "PATCH",
            body: JSON.stringify({ label: lbl }),
          });
          state.accountPools[engine] = poolRes;
          renderAccountPoolSlot(engine);
          renderEngineCards();
        } else if (act === "logout") {
          const poolRes = await api(`/api/accounts/${engine}/profiles/${pid}/logout`, { method: "POST" });
          state.accountPools[engine] = poolRes;
          renderAccountPoolSlot(engine);
          loadEngines(true);
          showToast("已退出该账号登录态");
        } else if (act === "delete") {
          delete state.wslPendingLogins[pid];
          const poolRes = await api(`/api/accounts/${engine}/profiles/${pid}`, { method: "DELETE" });
          state.accountPools[engine] = poolRes;
          renderAccountPoolSlot(engine);
          loadEngines(true);
          showToast("已删除该账号隔离配置");
        }
      } catch (e) {
        showToast(`操作失败：${e.message || e}`, 4500);
      } finally {
        restoreBtn();
      }
    };
  });

  // Enter-key shortcuts on inline inputs (WSL OAuth code / rename / API Key)
  slot.querySelectorAll("[data-wsl-code]").forEach((inp) => {
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        slot.querySelector(`[data-acc-act="wsl-submit"][data-pid="${inp.dataset.wslCode}"]`)?.click();
      }
    });
  });
  slot.querySelectorAll("[data-rename-input]").forEach((inp) => {
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        slot.querySelector(`[data-acc-act="save-rename"][data-pid="${inp.dataset.renameInput}"]`)?.click();
      }
    });
  });
  slot.querySelectorAll("[data-key-input]").forEach((inp) => {
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        slot.querySelector(`[data-acc-act="save-key"][data-pid="${inp.dataset.keyInput}"]`)?.click();
      }
    });
  });
}

async function openEngineModal(engine) {
  const meta = ENGINE_POOL_META[engine];
  if (!meta) return;
  state.engineModalOpen = engine;
  const isAgy = engine === "antigravity";
  const isCodex = engine === "codex";
  const isBuiltin = isAgy || isCodex;
  const info = state.engines[engine] || {};
  const modelCount = (info.models || []).length;
  const statusStr = info.ready ? "在线" : (isBuiltin ? "离线" : "未接入");
  const extraHead = isCodex ? ` · Provider <code>${escapeHtml(info.provider || "-")}</code>` : (info.default_model && !isBuiltin ? ` · 当前模型 <code>${escapeHtml(info.default_model)}</code>` : "");
  const summaryLine = `运行状态：<strong>${statusStr}</strong>${extraHead} · 共 ${modelCount} 个模型<div class="muted-text" style="margin-top:4px;line-height:1.5">${meta.isolationSummary}</div>`;

  const showWsl = Boolean(meta.hasWsl && state.platform?.supports_wsl !== false);
  openModal(meta.title, `
    <div class="auth-panel">
      <div>${summaryLine}</div>
    </div>
    ${meta.hasCli ? `<div id="acc-cli-slot" class="acc-cli-card"></div>` : ""}
    ${showWsl ? `<div id="acc-wsl-slot" class="acc-wsl-card"></div>` : ""}
    <div id="acc-policy-slot" class="acc-policy-card"></div>
    <div id="acc-pool-slot" class="acc-pool-list"></div>
    <div class="acc-add-bar">
      <input id="acc-new-label" class="auth-input" type="text" placeholder="${escapeHtml(meta.addPlaceholder)}" />
      <button id="acc-btn-add" type="button" class="mini-btn">+ 添加新辅号</button>
    </div>
    <div class="auth-row" style="justify-content:space-between;flex-wrap:wrap">
      <div class="auth-row">
        <button id="acc-btn-refresh-all" type="button" class="mini-btn ghost">刷新全部账号额度</button>
        ${isCodex ? `<button id="m-codex-sub2api" type="button" class="mini-btn ghost">切换至 Sub2API</button>` : ""}
        ${!meta.hasOauth ? `<button id="m-open-portal" type="button" class="mini-btn ghost">打开官方控制台获取 Key</button>` : ""}
      </div>
      <div class="auth-row">
        ${isBuiltin ? `<button id="m-eng-restart" type="button" class="mini-btn ghost">重启引擎</button>` : ""}
      </div>
    </div>
  `, { engineSheet: true });

  if (meta.hasCli) {
    renderCliInstallerBanner(engine);
  }
  if (showWsl) {
    renderWslSandboxBanner();
    api("/api/wsl/status")
      .then((st) => {
        state.wslStatus = st;
        if (state.engineModalOpen === "antigravity") renderWslSandboxBanner();
      })
      .catch(() => {});
  }

  if (state.accountPools[engine]) {
    renderAccountPoolSlot(engine);
  } else {
    try {
      state.accountPools[engine] = await api(`/api/accounts/${engine}`);
    } catch {}
    if (state.engineModalOpen === engine) renderAccountPoolSlot(engine);
  }

  $("acc-btn-add").onclick = async () => {
    const btn = $("acc-btn-add");
    const label = ($("acc-new-label").value || "").trim();
    const restore = setBtnLoading(btn, "添加中…");
    try {
      const res = await api(`/api/accounts/${engine}/profiles`, {
        method: "POST",
        body: JSON.stringify({ label, start_login: false }),
      });
      $("acc-new-label").value = "";
      if (res.pool) state.accountPools[engine] = res.pool;
      renderAccountPoolSlot(engine);
      renderEngineCards();
      const newCard = $("acc-pool-slot")?.querySelector(`[data-prof-id="${res.profile_id}"]`);
      scrollIntoModalView(newCard);
      const addHint = isAgy
        ? "已添加新辅号槽位，推荐点击卡片上的「🔒 独立登录 (WSL2)」零干扰常驻登录（也支持 API Key / 中转）"
        : meta.hasOauth
          ? `已添加新辅号槽位，请在卡片中任选「${meta.oauthBtn}」「API Key」或「Sub2API / 中转」完成接入`
          : "已添加新辅号槽位，请点击卡片上的「API Key」或「Sub2API / 中转」填入备用密钥";
      showToast(addHint, 4200);
    } catch (e) {
      showToast(`添加账号失败：${e.message || e}`, 4000);
    } finally {
      restore();
    }
  };
  $("acc-new-label").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      $("acc-btn-add")?.click();
    }
  });
  $("acc-btn-refresh-all").onclick = async () => {
    const btn = $("acc-btn-refresh-all");
    const restore = setBtnLoading(btn, "检测额度中…");
    try {
      const pool = await api(`/api/accounts/${engine}/refresh`, { method: "POST" });
      state.accountPools[engine] = pool;
      renderAccountPoolSlot(engine);
      await loadEngines(true);
      showToast("已刷新全部账号的登录态与剩余额度 / 余额");
    } catch (e) {
      showToast(`刷新失败：${e.message || e}`, 4000);
    } finally {
      restore();
    }
  };
  if (isCodex && $("m-codex-sub2api")) {
    $("m-codex-sub2api").onclick = async () => {
      const btn = $("m-codex-sub2api");
      const restore = setBtnLoading(btn, "切换 Sub2API 中…");
      try {
        await api("/api/engines/codex/auth", { method: "POST", body: JSON.stringify({ action: "switch_provider", provider_id: "sub2api" }) });
        await loadEngines(true);
        renderAccountPoolSlot("codex");
        showToast("已切换当前 Codex 账号至 Sub2API");
      } catch (e) {
        showToast(`切换 Sub2API 失败：${e.message || e}`, 4200);
      } finally {
        restore();
      }
    };
  }
  if ($("m-open-portal")) {
    $("m-open-portal").onclick = async () => {
      const btn = $("m-open-portal");
      const restore = setBtnLoading(btn, "打开中…");
      try {
        const r = await api(`/api/engines/${engine}/auth`, { method: "POST", body: JSON.stringify({ action: "native_login" }) });
        showToast(r.message || "已在浏览器打开官方控制台");
      } catch (e) {
        showToast(e.message || "打开失败");
      } finally {
        restore();
      }
    };
  }
  if (isBuiltin && $("m-eng-restart")) {
    $("m-eng-restart").onclick = async () => {
      const btn = $("m-eng-restart");
      const restore = setBtnLoading(btn, "重启中…");
      try {
        await api(`/api/engines/${engine}/auth`, { method: "POST", body: JSON.stringify({ action: "restart" }) });
        await loadEngines(true);
        renderAccountPoolSlot(engine);
        showToast("引擎已重启");
      } catch (e) {
        showToast(`重启引擎失败：${e.message || e}`, 4200);
      } finally {
        restore();
      }
    };
  }
}

// ---------- Composer Voice-to-Text (Pure 16kHz WAV -> Google STT) ----------

async function toggleComposerVoice() {
  const btn = $("btn-voice");
  if (state.wavRec) {
    const rec = state.wavRec;
    state.wavRec = null;
    btn.classList.remove("recording");
    rec.proc.disconnect();
    rec.src.disconnect();
    rec.stream.getTracks().forEach((t) => t.stop());
    const wav = downsampleAndEncodeWav(rec.chunks, rec.ctx.sampleRate, 16000);
    rec.ctx.close().catch(() => {});
    showToast("正在识别语音…", 2000);
    try {
      const fd = new FormData();
      fd.append("file", wav, "voice.wav");
      const res = await api("/api/voice/transcribe", { method: "POST", body: fd });
      if (res.text) {
        const inp = $("composer-input");
        inp.value = (inp.value ? inp.value + " " : "") + res.text;
        autoGrowInput();
        inp.focus();
      } else {
        showToast("未检测到清晰人声，请再试一次");
      }
    } catch (err) {
      showToast("语音识别失败：" + err.message);
    }
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const src = ctx.createMediaStreamSource(stream);
    const proc = ctx.createScriptProcessor(4096, 1, 1);
    const chunks = [];
    proc.onaudioprocess = (e) => { chunks.push(new Float32Array(e.inputBuffer.getChannelData(0))); };
    src.connect(proc);
    proc.connect(ctx.destination);
    state.wavRec = { stream, ctx, src, proc, chunks };
    btn.classList.add("recording");
    showToast("正在聆听… 再次点击麦克风结束并转写", 2200);
  } catch (err) {
    showToast("无法访问麦克风：" + err.message);
  }
}

// ---------- Dynamic N-Party Live Voice Call (adapts automatically to current room's exact member count!) ----------

function formatLiveTitle(members) {
  const total = 1 + members.length;
  const cn = { 2: "双人", 3: "三方", 4: "四方", 5: "五方", 6: "六方" };
  const label = cn[total] || `${total} 人`;
  if (members.length === 1) {
    return `星屿 Live · 与 ${agentMeta(members[0]).name} ${label}通话中`;
  }
  return `星屿 Live · ${label}实时通话中（${members.length} 位伙伴）`;
}

function renderLiveOrbs() {
  const container = $("live-orbs");
  if (!container) return;
  const mems = state.activeRoom?.members || ["codex", "antigravity"];
  const rt = state.voiceConfig.realtime || {};
  const neural = state.voiceConfig.neural_voices || [];
  const L = state.live;

  const userHtml = `
    <div class="live-orb" id="orb-user">
      <div class="orb-ring user">
        <svg class="svg-16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg>
      </div>
      <div class="orb-label">你</div>
      <div class="orb-sub" id="orb-user-sub">${L.muted ? "已静音" : (L.mode === "vad" ? "自动聆听中" : "点击开始说话")}</div>
    </div>`;

  const agentHtml = mems.map((id) => {
    const am = agentMeta(id);
    const useNative = (id === "codex" && rt.openai_ready) || (id === "antigravity" && rt.gemini_ready);
    const opts = useNative
      ? (id === "codex" ? (rt.openai_voices || []) : (rt.gemini_voices || []))
      : neural;
    const curVoice = useNative
      ? (id === "codex" ? state.selectedVoices.native_codex : state.selectedVoices.native_antigravity)
      : (state.selectedVoices[id] || state.voiceConfig.default_voices?.[id] || "zh-CN-XiaoxiaoNeural");
    return `
      <div class="live-orb" id="orb-${id}">
        <div class="orb-ring ${am.cls}">${am.icon}</div>
        <div class="orb-label">${escapeHtml(am.name)}</div>
        <div class="orb-sub" id="orb-${id}-sub">待命</div>
        <select class="voice-select" data-live-voice="${id}" title="选择 ${escapeHtml(am.name)} 通话音色">
          ${opts.map((v) => `<option value="${escapeHtml(v.id)}" ${v.id === curVoice ? "selected" : ""}>${escapeHtml(v.label)}</option>`).join("")}
        </select>
      </div>`;
  }).join("");

  container.innerHTML = userHtml + agentHtml;
  container.querySelectorAll("[data-live-voice]").forEach((sel) => {
    sel.onchange = (e) => {
      const id = sel.dataset.liveVoice;
      const useNative = (id === "codex" && rt.openai_ready) || (id === "antigravity" && rt.gemini_ready);
      if (useNative) {
        const key = id === "codex" ? "native_codex" : "native_antigravity";
        state.selectedVoices[key] = e.target.value;
        try { localStorage.setItem(id === "codex" ? "aether_nvoice_codex" : "aether_nvoice_agy", e.target.value); } catch {}
      } else {
        state.selectedVoices[id] = e.target.value;
        try { localStorage.setItem(`aether_voice_${id}`, e.target.value); } catch {}
      }
      showToast(`${agentMeta(id).name} 通话音色已切换`);
    };
  });

  const badge = $("live-transport-badge");
  if (badge) {
    const anyNative = (mems.includes("codex") && rt.openai_ready) || (mems.includes("antigravity") && rt.gemini_ready);
    badge.textContent = anyNative ? "原生音频直连" : "极速低延迟语音";
  }
}

function populateLiveVoiceSelectors() {
  renderLiveOrbs();
}

function openLiveSettingsModal() {
  const rt = state.voiceConfig.realtime || {};
  openModal("原生 Audio-to-Audio 实时语音设置", `
    <div class="muted-text" style="color:var(--text-secondary)">
      说明：当前 Sub2API 仅开放文本流接口，未开放 <code>/v1/realtime</code> 原生音频口。如你拥有 Gemini API Key（AI Studio 可免费获取）或 OpenAI Realtime API Key，填入后即可一键解锁 <strong>~300ms 真·音频进/音频出实时直连</strong>；未填时默认使用低延迟极速流式语音（已自动关闭深度思考等待并支持 8 种独立音色）。
    </div>
    <div class="auth-panel">
      <div><strong>Gemini Live 原生语音（Antigravity）</strong> · ${rt.gemini_ready ? "已配置" : "未配置"}</div>
      <input id="lv-gem-key" class="field-input" type="password" placeholder="粘贴 Gemini API Key (AIza...)，留空保持不变" />
    </div>
    <div class="auth-panel">
      <div><strong>OpenAI Realtime 原生语音（Codex）</strong> · ${rt.openai_ready ? "已配置" : "未配置"}</div>
      <input id="lv-oai-url" class="field-input" type="text" value="${escapeHtml(rt.openai_ws_url || "wss://api.openai.com/v1/realtime?model=gpt-realtime")}" placeholder="Realtime WebSocket URL" />
      <input id="lv-oai-key" class="field-input" type="password" placeholder="粘贴 OpenAI / Realtime 网关 Key (sk-...)，留空保持不变" />
    </div>
    <div class="modal-footer">
      <button id="lv-cancel" class="mini-btn ghost">关闭</button>
      <button id="lv-save" class="mini-btn">保存实时配置</button>
    </div>
  `);
  $("lv-cancel").onclick = closeModal;
  $("lv-save").onclick = async () => {
    const restore = setBtnLoading($("lv-save"), "保存中…");
    try {
      const payload = {
        openai_ws_url: $("lv-oai-url").value.trim(),
        openai_voice: state.selectedVoices.native_codex,
        gemini_voice: state.selectedVoices.native_antigravity,
      };
      const gk = $("lv-gem-key").value.trim();
      const ok = $("lv-oai-key").value.trim();
      if (gk) payload.gemini_key = gk;
      if (ok) payload.openai_key = ok;
      const res = await api("/api/voice/config", { method: "POST", body: JSON.stringify(payload) });
      state.voiceConfig.realtime = res.realtime;
      populateLiveVoiceSelectors();
      closeModal();
      showToast("原生实时语音配置已保存，下次开启通话自动生效");
    } catch (e) {
      showToast(`保存实时配置失败：${e.message || e}`, 4000);
    } finally {
      restore();
    }
  };
}

function pcm16ChunkToB64(floatSamples, inRate, outRate = 16000) {
  const ratio = inRate / outRate;
  const len = Math.max(1, Math.round(floatSamples.length / ratio));
  const buf = new ArrayBuffer(len * 2);
  const dv = new DataView(buf);
  for (let i = 0; i < len; i++) {
    const s = Math.max(-1, Math.min(1, floatSamples[Math.min(floatSamples.length - 1, Math.round(i * ratio))]));
    dv.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  const u8 = new Uint8Array(buf);
  let bin = "";
  for (let i = 0; i < u8.length; i++) bin += String.fromCharCode(u8[i]);
  return btoa(bin);
}

function playNativePcm24k(b64, engine) {
  const L = state.live;
  if (!L.active) return;
  if (!L.playCtx) {
    L.playCtx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 24000 });
    L.nextPlayTime = L.playCtx.currentTime;
  }
  const bin = atob(b64);
  const len = bin.length / 2;
  const f32 = new Float32Array(len);
  for (let i = 0; i < len; i++) {
    let v = bin.charCodeAt(i * 2) | (bin.charCodeAt(i * 2 + 1) << 8);
    if (v >= 0x8000) v -= 0x10000;
    f32[i] = v / 32768.0;
  }
  const audioBuf = L.playCtx.createBuffer(1, len, 24000);
  audioBuf.getChannelData(0).set(f32);
  const src = L.playCtx.createBufferSource();
  src.buffer = audioBuf;
  src.connect(L.playCtx.destination);
  const startAt = Math.max(L.playCtx.currentTime, L.nextPlayTime);
  src.start(startAt);
  L.nextPlayTime = startAt + audioBuf.duration;
  setActiveSpeakerOrb(engine, "原生实时发言…");
}

function setLiveOrbState(who, speaking, subText) {
  const orb = $(`orb-${who}`);
  const sub = $(`orb-${who}-sub`);
  if (!orb) return;
  orb.classList.toggle("speaking", !!speaking);
  if (sub && subText !== undefined) sub.textContent = subText;
}

function setAllAgentOrbsIdle() {
  const mems = state.activeRoom?.members || [];
  for (const id of mems) setLiveOrbState(id, false, "待命");
}

function setActiveSpeakerOrb(activeEngine, activeLabel = "正在发言…") {
  const mems = state.activeRoom?.members || [];
  for (const id of mems) {
    setLiveOrbState(id, id === activeEngine, id === activeEngine ? activeLabel : "倾听中");
  }
}

async function startLiveCall() {
  if (state.live.active) { stopLiveCall(); return; }
  if (!state.activeRoomId) { showToast("请先选择一个会话"); return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const src = audioCtx.createMediaStreamSource(stream);
    const proc = audioCtx.createScriptProcessor(4096, 1, 1);
    const L = state.live;
    const rt = state.voiceConfig.realtime || {};
    const mems = state.activeRoom?.members || ["codex", "antigravity"];
    const canNative = (mems.includes("codex") && rt.openai_ready) || (mems.includes("antigravity") && rt.gemini_ready);

    L.active = true;
    L.nativeMode = !!canNative;
    L.stream = stream;
    L.audioCtx = audioCtx;
    L.procNode = proc;
    L.vadSampleRate = audioCtx.sampleRate;
    L.vadPcm = [];
    L.vadSpeaking = false;
    L.vadSilenceMs = 0;
    L.ttsQueue = [];
    L.msgSentOffsets = {};

    // If Native Audio-to-Audio API keys are configured, connect direct PCM16 WebSocket bridge!
    if (L.nativeMode) {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const nws = new WebSocket(`${proto}://${location.host}/ws/live`);
      L.nativeWs = nws;
      nws.onopen = () => {
        nws.send(JSON.stringify({
          targets: mems,
          voices: { codex: state.selectedVoices.native_codex, antigravity: state.selectedVoices.native_antigravity },
        }));
      };
      nws.onmessage = (ev) => {
        try {
          const d = JSON.parse(ev.data);
          if (d.type === "audio_delta" && d.pcm24k_b64) {
            playNativePcm24k(d.pcm24k_b64, d.engine);
          } else if (d.type === "transcript_delta" && d.delta) {
            const cur = $("live-caption").textContent || "";
            $("live-caption").textContent = (cur.length > 90 ? "" : cur) + d.delta;
          } else if (d.type === "turn_done") {
            setLiveOrbState(d.engine, false, "待命");
          } else if (d.type === "native_error") {
            showToast(d.error || "原生语音连接异常");
          }
        } catch {}
      };
    }

    const frameMs = (4096 / audioCtx.sampleRate) * 1000;
    proc.onaudioprocess = (e) => {
      if (!L.active || L.muted) return;
      const samples = e.inputBuffer.getChannelData(0);
      // Native Audio-to-Audio: stream raw 16kHz PCM continuously directly to upstream!
      if (L.nativeMode && L.nativeWs && L.nativeWs.readyState === WebSocket.OPEN) {
        const b64 = pcm16ChunkToB64(samples, audioCtx.sampleRate, 16000);
        L.nativeWs.send(JSON.stringify({ type: "audio_chunk", pcm16_b64: b64 }));
        return;
      }
      if (L.mode === "ptt") {
        if (L.recordingManual) L.vadPcm.push(new Float32Array(samples));
        return;
      }
      if (L.ttsPlaying) return;
      let sum = 0;
      for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
      const rms = Math.sqrt(sum / samples.length);
      if (rms > 0.020) {
        if (!L.vadSpeaking) {
          L.vadSpeaking = true;
          L.vadPcm = [];
          setLiveOrbState("user", true, "正在说话…");
          $("live-caption").textContent = "正在聆听你的发言…";
        }
        L.vadSilenceMs = 0;
        L.vadPcm.push(new Float32Array(samples));
      } else if (L.vadSpeaking) {
        L.vadPcm.push(new Float32Array(samples));
        L.vadSilenceMs += frameMs;
        if (L.vadSilenceMs >= 680) {
          const captured = L.vadPcm;
          L.vadSpeaking = false;
          L.vadPcm = [];
          L.vadSilenceMs = 0;
          setLiveOrbState("user", false, "识别中…");
          handleLiveUserAudio(captured, L.vadSampleRate);
        }
      }
    };
    src.connect(proc);
    proc.connect(audioCtx.destination);

    renderLiveOrbs();
    $("live-stage").classList.remove("hidden");
    $("btn-live-call").classList.add("active");
    $("live-status-text").textContent = formatLiveTitle(mems);
    $("live-caption").textContent = L.nativeMode
      ? "原生 Audio-to-Audio 实时音频直连已接通！请直接开口对话。"
      : `极速低延迟语音已接通（共 ${1 + mems.length} 人在场，已自动切换低思考快响模式）！各自音色可在头像下方独立调整。`;
    setLiveOrbState("user", false, L.mode === "vad" ? "自动聆听中" : "点击开始说话");
    setAllAgentOrbsIdle();
  } catch (err) {
    showToast("无法启动 Live 通话（请检查麦克风权限）：" + err.message);
  }
}

function stopLiveCall() {
  const L = state.live;
  L.active = false;
  L.nativeMode = false;
  if (L.nativeWs) { try { L.nativeWs.send(JSON.stringify({ type: "close" })); L.nativeWs.close(); } catch {} L.nativeWs = null; }
  if (L.playCtx) { L.playCtx.close().catch(() => {}); L.playCtx = null; }
  liveBargeIn(false);
  if (L.procNode) { try { L.procNode.disconnect(); } catch {} L.procNode = null; }
  if (L.stream) { L.stream.getTracks().forEach((t) => t.stop()); L.stream = null; }
  if (L.audioCtx) { L.audioCtx.close().catch(() => {}); L.audioCtx = null; }
  $("live-stage").classList.add("hidden");
  $("btn-live-call").classList.remove("active");
}

function liveBargeIn(stopRoomToo = true) {
  const L = state.live;
  L.ttsQueue = [];
  if (L.nativeWs && L.nativeWs.readyState === WebSocket.OPEN) {
    try { L.nativeWs.send(JSON.stringify({ type: "barge_in" })); } catch {}
  }
  if (L.playCtx) { L.playCtx.close().catch(() => {}); L.playCtx = null; }
  if (L.currentAudio) {
    try { L.currentAudio.pause(); } catch {}
    L.currentAudio = null;
  }
  try { window.speechSynthesis?.cancel(); } catch {}
  L.ttsPlaying = false;
  L.speakingEngine = null;
  setAllAgentOrbsIdle();
  if (stopRoomToo && state.activeRoomId && state.busyEngines.length) {
    api(`/api/rooms/${state.activeRoomId}/stop`, { method: "POST" }).catch(() => {});
  }
  if (L.active) {
    $("live-caption").textContent = "已打断，请直接继续说…";
    setLiveOrbState("user", false, L.mode === "vad" ? "自动聆听中" : "点击开始说话");
  }
}

async function handleLiveUserAudio(chunks, sampleRate) {
  if (!state.live.active || !chunks.length) return;
  const wav = downsampleAndEncodeWav(chunks, sampleRate, 16000);
  try {
    const fd = new FormData();
    fd.append("file", wav, "live.wav");
    const res = await api("/api/voice/transcribe", { method: "POST", body: fd });
    const text = (res.text || "").trim();
    if (!text) {
      setLiveOrbState("user", false, state.live.mode === "vad" ? "自动聆听中" : "点击开始说话");
      return;
    }
    $("live-caption").textContent = `你说：「${text}」`;
    setLiveOrbState("user", false, "等待伙伴回应");
    await api(`/api/rooms/${state.activeRoomId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content: text, attachments: [], live_mode: true }),
    });
  } catch (err) {
    $("live-caption").textContent = "识别出错：" + err.message;
    setLiveOrbState("user", false, "自动聆听中");
  }
}

// Fast clause-level splitter (flushes first clause at 6+ chars so voice starts speaking immediately!)
function liveFeedStreamingSentences(msg, isFinal) {
  const L = state.live;
  if (L.nativeMode) return;
  const full = msg.content || "";
  const prev = L.msgSentOffsets[msg.id] || 0;
  const fresh = full.slice(prev);
  if (!fresh) return;

  if (isFinal) {
    L.msgSentOffsets[msg.id] = full.length;
    const rem = fresh.trim();
    if (rem) enqueueLiveSpeech(msg.sender, rem);
    return;
  }

  const minLen = prev === 0 ? 6 : 12;
  const re = new RegExp(`^([\\s\\S]{${minLen},}?[，、。！？；\\n,.!?])`);
  const match = fresh.match(re);
  if (match) {
    const seg = match[1].trim();
    L.msgSentOffsets[msg.id] = prev + match[1].length;
    if (seg) enqueueLiveSpeech(msg.sender, seg);
  }
}

function enqueueLiveSpeech(engine, text) {
  const L = state.live;
  if (!L.active) return;
  const chosenVoice = state.selectedVoices[engine] || state.voiceConfig.default_voices?.[engine] || null;
  const ttsHeaders = { "Content-Type": "application/json" };
  const ttsCid = getOrCreateClientUid();
  if (ttsCid) ttsHeaders["X-Aether-Client-Id"] = ttsCid;
  if (isRemoteWebClient()) {
    const ttsSid = getStoredRemoteSid();
    if (ttsSid) ttsHeaders["X-Aether-Session"] = ttsSid;
    ttsHeaders["serveo-skip-browser-warning"] = "true";
    ttsHeaders["tunnl-skip-browser-warning"] = "true";
    ttsHeaders["ngrok-skip-browser-warning"] = "true";
  }
  const fetchPromise = fetch("/api/voice/tts", {
    method: "POST",
    credentials: "same-origin",
    headers: ttsHeaders,
    body: JSON.stringify({ text, engine, voice: chosenVoice }),
  }).then((r) => (r.ok ? r.blob() : null)).catch(() => null);

  L.ttsQueue.push({ engine, text, fetchPromise });
  if (!L.ttsPlaying) pumpLiveSpeechQueue();
}

async function pumpLiveSpeechQueue() {
  const L = state.live;
  if (!L.active || L.ttsPlaying) return;
  const next = L.ttsQueue.shift();
  if (!next) {
    L.speakingEngine = null;
    setAllAgentOrbsIdle();
    setLiveOrbState("user", false, L.mode === "vad" ? "自动聆听中" : "点击开始说话");
    return;
  }

  L.ttsPlaying = true;
  L.speakingEngine = next.engine;
  const whoLabel = agentMeta(next.engine).name;
  setActiveSpeakerOrb(next.engine, "正在发言…");
  $("live-caption").textContent = `${whoLabel}：${next.text}`;

  try {
    const blob = await next.fetchPromise;
    if (!L.active) { L.ttsPlaying = false; return; }
    if (blob && blob.size > 100) {
      const url = URL.createObjectURL(blob);
      await new Promise((resolve) => {
        const audio = new Audio(url);
        L.currentAudio = audio;
        audio.onended = () => { URL.revokeObjectURL(url); L.currentAudio = null; resolve(); };
        audio.onerror = () => { URL.revokeObjectURL(url); L.currentAudio = null; resolve(); };
        audio.play().catch(() => { URL.revokeObjectURL(url); L.currentAudio = null; resolve(); });
      });
    } else if ("speechSynthesis" in window) {
      await new Promise((resolve) => {
        const utt = new SpeechSynthesisUtterance(next.text);
        utt.lang = "zh-CN";
        utt.onend = resolve;
        utt.onerror = resolve;
        speechSynthesis.speak(utt);
      });
    }
  } finally {
    L.ttsPlaying = false;
    if (L.active) pumpLiveSpeechQueue();
  }
}

// ---------- Send & Autocomplete ----------

function autoGrowInput() {
  const inp = $("composer-input");
  inp.style.height = "auto";
  inp.style.height = Math.min(200, Math.max(44, inp.scrollHeight)) + "px";
  updateComposerActionBtn();
  renderRoutingPreview();
  if (state.crossReviewMode) renderCrossReviewBar(false);
}

async function sendCurrentMessage() {
  const input = $("composer-input");
  const rawContent = input.value.trim();
  const designPrefix = buildDesignPicksPrefix();
  const content = designPrefix ? (rawContent ? `${designPrefix}\n\n${rawContent}` : designPrefix) : rawContent;
  if (!state.activeRoomId) return;
  if (state.crossReviewMode) {
    if (!content && !state.pendingAttachments.length && !state.pendingReply) {
      showToast("请先描述需要交叉评审的内容或重点（也可拖拽文件或引用历史消息）", 2800);
      input.focus();
      return;
    }
    const r = state.activeRoom;
    const revTargets = r ? r.members.filter((m) => state.crossReviewTargets.has(m)) : [];
    if (!revTargets.length) {
      showToast("请至少选择 1 位参评伙伴", 2200);
      return;
    }
    const atts = [...state.pendingAttachments];
    const replyPayload = state.pendingReply
      ? {
          msg_id: state.pendingReply.msg_id || "",
          sender: state.pendingReply.sender || "",
          sender_name: state.pendingReply.sender_name || "",
          selected_text: state.pendingReply.selected_text || "",
          from_thinking: !!state.pendingReply.from_thinking,
          include_thinking: !!state.pendingReply.include_thinking,
        }
      : null;

    input.value = "";
    autoGrowInput();
    state.pendingAttachments = [];
    state.designPicks = [];
    renderDesignPicksBar();
    state.extraQueuedTargets.clear();
    renderPendingAttachments();
    clearPendingReply();
    hideMentionPopup();
    setCrossReviewMode(false, { focus: false });
    scrollToBottom(true);
    await api(`/api/rooms/${state.activeRoomId}/cross-review`, {
      method: "POST",
      body: JSON.stringify({
        content,
        attachments: atts,
        targets: revTargets,
        reply_to: replyPayload,
      }),
    });
    scrollToBottom(true);
    return;
  }

  if (!content && !state.pendingAttachments.length) return;
  const atts = [...state.pendingAttachments];
  const replyPayload = state.pendingReply
    ? {
        msg_id: state.pendingReply.msg_id || "",
        sender: state.pendingReply.sender || "",
        sender_name: state.pendingReply.sender_name || "",
        selected_text: state.pendingReply.selected_text || "",
        from_thinking: !!state.pendingReply.from_thinking,
        include_thinking: !!state.pendingReply.include_thinking,
      }
    : null;

  // Compute explicit targets ONLY when user toggled [+ 加入排队] without manually typing @
  let explicitTargets = null;
  const r = state.activeRoom;
  if (r && r.members.length > 1 && state.extraQueuedTargets.size > 0) {
    const manualMentions = parseDraftMentions(content, r.members);
    if (manualMentions.length === 0) {
      const busySet = new Set(state.busyEngines || []);
      const idleMems = r.members.filter((m) => !busySet.has(m));
      const extras = [...state.extraQueuedTargets].filter((m) => r.members.includes(m));
      explicitTargets = [...new Set([...idleMems, ...extras])];
    }
  }

  input.value = "";
  autoGrowInput();
  state.pendingAttachments = [];
  state.designPicks = [];
  renderDesignPicksBar();
  state.extraQueuedTargets.clear();
  renderPendingAttachments();
  clearPendingReply();
  hideMentionPopup();
  updateComposerActionBtn();
  renderRoutingPreview();
  scrollToBottom(true);
  await api(`/api/rooms/${state.activeRoomId}/messages`, {
    method: "POST",
    body: JSON.stringify({
      content,
      attachments: atts,
      targets: explicitTargets,
      live_mode: state.live.active,
      reply_to: replyPayload,
    }),
  });
  scrollToBottom(true);
}

async function handleMentionAutocomplete() {
  autoGrowInput();
  const inp = $("composer-input");
  const pos = inp.selectionStart;
  const before = inp.value.slice(0, pos);

  // Cross-engine `/slash` skills autocomplete when typing `/` at start of composer
  const sm = before.match(/^\/([^\s/]*)$/);
  if (sm) {
    const sq = sm[1].toLowerCase();
    const list = (state.skills || []).filter(
      (sk) => !sq || sk.command.toLowerCase().includes(sq) || (sk.title || "").toLowerCase().includes(sq)
    );
    const pop = $("mention-popup");
    if (!list.length) { hideMentionPopup(); return; }
    pop.classList.remove("hidden");
    pop.innerHTML = list.map((sk, i) => `
      <div class="mention-item" data-si="${i}">
        <span><strong>${escapeHtml(sk.command)}</strong> · ${escapeHtml(sk.title)}</span>
        <span class="muted-text">${escapeHtml(sk.description || "")}</span>
      </div>`).join("");
    pop.querySelectorAll(".mention-item").forEach((el, i) => {
      el.addEventListener("click", () => {
        const chosen = list[i];
        const suffix = inp.value.slice(pos).trimStart();
        inp.value = chosen.prompt + (suffix ? "\n\n" + suffix : "\n\n");
        hideMentionPopup();
        autoGrowInput();
        inp.focus();
      });
    });
    return;
  }

  const m = before.match(/@([^\s@]*)$/);
  if (!m) { hideMentionPopup(); return; }
  const q = m[1];
  const mentionTag = { codex: "@Codex", antigravity: "@Antigravity", claude: "@Claude", muse: "@Muse", deepseek: "@DeepSeek", doubao: "@豆包" };
  const roomMems = state.activeRoom?.members || ["codex", "antigravity"];
  const items = [
    ...roomMems.map((id) => ({
      label: mentionTag[id] || `@${id}`,
      sub: state.crossReviewMode
        ? `在评审说明中提及 ${agentMeta(id).name}（参评名单以上方勾选为准）`
        : `仅唤醒 ${agentMeta(id).name}`,
      insert: `${mentionTag[id] || `@${id}`} `,
    })),
    ...(roomMems.length > 1
      ? [{
          label: "@全体",
          sub: state.crossReviewMode ? "提及全体伙伴（参评名单以上方勾选为准）" : "同时询问群内所有伙伴",
          insert: "@全体 ",
        }]
      : []),
  ].filter((x) => !q || x.label.toLowerCase().includes(q.toLowerCase()));

  if (state.activeRoomId) {
    try {
      const fs = await api(`/api/fs/suggest?room_id=${state.activeRoomId}&q=${encodeURIComponent(q)}`);
      for (const f of (fs.items || []).slice(0, 8)) {
        items.push({ label: f.name, sub: f.is_dir ? "文件夹路径" : "本地文件路径", attachPath: f.path });
      }
    } catch {}
  }

  const pop = $("mention-popup");
  if (!items.length) { hideMentionPopup(); return; }
  pop.classList.remove("hidden");
  pop.innerHTML = items.map((it, i) => `<div class="mention-item" data-mi="${i}"><span>${escapeHtml(it.label)}</span><span class="muted-text">${escapeHtml(it.sub)}</span></div>`).join("");
  pop.querySelectorAll(".mention-item").forEach((el, i) => {
    el.addEventListener("click", () => {
      const chosen = items[i];
      const prefix = before.slice(0, m.index);
      const suffix = inp.value.slice(pos);
      if (chosen.attachPath) { inp.value = prefix + suffix; attachLocalPath(chosen.attachPath); }
      else { inp.value = prefix + chosen.insert + suffix; }
      hideMentionPopup();
      autoGrowInput();
      inp.focus();
    });
  });
}

function hideMentionPopup() { $("mention-popup").classList.add("hidden"); }

// ---------- v2.0.0: Worktree Isolation, Interactive Line Diff Review, Terminal, Memory, Design Mode, Remote QR & Mobile ----------

function syncShellChromeMode() {
  const hasNativeWinChrome = Boolean(window.pywebview?.api?.win_close);
  document.body.classList.toggle("web-shell", !hasNativeWinChrome);
}

function isMobileViewport() {
  return window.innerWidth <= 820;
}

function openMobileLeftDrawer() {
  if (!isMobileViewport()) return;
  const appEl = $("app");
  if (!appEl) return;
  appEl.classList.add("right-collapsed");
  appEl.classList.add("mobile-drawer-open");
  $("btn-toggle-right")?.classList.remove("active");
  const bd = $("mobile-sidebar-backdrop");
  if (bd) {
    bd.style.opacity = "";
    bd.classList.remove("hidden");
  }
}

function openMobileRightDrawer(preferredTab) {
  if (!isMobileViewport()) return;
  const appEl = $("app");
  if (!appEl) return;
  appEl.classList.remove("mobile-drawer-open");
  appEl.classList.remove("right-collapsed");
  $("btn-toggle-right")?.classList.add("active");
  const bd = $("mobile-sidebar-backdrop");
  if (bd) {
    bd.style.opacity = "";
    bd.classList.remove("hidden");
  }
  // Defer tab data fetches until AFTER the 220ms GPU slide-in animation finishes -> locked 120fps drawer open!
  if (state.rightDrawerLoadTimer) clearTimeout(state.rightDrawerLoadTimer);
  const targetTab = preferredTab || (state.rightTabInitializedMobile ? null : "files");
  if (targetTab) {
    state.rightTabInitializedMobile = true;
    const targetBtn = document.querySelector(`.rtab[data-tab="${targetTab}"]`);
    const targetBody = $(`tab-${targetTab}`);
    if (targetBtn && targetBody) {
      document.querySelectorAll(".rtab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".rtab-body").forEach((b) => b.classList.remove("active"));
      targetBtn.classList.add("active");
      targetBody.classList.add("active");
    }
  }
  state.rightDrawerLoadTimer = setTimeout(() => {
    state.rightDrawerLoadTimer = null;
    if ($("app")?.classList.contains("right-collapsed")) return;
    const activeTab = targetTab || document.querySelector(".rtab.active")?.dataset?.tab || "files";
    if (activeTab === "files") loadFileExplorer(state.fsCurrentPath || "", { silent: true });
    else if (activeTab === "diff" && state.activeRoomId) refreshRoomWorktrees().then(() => refreshGitDiff()).catch(() => {});
    else if (activeTab === "terminal") loadTerminalHistory().catch(() => {});
    else if (activeTab === "memory") loadWorkspaceMemory().catch(() => {});
  }, 250);
}

function switchRightTab(tabName) {
  const targetBtn = document.querySelector(`.rtab[data-tab="${tabName}"]`);
  const targetBody = $(`tab-${tabName}`);
  if (!targetBtn || !targetBody) return;
  document.querySelectorAll(".rtab").forEach((t) => t.classList.remove("active"));
  document.querySelectorAll(".rtab-body").forEach((b) => b.classList.remove("active"));
  targetBtn.classList.add("active");
  targetBody.classList.add("active");
  if (isMobileViewport()) {
    try { targetBtn.scrollIntoView({ inline: "center", block: "nearest", behavior: "smooth" }); } catch {}
  }
  if (tabName === "files") loadFileExplorer(state.fsCurrentPath || "", { silent: Boolean(state.fsCurrentPath) });
  else if (tabName === "diff") refreshRoomWorktrees().then(() => refreshGitDiff()).catch(() => {});
  else if (tabName === "terminal") loadTerminalHistory().catch(() => {});
  else if (tabName === "memory") loadWorkspaceMemory().catch(() => {});
}

function buildAuthedFsUrl(rawUrl) {
  const sid = isRemoteWebClient() ? getStoredRemoteSid() : "";
  if (!sid) return rawUrl;
  const sep = rawUrl.includes("?") ? "&" : "?";
  return `${rawUrl}${sep}sid=${encodeURIComponent(sid)}`;
}

function triggerFileDownload(rawUrl, filename) {
  const authed = buildAuthedFsUrl(rawUrl);
  const name = filename || "download";
  try {
    if (window.AetherNative && typeof window.AetherNative.downloadFile === "function") {
      window.AetherNative.downloadFile(authed, name, getStoredRemoteSid());
      return;
    }
  } catch {}
  const a = document.createElement("a");
  a.href = authed;
  a.download = name;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  setTimeout(() => a.remove(), 120);
  showToast(`正在下载：${name}`, 2400);
}

function openFileExplorerAt(dirPath) {
  if (isMobileViewport()) {
    openMobileRightDrawer("files");
  } else {
    $("app")?.classList.remove("right-collapsed");
    $("btn-toggle-right")?.classList.add("active");
    applyPaneWidths(false);
    switchRightTab("files");
  }
  loadFileExplorer(dirPath || "");
}

function _fsFileIcon(item) {
  if (item.is_dir) return "📁";
  const k = item.kind || "";
  if (k === "image") return "🖼️";
  if (k === "pdf") return "📕";
  if (k === "office_docx") return "📘";
  if (k === "office_xlsx" || k === "csv") return "📊";
  if (k === "office_pptx") return "📽️";
  if (k === "markdown") return "📝";
  if (k === "html") return "🌐";
  if (k === "audio") return "🎵";
  if (k === "video") return "🎬";
  if (k === "zip") return "🗜️";
  if (k === "code") return "📄";
  return "📦";
}

function _fmtShortMtime(ts) {
  if (!ts) return "";
  try {
    const d = new Date(ts * 1000);
    const now = new Date();
    const sameDay = d.toDateString() === now.toDateString();
    if (sameDay) return d.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
    return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
  } catch {
    return "";
  }
}

async function loadFileExplorer(targetPath = "", opts = {}) {
  const listEl = $("fs-entry-list");
  const rootsEl = $("fs-roots-bar");
  const crumbEl = $("fs-breadcrumbs");
  const bannerEl = $("fs-scope-banner");
  if (!listEl) return;
  if (!opts.silent) {
    listEl.innerHTML = `<div class="muted-text" style="padding:18px;text-align:center">正在加载主电脑文件列表…</div>`;
  }
  try {
    const rid = state.activeRoomId || "";
    const sortBy = state.fsSortBy || "mtime";
    const q = ($("fs-search")?.value || "").trim();
    const [rootsData, listData] = await Promise.all([
      api(`/api/fs/roots?room_id=${encodeURIComponent(rid)}`),
      api(`/api/fs/list?path=${encodeURIComponent(targetPath || "")}&room_id=${encodeURIComponent(rid)}&sort=${encodeURIComponent(sortBy)}&q=${encodeURIComponent(q)}`),
    ]);
    state.fsCurrentPath = listData.path || "";
    state.fsRoots = rootsData.roots || [];

    if (rootsEl) {
      rootsEl.innerHTML = state.fsRoots.map((rt) => {
        const active = listData.path && listData.path.toLowerCase().startsWith(rt.path.toLowerCase());
        return `<button type="button" class="fs-root-chip ${active ? "active" : ""}" data-fs-root="${escapeHtml(rt.path)}">${escapeHtml(rt.label)}</button>`;
      }).join("");
      rootsEl.querySelectorAll("[data-fs-root]").forEach((b) => {
        b.onclick = () => {
          if ($("fs-search")) $("fs-search").value = "";
          loadFileExplorer(b.dataset.fsRoot);
        };
      });
    }

    if (bannerEl) {
      if (isRemoteWebClient()) {
        bannerEl.classList.remove("hidden");
        bannerEl.innerHTML = rootsData.allow_full_fs
          ? `<span>🔓 已开启主电脑全盘只读浏览（可预览、下载与引用到对话）</span>`
          : `<span>🔒 当前仅浏览工作区与对话文件 · 如需访问主电脑全部盘符请在电脑端「📱 远程连入」勾选开启</span>`;
      } else {
        bannerEl.classList.add("hidden");
      }
    }

    if (crumbEl) {
      const upBtn = listData.parent
        ? `<button type="button" class="fs-crumb-btn up" data-fs-nav="${escapeHtml(listData.parent)}" title="返回上级目录">↑ 上级</button>`
        : "";
      const crumbs = (listData.breadcrumbs || []).map((c, idx, arr) =>
        `${idx > 0 ? `<span class="fs-crumb-sep">/</span>` : ""}<button type="button" class="fs-crumb-btn ${idx === arr.length - 1 ? "cur" : ""}" data-fs-nav="${escapeHtml(c.path)}">${escapeHtml(c.label)}</button>`
      ).join("");
      crumbEl.innerHTML = `${upBtn}${crumbs}`;
      crumbEl.querySelectorAll("[data-fs-nav]").forEach((b) => {
        b.onclick = () => {
          if ($("fs-search")) $("fs-search").value = "";
          loadFileExplorer(b.dataset.fsNav);
        };
      });
    }

    const items = listData.items || [];
    if (!items.length) {
      listEl.innerHTML = `<div class="muted-text" style="padding:24px;text-align:center">${q ? "没有匹配该关键字的文件" : "当前目录为空"}</div>`;
      return;
    }

    const dlSvg = `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>`;
    const clipSvg = `<svg class="svg-13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>`;
    const chevSvg = `<svg class="svg-14 fs-dir-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>`;

    listEl.innerHTML = items.map((it) => {
      const ico = _fsFileIcon(it);
      const sub = it.is_dir ? _fmtShortMtime(it.mtime) : `${it.size_label} · ${_fmtShortMtime(it.mtime)}`;
      const dUrl = `/api/fs/preview?path=${encodeURIComponent(it.path)}&download=1`;
      return `
        <div class="fs-row ${it.is_dir ? "is-dir" : "is-file"}" data-fs-open="${escapeHtml(it.path)}" data-fs-isdir="${it.is_dir ? "1" : "0"}">
          <span class="fs-row-ico">${ico}</span>
          <div class="fs-row-info">
            <div class="fs-row-name" title="${escapeHtml(it.path)}">${escapeHtml(it.name)}</div>
            <div class="fs-row-sub">${escapeHtml(sub)}</div>
          </div>
          <div class="fs-row-acts">
            ${it.is_dir ? "" : `<button type="button" class="fs-act-btn download" data-fs-dl="${escapeHtml(dUrl)}" data-fs-dlname="${escapeHtml(it.name)}" title="下载到本地">${dlSvg}<span>下载</span></button>`}
            <button type="button" class="fs-act-btn quote" data-fs-quote="${escapeHtml(it.path)}" title="引用到输入框继续提问">${clipSvg}<span>引用</span></button>
            ${it.is_dir ? chevSvg : ""}
          </div>
        </div>`;
    }).join("") + (listData.truncated ? `<div class="muted-text" style="padding:10px;text-align:center;font-size:11.5px">仅显示前 ${items.length} 项（共 ${listData.total} 项），可使用上方搜索框筛选</div>` : "");

    listEl.querySelectorAll(".fs-row").forEach((row) => {
      row.onclick = (e) => {
        if (e.target.closest(".fs-row-acts")) return;
        const p = row.dataset.fsOpen;
        if (row.dataset.fsIsdir === "1") {
          if ($("fs-search")) $("fs-search").value = "";
          loadFileExplorer(p);
        } else {
          openFilePreviewModal(p);
        }
      };
    });
    listEl.querySelectorAll("[data-fs-dl]").forEach((b) => {
      b.onclick = (e) => {
        e.stopPropagation();
        triggerFileDownload(b.dataset.fsDl, b.dataset.fsDlname);
      };
    });
    listEl.querySelectorAll("[data-fs-quote]").forEach((b) => {
      b.onclick = async (e) => {
        e.stopPropagation();
        await attachLocalPath(b.dataset.fsQuote);
        if (isMobileViewport()) closeMobileDrawer();
        $("composer-input")?.focus();
      };
    });
  } catch (err) {
    let msg = String(err?.message || err || "无法加载目录");
    try { const j = JSON.parse(msg); if (j?.detail) msg = j.detail; } catch {}
    listEl.innerHTML = `<div class="auth-panel" style="margin:10px;color:var(--err-dot);font-size:12.5px;line-height:1.55">⚠️ ${escapeHtml(msg)}</div>`;
  }
}

async function openFilePreviewModal(filePath) {
  if (!filePath) return;
  openModal("正在加载文件预览…", `<div class="muted-text" style="padding:28px;text-align:center">正在从主电脑读取文件…</div>`);
  try {
    const data = await api(`/api/fs/view?path=${encodeURIComponent(filePath)}`);
    const streamUrl = buildAuthedFsUrl(data.stream_url || "");
    const downloadUrl = buildAuthedFsUrl(data.download_url || "");
    const truncNote = data.truncated ? `<div class="fp-trunc-note">⚡ 为节省流量当前仅预览前段内容，点击下方「下载到本机」可获取完整原文件。</div>` : "";
    let bodyHtml = "";

    if (data.kind === "image") {
      bodyHtml = `
        <div class="fp-img-wrap">
          <img id="fp-preview-img" src="${escapeHtml(streamUrl)}" alt="${escapeHtml(data.name)}" />
        </div>`;
    } else if (data.kind === "markdown") {
      bodyHtml = `${truncNote}<div class="fp-doc-sheet msg-content">${renderMarkdown(data.text || "")}</div>`;
    } else if (data.kind === "code") {
      const lines = (data.text || "").split(/\r?\n/);
      const numbered = lines.map((ln, i) => `<div class="fp-code-line"><span class="fp-ln">${i + 1}</span><span>${escapeHtml(ln) || " "}</span></div>`).join("");
      bodyHtml = `${truncNote}<div class="fp-code-box">${numbered}</div>`;
    } else if (data.kind === "csv") {
      const rows = data.rows || [];
      const head = rows[0] ? `<thead><tr>${rows[0].map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr></thead>` : "";
      const body = rows.slice(1).map((r) => `<tr>${r.map((c) => `<td>${escapeHtml(c)}</td>`).join("")}</tr>`).join("");
      bodyHtml = `${truncNote}<div class="fp-table-wrap"><table class="fp-table">${head}<tbody>${body}</tbody></table></div>`;
    } else if (data.kind === "html") {
      bodyHtml = `<iframe class="fp-iframe" src="${escapeHtml(streamUrl)}" sandbox="allow-scripts allow-same-origin"></iframe>`;
    } else if (data.kind === "pdf") {
      const isAndroid = /Android/i.test(navigator.userAgent || "");
      bodyHtml = isAndroid
        ? `<div class="auth-panel" style="gap:10px;text-align:center;padding:20px">
             <div style="font-size:36px">📕</div>
             <div><strong>${escapeHtml(data.name)}</strong>（${escapeHtml(data.size_label)}）</div>
             <div class="muted-text">安卓系统内嵌内核不支持直接平铺 PDF，点击下方可直接下载到手机并用系统 PDF 阅读器 / WPS 打开，或在新窗口查看。</div>
             <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap">
               <button type="button" id="fp-pdf-open" class="mini-btn ghost">↗ 新窗口打开</button>
             </div>
           </div>`
        : `<iframe class="fp-iframe" src="${escapeHtml(streamUrl)}"></iframe>`;
    } else if (data.kind === "office_docx") {
      bodyHtml = `${truncNote}<div class="fp-doc-sheet">${data.html || ""}</div>`;
    } else if (data.kind === "office_xlsx") {
      const sheets = data.sheets || [];
      if (!sheets.length) {
        bodyHtml = `<div class="muted-text" style="padding:20px;text-align:center">工作簿为空或暂不支持预览，请直接下载查看原表格。</div>`;
      } else {
        const tabs = sheets.map((s, idx) => `<button type="button" class="fp-sheet-tab ${idx === 0 ? "active" : ""}" data-sheet-idx="${idx}">${escapeHtml(s.name)}</button>`).join("");
        bodyHtml = `${truncNote}<div class="fp-sheet-tabs">${tabs}</div><div id="fp-xlsx-host" class="fp-table-wrap"></div>`;
      }
    } else if (data.kind === "office_pptx") {
      const slides = data.slides || [];
      bodyHtml = `${truncNote}<div class="fp-slides-list">${
        slides.length
          ? slides.map((s) => `<div class="fp-slide-card"><div class="fp-slide-num">第 ${s.index} 页</div>${s.lines.map((l) => `<p>${escapeHtml(l)}</p>`).join("") || `<p class="muted-text">（无文字内容）</p>`}</div>`).join("")
          : `<div class="muted-text" style="padding:20px;text-align:center">未提取到幻灯片文字，请下载原文件查看。</div>`
      }</div>`;
    } else if (data.kind === "audio") {
      bodyHtml = `<div class="auth-panel" style="padding:20px;align-items:center;gap:12px"><div style="font-size:32px">🎵</div><audio controls preload="metadata" style="width:100%" src="${escapeHtml(streamUrl)}"></audio></div>`;
    } else if (data.kind === "video") {
      bodyHtml = `<div class="fp-video-wrap"><video controls playsinline preload="metadata" src="${escapeHtml(streamUrl)}"></video></div>`;
    } else if (data.kind === "zip") {
      const ents = data.entries || [];
      bodyHtml = `${truncNote}<div class="fp-zip-list">${ents.map((e) => `<div class="fp-zip-row"><span>${e.is_dir ? "📁" : "📄"} ${escapeHtml(e.name)}</span><span class="muted-text">${escapeHtml(e.size_label)}</span></div>`).join("")}</div>`;
    } else {
      bodyHtml = `
        <div class="auth-panel" style="gap:8px;text-align:center;padding:24px">
          <div style="font-size:36px">📦</div>
          <div><strong>${escapeHtml(data.name)}</strong></div>
          <div class="muted-text">大小：${escapeHtml(data.size_label)} · 格式：${escapeHtml(data.ext || "二进制文件")}</div>
          <div class="muted-text">该格式暂不支持免下载在线渲染，可直接下载到本机用对应软件打开。</div>
        </div>`;
    }

    const hostLocalBtns = !isRemoteWebClient()
      ? `<button type="button" id="fp-btn-reveal" class="mini-btn ghost">定位</button>
         <button type="button" id="fp-btn-sysopen" class="mini-btn ghost">本机打开</button>`
      : "";
    const copyBtn = (data.kind === "markdown" || data.kind === "code")
      ? `<button type="button" id="fp-btn-copy" class="mini-btn ghost">复制全文</button>`
      : "";

    openModal(`${data.name}（${data.size_label}）`, `
      <div class="fp-path-bar" title="${escapeHtml(data.path)}">${escapeHtml(data.path)}</div>
      <div class="fp-preview-body">${bodyHtml}</div>
      <div class="modal-footer" style="justify-content:space-between;flex-wrap:wrap;gap:6px">
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button type="button" id="fp-btn-quote" class="mini-btn ghost">📎 引用到对话</button>
          ${copyBtn}
          ${hostLocalBtns}
        </div>
        <button type="button" id="fp-btn-download" class="mini-btn">⬇️ 下载到本机</button>
      </div>
    `);

    if (data.kind === "office_xlsx" && (data.sheets || []).length) {
      const renderSheet = (idx) => {
        const sh = data.sheets[idx];
        const host = $("fp-xlsx-host");
        if (!host || !sh) return;
        const rows = sh.rows || [];
        const head = rows[0] ? `<thead><tr>${rows[0].map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr></thead>` : "";
        const body = rows.slice(1).map((r) => `<tr>${r.map((c) => `<td>${escapeHtml(c)}</td>`).join("")}</tr>`).join("");
        host.innerHTML = `<table class="fp-table">${head}<tbody>${body}</tbody></table>`;
      };
      renderSheet(0);
      document.querySelectorAll("[data-sheet-idx]").forEach((btn) => {
        btn.onclick = () => {
          document.querySelectorAll("[data-sheet-idx]").forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          renderSheet(Number(btn.dataset.sheetIdx || 0));
        };
      });
    }

    $("fp-preview-img")?.addEventListener("click", () => {
      $("lightbox-img").src = streamUrl;
      $("lightbox").classList.remove("hidden");
    });
    $("fp-pdf-open")?.addEventListener("click", () => window.open(streamUrl, "_blank"));
    $("fp-btn-download")?.addEventListener("click", () => triggerFileDownload(downloadUrl, data.name));
    $("fp-btn-copy")?.addEventListener("click", async () => {
      await copyTextToClipboard(data.text || "");
      showToast("已复制文件内容");
    });
    $("fp-btn-quote")?.addEventListener("click", async () => {
      await attachLocalPath(data.path);
      closeModal();
      if (isMobileViewport()) closeMobileDrawer();
      $("composer-input")?.focus();
      showToast(`已附着 ${data.name} 到输入框`);
    });
    $("fp-btn-reveal")?.addEventListener("click", () => api("/api/fs/reveal", { method: "POST", body: JSON.stringify({ path: data.path }) }));
    $("fp-btn-sysopen")?.addEventListener("click", () => api("/api/fs/open", { method: "POST", body: JSON.stringify({ path: data.path }) }));
  } catch (err) {
    let msg = String(err?.message || err || "文件预览失败");
    try { const j = JSON.parse(msg); if (j?.detail) msg = j.detail; } catch {}
    openModal("无法预览文件", `
      <div class="auth-panel" style="color:var(--err-dot);line-height:1.6">⚠️ ${escapeHtml(msg)}</div>
      <div class="modal-footer"><button type="button" id="fp-err-ok" class="mini-btn ghost">关闭</button></div>
    `);
    $("fp-err-ok")?.addEventListener("click", closeModal);
  }
}

function closeMobileDrawer() {
  const appEl = $("app");
  appEl?.classList.remove("mobile-drawer-open");
  if (isMobileViewport()) {
    appEl?.classList.add("right-collapsed");
    $("btn-toggle-right")?.classList.remove("active");
  }
  const bd = $("mobile-sidebar-backdrop");
  if (bd) {
    bd.style.opacity = "";
    bd.classList.add("hidden");
  }
}

function installMobileTapGuard() {
  const sidebar = document.querySelector(".sidebar");
  if (!sidebar) return;
  let touchItem = null;
  let sx = 0;
  let sy = 0;
  let moved = false;
  let cancelClickUntil = 0;

  sidebar.addEventListener("touchstart", (e) => {
    if (!isMobileViewport() || e.touches.length !== 1) return;
    touchItem = e.target.closest(".engine-row, .room-item");
    moved = false;
    if (touchItem) {
      touchItem.classList.remove("touch-cancelled");
      sx = e.touches[0].clientX;
      sy = e.touches[0].clientY;
    }
  }, { passive: true });

  sidebar.addEventListener("touchmove", (e) => {
    if (!touchItem || e.touches.length !== 1) return;
    const t = e.touches[0];
    const dist = Math.hypot(t.clientX - sx, t.clientY - sy);
    const rect = touchItem.getBoundingClientRect();
    const outOfBounds = t.clientX < rect.left - 6 || t.clientX > rect.right + 6
      || t.clientY < rect.top - 6 || t.clientY > rect.bottom + 6;
    if (dist > 10 || outOfBounds) {
      moved = true;
      cancelClickUntil = performance.now() + 450;
      touchItem.classList.add("touch-cancelled");
      try { touchItem.blur(); } catch {}
    }
  }, { passive: true });

  const clearGuard = () => {
    if (touchItem) {
      const el = touchItem;
      if (moved) cancelClickUntil = performance.now() + 450;
      setTimeout(() => el.classList.remove("touch-cancelled"), 260);
    }
    touchItem = null;
  };
  sidebar.addEventListener("touchend", clearGuard, { passive: true });
  sidebar.addEventListener("touchcancel", clearGuard, { passive: true });

  // Capture-phase click suppressor so sliding finger off a partner/room NEVER fires click!
  sidebar.addEventListener("click", (e) => {
    if (isMobileViewport() && performance.now() < cancelClickUntil) {
      e.preventDefault();
      e.stopPropagation();
    }
  }, true);

  // Suppress accidental long-press text selection / copy popups on sidebar & right-drawer UI chrome,
  // while keeping code blocks, diffs, terminal output, document previews & form inputs 100% selectable!
  const ALLOW_SELECT_SEL = "pre, code, .term-output, .diff-code, .code-box, input, textarea, .mem-editor, .fp-preview-body, .fp-code, .fp-doc, .fp-table";
  const rightPanel = $("right-panel");
  [sidebar, rightPanel].forEach((panel) => {
    if (!panel) return;
    panel.addEventListener("selectstart", (e) => {
      if (!isMobileViewport()) return;
      const el = e.target?.nodeType === 1 ? e.target : e.target?.parentElement;
      if (el?.closest?.(ALLOW_SELECT_SEL)) return;
      e.preventDefault();
    });
    panel.addEventListener("contextmenu", (e) => {
      if (!isMobileViewport()) return;
      const el = e.target?.nodeType === 1 ? e.target : e.target?.parentElement;
      if (el?.closest?.(ALLOW_SELECT_SEL)) return;
      e.preventDefault();
    });
  });
}

function setupMobileSwipeGestures() {
  const appEl = $("app");
  const sidebar = document.querySelector(".sidebar");
  const rightPanel = $("right-panel");
  const backdrop = $("mobile-sidebar-backdrop");
  if (!appEl || !sidebar || !rightPanel) return;

  // Dynamically match exact DOM tab order (["files", "browser", "diff", "terminal", "memory", "plugins"])
  const getRightTabOrder = () => {
    const tabs = [...rightPanel.querySelectorAll(".rtab")].map((b) => b.dataset.tab).filter(Boolean);
    return tabs.length ? tabs : ["files", "browser", "diff", "terminal", "memory", "plugins"];
  };

  let tracking = false;
  let axis = null; // 'h' | 'v'
  let startX = 0;
  let startY = 0;
  let lastX = 0;
  let startT = 0;
  let openState = "none"; // 'none' | 'left' | 'right'
  let rightSwipeMode = ""; // 'tab' | 'close_drawer' | ''
  let rightScroller = null;
  let activeRightBody = null;
  let drawerW = 300;
  let swipeRafId = 0;
  let pendingDx = 0;

  const isInsideHorizScroll = (target) => {
    let el = target;
    while (el && el !== appEl && el !== document.body) {
      if (el.matches?.("pre, code, table, input, textarea, select, .at-chips-slot, .mobile-controls-bar, .workspace-crumb, .right-tabs, .device-chip-list, .wt-switcher-bar, .fs-roots-bar, .fs-breadcrumbs, .fp-table-wrap, .fp-sheet-tabs")) {
        if (el.scrollWidth > el.clientWidth + 4 || el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
          return true;
        }
      }
      el = el.parentElement;
    }
    return false;
  };

  const findRightHorizScroller = (target) => {
    let el = target;
    while (el && el !== rightPanel && el !== document.body) {
      if (!el.classList?.contains("rtab-body") && !el.classList?.contains("fs-entry-list") && el.scrollWidth > el.clientWidth + 4) {
        if (el.matches?.("pre, code, table, .term-output, .diff-lines, .diff-review-host, .code-box, .right-tabs, .fs-roots-bar, .fs-breadcrumbs, .wt-switcher-bar")) {
          return el;
        }
      }
      el = el.parentElement;
    }
    return null;
  };

  const resetInlineStyles = () => {
    sidebar.style.transition = "";
    sidebar.style.transform = "";
    rightPanel.style.transition = "";
    rightPanel.style.transform = "";
    if (activeRightBody) {
      activeRightBody.style.transition = "";
      activeRightBody.style.transform = "";
    }
    if (backdrop) {
      backdrop.style.transition = "";
      backdrop.style.opacity = "";
    }
  };

  appEl.addEventListener("touchstart", (e) => {
    if (!isMobileViewport() || e.touches.length !== 1) return;
    if (!$("modal-backdrop")?.classList.contains("hidden")) return;
    if (!$("lightbox")?.classList.contains("hidden")) return;
    if (!$("live-stage")?.classList.contains("hidden")) return;
    const selTxt = window.getSelection?.()?.toString?.()?.trim();
    if (selTxt) return;

    const leftOpen = appEl.classList.contains("mobile-drawer-open");
    const rightOpen = !appEl.classList.contains("right-collapsed");
    openState = leftOpen ? "left" : rightOpen ? "right" : "none";
    rightSwipeMode = "";
    rightScroller = null;
    activeRightBody = null;

    if (openState === "right") {
      // Inside right drawer: ONLY pause tab swiping on <select> or an ALREADY-FOCUSED input/textarea!
      // When #mem-editor (记忆) is unfocused, short horizontal swipes right over it seamlessly flip 终端 ↔ 记忆 ↔ 配额;
      // tapping to focus or long-pressing keeps native editing, magnifier loupe & paste/select-all 100% intact!
      const formEl = e.target.closest?.("input, textarea, select");
      if (formEl && (formEl.tagName === "SELECT" || document.activeElement === formEl)) return;
      rightScroller = findRightHorizScroller(e.target);
    } else if (isInsideHorizScroll(e.target)) {
      return;
    }

    const t = e.touches[0];
    startX = lastX = t.clientX;
    startY = t.clientY;
    startT = performance.now();
    axis = null;
    tracking = true;
    drawerW = openState === "right"
      ? (rightPanel.getBoundingClientRect().width || Math.min(window.innerWidth * 0.88, 380))
      : (sidebar.getBoundingClientRect().width || Math.min(window.innerWidth * 0.84, 304));
  }, { passive: true });

  appEl.addEventListener("touchmove", (e) => {
    if (!tracking || e.touches.length !== 1) return;
    const t = e.touches[0];
    const dx = t.clientX - startX;
    const dy = t.clientY - startY;
    lastX = t.clientX;

    if (!axis) {
      if (Math.abs(dx) < 10 && Math.abs(dy) < 10) return;
      if (Math.abs(dx) > Math.abs(dy) * 1.25) {
        if (openState === "right") {
          // Edge-aware horizontal scroll handoff: scroll code/terminal first until hitting left/right edge!
          if (rightScroller) {
            const canScrollRight = rightScroller.scrollLeft + rightScroller.clientWidth < rightScroller.scrollWidth - 4;
            const canScrollLeft = rightScroller.scrollLeft > 4;
            if ((dx < 0 && canScrollRight) || (dx > 0 && canScrollLeft)) {
              tracking = false;
              axis = "v";
              return;
            }
          }
          const tabOrder = getRightTabOrder();
          const curTab = document.querySelector(".rtab.active")?.dataset?.tab || tabOrder[0];
          const curIdx = Math.max(0, tabOrder.indexOf(curTab));
          if (dx > 0 && curIdx === 0) {
            rightSwipeMode = "close_drawer";
            drawerW = rightPanel.getBoundingClientRect().width || Math.min(window.innerWidth * 0.88, 380);
            rightPanel.style.transition = "none";
            if (backdrop) backdrop.style.transition = "none";
          } else {
            rightSwipeMode = "tab";
            activeRightBody = document.querySelector(".rtab-body.active");
            if (activeRightBody) activeRightBody.style.transition = "none";
          }
          axis = "h";
        } else {
          axis = "h";
          if (backdrop) {
            backdrop.style.transition = "none";
            backdrop.classList.remove("hidden");
          }
          if (openState === "left" || (openState === "none" && dx > 0)) {
            drawerW = sidebar.getBoundingClientRect().width || Math.min(window.innerWidth * 0.84, 304);
            sidebar.style.transition = "none";
          } else {
            drawerW = rightPanel.getBoundingClientRect().width || Math.min(window.innerWidth * 0.88, 380);
            rightPanel.style.transition = "none";
          }
        }
      } else {
        axis = "v";
        tracking = false;
        return;
      }
    }

    if (axis !== "h") return;
    if (e.cancelable) e.preventDefault();
    pendingDx = dx;
    if (!swipeRafId) {
      swipeRafId = requestAnimationFrame(() => {
        swipeRafId = 0;
        const curDx = pendingDx;
        if (openState === "none") {
          if (curDx > 0) {
            const tx = Math.min(0, -drawerW + curDx);
            const ratio = Math.max(0, Math.min(1, curDx / drawerW));
            sidebar.style.transform = `translate3d(${tx}px,0,0)`;
            if (backdrop) backdrop.style.opacity = String(ratio);
          } else {
            const tx = Math.max(0, drawerW + curDx);
            const ratio = Math.max(0, Math.min(1, -curDx / drawerW));
            rightPanel.style.transform = `translate3d(${tx}px,0,0)`;
            if (backdrop) backdrop.style.opacity = String(ratio);
          }
        } else if (openState === "left" && curDx < 0) {
          const tx = Math.max(-drawerW, curDx);
          const ratio = Math.max(0, Math.min(1, 1 + curDx / drawerW));
          sidebar.style.transform = `translate3d(${tx}px,0,0)`;
          if (backdrop) backdrop.style.opacity = String(ratio);
        } else if (openState === "right") {
          if (rightSwipeMode === "close_drawer" && curDx > 0) {
            const tx = Math.min(drawerW, curDx);
            const ratio = Math.max(0, Math.min(1, 1 - curDx / drawerW));
            rightPanel.style.transform = `translate3d(${tx}px,0,0)`;
            if (backdrop) backdrop.style.opacity = String(ratio);
          } else if (rightSwipeMode === "tab" && activeRightBody) {
            const nudge = Math.max(-42, Math.min(42, curDx * 0.24));
            activeRightBody.style.transform = `translate3d(${nudge}px,0,0)`;
          }
        }
      });
    }
  }, { passive: false });

  const finishSwipe = () => {
    if (!tracking) return;
    tracking = false;
    if (swipeRafId) { cancelAnimationFrame(swipeRafId); swipeRafId = 0; }
    if (axis !== "h") return;
    const dx = lastX - startX;
    const dt = Math.max(1, performance.now() - startT);
    const velocity = Math.abs(dx) / dt;
    const commit = Math.abs(dx) > Math.min(72, drawerW * 0.24) || (Math.abs(dx) > 28 && velocity > 0.36);

    const prevMode = rightSwipeMode;
    resetInlineStyles();
    rightSwipeMode = "";
    activeRightBody = null;
    rightScroller = null;

    if (openState === "none") {
      if (commit && dx > 0) {
        openMobileLeftDrawer();
      } else if (commit && dx < 0) {
        openMobileRightDrawer();
      } else {
        closeMobileDrawer();
      }
    } else if (openState === "left") {
      if (commit && dx < 0) closeMobileDrawer();
      else openMobileLeftDrawer();
    } else if (openState === "right") {
      if (prevMode === "close_drawer") {
        if (commit && dx > 0) closeMobileDrawer();
        else openMobileRightDrawer();
      } else if (prevMode === "tab") {
        const tabCommit = Math.abs(dx) > 46 || (Math.abs(dx) > 24 && velocity > 0.32);
        if (tabCommit) {
          const tabOrder = getRightTabOrder();
          const curTab = document.querySelector(".rtab.active")?.dataset?.tab || tabOrder[0];
          const curIdx = Math.max(0, tabOrder.indexOf(curTab));
          const nextIdx = dx < 0
            ? Math.min(tabOrder.length - 1, curIdx + 1)
            : Math.max(0, curIdx - 1);
          if (nextIdx !== curIdx) {
            switchRightTab(tabOrder[nextIdx]);
          }
        }
      }
    }
  };

  appEl.addEventListener("touchend", finishSwipe, { passive: true });
  appEl.addEventListener("touchcancel", () => {
    if (!tracking) return;
    tracking = false;
    resetInlineStyles();
    if (openState === "left") openMobileLeftDrawer();
    else if (openState === "right") openMobileRightDrawer();
    else closeMobileDrawer();
  }, { passive: true });
}

function openMobileRoomSheet() {
  const r = state.activeRoom;
  if (!r) return;
  const isGroup = r.members.length > 1;
  const curCollab = r.collab_mode === "relay" ? "接力串联" : "自然并行";
  const curShareMap = { facts: "纯净 · 同步态势", digest: "思绪摘要共享", off: "完全隔离" };
  const curShare = curShareMap[r.thought_share || "facts"] || "纯净 · 同步态势";
  const wtOn = Boolean(r.worktree_mode);

  openModal(r.title || "当前会话设置", `
    <div class="mob-sheet-list">
      <button type="button" class="mob-sheet-btn" id="mroom-rename">
        <div><strong>✏️ 修改会话名称</strong><div class="mob-sheet-sub">${escapeHtml(r.title || "")}</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mroom-members">
        <div><strong>👥 管理 / 邀请伙伴</strong><div class="mob-sheet-sub">${escapeHtml(r.members.map((id) => agentMeta(id).name).join(" · "))}</div></div>
        <span>›</span>
      </button>
      ${isGroup ? `
      <button type="button" class="mob-sheet-btn" id="mroom-collab">
        <div><strong>⚡ 群聊协作方式</strong><div class="mob-sheet-sub">当前：${escapeHtml(curCollab)}（点此切换并行 / 接力）</div></div>
        <span>⇄</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mroom-share">
        <div><strong>🧠 思考与态势共享</strong><div class="mob-sheet-sub">当前：${escapeHtml(curShare)}（点此轮换）</div></div>
        <span>⇄</span>
      </button>
      <button type="button" class="mob-sheet-btn ${state.crossReviewMode ? "highlight" : ""}" id="mroom-review">
        <div><strong>${state.crossReviewMode ? "✓ 已开启交叉评审（点此退出）" : "✓ 开启交叉评审模式"}</strong><div class="mob-sheet-sub">全员只读盲评找漏洞，互不干扰</div></div>
        <span>›</span>
      </button>` : ""}
      <button type="button" class="mob-sheet-btn ${wtOn ? "highlight" : ""}" id="mroom-wt">
        <div><strong>🌿 Git Worktree 分支隔离</strong><div class="mob-sheet-sub">${wtOn ? "已开启：伙伴各自独立分支并行改代码" : "未开启：点击为群内伙伴启用分支隔离"}</div></div>
        <span>${wtOn ? "开" : "关"}</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mroom-ws">
        <div><strong>📁 工作区目录</strong><div class="mob-sheet-sub" style="word-break:break-all">${escapeHtml(r.workspace_dir || "")}</div></div>
        <span>›</span>
      </button>
    </div>
  `);

  $("mroom-rename")?.addEventListener("click", () => openRenameRoomModal());
  $("mroom-members")?.addEventListener("click", () => openInviteMemberModal());
  $("mroom-ws")?.addEventListener("click", () => {
    closeModal();
    $("btn-pick-workspace")?.click();
  });
  $("mroom-wt")?.addEventListener("click", async () => {
    closeModal();
    await toggleWorktreeMode();
  });
  $("mroom-review")?.addEventListener("click", () => {
    closeModal();
    setCrossReviewMode(!state.crossReviewMode);
  });
  $("mroom-collab")?.addEventListener("click", async () => {
    const next = r.collab_mode === "relay" ? "natural" : "relay";
    r.collab_mode = next;
    renderRoomHeader();
    await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ collab_mode: next, emit_divider: false }) });
    showToast(`已切换为「${next === "relay" ? "接力串联" : "自然并行"}」`);
    openMobileRoomSheet();
  });
  $("mroom-share")?.addEventListener("click", async () => {
    const order = ["facts", "digest", "off"];
    const next = order[(order.indexOf(r.thought_share || "facts") + 1) % order.length];
    r.thought_share = next;
    renderRoomHeader();
    await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ thought_share: next, emit_divider: false }) });
    showToast(`思考共享已切换为「${curShareMap[next]}」`);
    openMobileRoomSheet();
  });
}

function openMobileQuickToolsSheet() {
  const isGroup = Boolean(state.activeRoom && (state.activeRoom.members || []).length > 1);
  const isLight = document.body.classList.contains("light");
  const inNative = isNativeMobileApp();
  openModal("快捷工具", `
    <div class="mob-tools-grid">
      <button type="button" class="mob-tool-tile" id="mtool-files"><span class="mob-tool-ico">📂</span><span>主电脑文件</span></button>
      <button type="button" class="mob-tool-tile" id="mtool-file"><span class="mob-tool-ico">📎</span><span>上传文件</span></button>
      <button type="button" class="mob-tool-tile" id="mtool-skills"><span class="mob-tool-ico">✨</span><span>/ 技能指令</span></button>
      <button type="button" class="mob-tool-tile" id="mtool-live"><span class="mob-tool-ico">🎙️</span><span>Live 语音</span></button>
      <button type="button" class="mob-tool-tile" id="mtool-right"><span class="mob-tool-ico">🛠️</span><span>变更与终端</span></button>
      ${isGroup ? `<button type="button" class="mob-tool-tile ${state.crossReviewMode ? "active" : ""}" id="mtool-review"><span class="mob-tool-ico">✓</span><span>${state.crossReviewMode ? "退出评审" : "交叉评审"}</span></button>` : ""}
      <button type="button" class="mob-tool-tile" id="mtool-room"><span class="mob-tool-ico">⚙️</span><span>会话与目录</span></button>
      <button type="button" class="mob-tool-tile" id="mtool-theme"><span class="mob-tool-ico">${isLight ? "🌙" : "☀️"}</span><span>${isLight ? "暗夜模式" : "浅色模式"}</span></button>
      <button type="button" class="mob-tool-tile" id="mtool-host"><span class="mob-tool-ico">${inNative ? "📷" : "📱"}</span><span>${inNative ? "扫码换主机" : "装手机 App"}</span></button>
    </div>
  `);
  $("mtool-files")?.addEventListener("click", () => { closeModal(); openMobileRightDrawer("files"); });
  $("mtool-file")?.addEventListener("click", () => { closeModal(); $("btn-attach-file")?.click(); });
  $("mtool-skills")?.addEventListener("click", () => openSkillsManagerModal());
  $("mtool-live")?.addEventListener("click", () => { closeModal(); $("btn-live-call")?.click(); });
  $("mtool-right")?.addEventListener("click", () => { closeModal(); openMobileRightDrawer("diff"); });
  $("mtool-review")?.addEventListener("click", () => { closeModal(); setCrossReviewMode(!state.crossReviewMode); });
  $("mtool-room")?.addEventListener("click", () => openMobileRoomSheet());
  $("mtool-theme")?.addEventListener("click", () => { applyTheme(isLight ? "dark" : "light", { manual: true }); closeModal(); });
  $("mtool-host")?.addEventListener("click", () => {
    closeModal();
    if (inNative) {
      try { window.AetherNative?.openQrScanner?.() || window.AetherNative?.openHostSetup?.(); } catch {}
    } else {
      openAddToHomeScreenGuide();
    }
  });
}

function renderMobileControlsSummary() {
  const bar = $("mobile-controls-bar");
  if (!bar) return;
  const r = state.activeRoom;
  if (!r) {
    bar.innerHTML = "";
    return;
  }
  const expanded = Boolean($("controls-strip")?.classList.contains("mobile-expanded"));
  const mems = r.members || [];
  const chips = [];
  if (mems.includes("codex")) {
    const m = (r.codex_model || "codex").replace(/^gpt-/, "GPT-").slice(0, 14);
    const e = r.codex_effort || "medium";
    chips.push(`Codex · ${m} · ${e}`);
  }
  if (mems.includes("antigravity")) {
    const m = (r.agy_model || "gemini").replace(/^gemini-/, "G").slice(0, 12);
    const e = r.agy_effort || "high";
    chips.push(`Agy · ${m} · ${e}`);
  }
  for (const id of mems) {
    if (id === "codex" || id === "antigravity") continue;
    const cfg = state.engines?.[id];
    const m = (cfg?.model || agentMeta(id).name).slice(0, 14);
    chips.push(`${agentMeta(id).name} · ${m}`);
  }
  bar.innerHTML = `
    <button type="button" class="mob-ctrl-chip ${expanded ? "active" : ""}" id="btn-mob-ctrl-toggle">
      <span>⚙️ 模型与权限 ${expanded ? "▴" : "▾"}</span>
    </button>
    ${chips.map((txt) => `<button type="button" class="mob-ctrl-chip" data-mob-ctrl-open="1">${escapeHtml(txt)}</button>`).join("")}
  `;
  const toggleFn = () => {
    const strip = $("controls-strip");
    if (!strip) return;
    strip.classList.toggle("mobile-expanded");
    renderMobileControlsSummary();
  };
  $("btn-mob-ctrl-toggle")?.addEventListener("click", toggleFn);
  bar.querySelectorAll("[data-mob-ctrl-open]").forEach((b) => b.addEventListener("click", toggleFn));
}

function isNativeMobileApp() {
  try {
    if (window.AetherNative && typeof window.AetherNative.isNativeApp === "function" && window.AetherNative.isNativeApp()) {
      return true;
    }
  } catch {}
  return /AetherMobileApp/i.test(navigator.userAgent || "");
}

function getMobilePairUrl() {
  const st = state.remoteStatus || {};
  if (st.pair_url && !/127\.0\.0\.1|localhost/i.test(st.pair_url)) {
    const curOrigin = location.origin;
    if (curOrigin && !/127\.0\.0\.1|localhost/i.test(curOrigin)) {
      const mPath = String(st.pair_url).match(/\/p\/([^/?#]+)/);
      if (mPath) return `${curOrigin}/p/${mPath[1]}`;
      const mQuery = String(st.pair_url).match(/[?&]pair=([^&]+)/);
      if (mQuery) return `${curOrigin}/p/${mQuery[1]}`;
    }
    return st.pair_url;
  }
  return st.pair_url || location.href;
}

function utf8ToHex(str) {
  try {
    const bytes = new TextEncoder().encode(String(str || ""));
    let out = "";
    for (let i = 0; i < bytes.length; i++) {
      out += bytes[i].toString(16).padStart(2, "0");
    }
    return out;
  } catch {
    return "";
  }
}

function getAndroidDeepLinkUrl() {
  const u = getMobilePairUrl();
  const h = utf8ToHex(u);
  return h ? `aether://connect?url=${encodeURIComponent(u)}&h=${h}` : `aether://connect?url=${encodeURIComponent(u)}`;
}

function renderMobileAppBanner() {
  const el = $("mobile-app-banner");
  if (!el) return;
  const isStandalone = window.matchMedia?.("(display-mode: standalone)")?.matches || window.navigator.standalone === true;
  if (!isMobileViewport() || isNativeMobileApp() || isStandalone || sessionStorage.getItem("aether_hide_app_banner") === "1") {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }
  const ua = navigator.userAgent || "";
  const isIOS = /iPhone|iPad|iPod/i.test(ua);
  const isAndroid = /Android/i.test(ua);
  const apkReady = Boolean(state.remoteStatus?.android_apk_available);

  const apkVer = String(state.remoteStatus?.android_apk_version || state.platform?.version || "latest");
  const verTag = escapeHtml(apkVer);
  const apkUrl = `/api/remote/download/android?v=${encodeURIComponent(apkVer)}&t=${Date.now()}`;
  const apkFile = `Aether-Android-v${verTag}.apk`;

  if (isAndroid && apkReady) {
    el.classList.remove("hidden");
    el.innerHTML = `
      <div class="mobile-app-banner-left">
        <img class="mobile-app-banner-icon" src="/static/icon-192.png" alt="星屿" />
        <span class="mobile-app-banner-txt">星屿安卓独立 App · 全屏免浏览器</span>
      </div>
      <div class="mobile-app-banner-acts">
        <a class="mini-btn" href="${apkUrl}" download="${apkFile}" style="text-decoration:none;display:inline-flex;align-items:center">下载安装</a>
        <a class="mini-btn ghost" id="btn-banner-open-app" href="${escapeHtml(getAndroidDeepLinkUrl())}" style="text-decoration:none;display:inline-flex;align-items:center">打开 App</a>
        <button type="button" class="mobile-app-banner-close" id="btn-banner-close" title="暂不提示">×</button>
      </div>
    `;
  } else if (isIOS) {
    el.classList.remove("hidden");
    el.innerHTML = `
      <div class="mobile-app-banner-left">
        <img class="mobile-app-banner-icon" src="/static/icon-192.png" alt="星屿" />
        <span class="mobile-app-banner-txt">安装「星屿」全屏桌面 App</span>
      </div>
      <div class="mobile-app-banner-acts">
        <button type="button" class="mini-btn" id="btn-banner-ios-install">一键安装</button>
        <button type="button" class="mobile-app-banner-close" id="btn-banner-close" title="暂不提示">×</button>
      </div>
    `;
  } else {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }

  $("btn-banner-close")?.addEventListener("click", () => {
    try { sessionStorage.setItem("aether_hide_app_banner", "1"); } catch {}
    el.classList.add("hidden");
  });
  $("btn-banner-ios-install")?.addEventListener("click", openAddToHomeScreenGuide);
  $("btn-banner-open-app")?.addEventListener("click", () => {
    copyTextToClipboard(getMobilePairUrl()).catch(() => {});
  });
}

function openAddToHomeScreenGuide() {
  const ua = navigator.userAgent || "";
  const isIOS = /iPhone|iPad|iPod/i.test(ua);
  const isAndroid = /Android/i.test(ua);
  const isStandalone = window.matchMedia?.("(display-mode: standalone)")?.matches || window.navigator.standalone === true;
  const apkReady = Boolean(state.remoteStatus?.android_apk_available);
  const apkKb = Math.max(50, Math.round((state.remoteStatus?.android_apk_size || 90000) / 1024));
  const pairUrl = getMobilePairUrl();
  const deepLink = getAndroidDeepLinkUrl();

  let bodyHtml = "";
  if (isNativeMobileApp() || isStandalone) {
    bodyHtml = `<div class="pwa-step-card"><span class="pwa-step-badge">已安装独立版</span><br/>您当前已经在「星屿 · Aether」全屏独立应用中运行！</div>`;
  } else if (isAndroid || (!isIOS && apkReady)) {
    const apkVer = String(state.remoteStatus?.android_apk_version || state.platform?.version || "latest");
    const verTxt = escapeHtml(apkVer);
    bodyHtml = `
      <div class="pwa-step-card" style="display:flex;flex-direction:column;gap:10px">
        <div>
          <span class="pwa-step-badge">推荐 · 真原生安卓独立 App（v${verTxt} · 约 ${apkKb} KB）</span><br/>
          像 ChatGPT / Gemini 手机 App 一样独立全屏运行，彻底告别浏览器地址栏与底部广告栏，内置原生扫码直连，且界面自动随电脑端热更！
        </div>
        ${apkReady
          ? `<a href="/api/remote/download/android?v=${encodeURIComponent(apkVer)}&t=${Date.now()}" download="Aether-Android-v${verTxt}.apk" class="pwa-action-btn primary"><span>⬇️ 第 1 步：下载并安装「星屿」安卓 App (v${verTxt})</span><span class="pwa-action-arrow">›</span></a>`
          : `<div class="muted-text">当前电脑尚未内置 APK，请将电脑端星屿更新至最新版</div>`}
        <a href="${escapeHtml(deepLink)}" id="btn-guide-open-native" class="pwa-action-btn accent"><span>🚀 第 2 步：已装好，一键唤起星屿 App 自动绑定</span><span class="pwa-action-arrow">›</span></a>
        <button type="button" id="btn-guide-copy-pair" class="pwa-action-btn outline"><span>📋 复制配对链接（打开 App 时会自动识别剪贴板）</span><span class="pwa-action-arrow">›</span></button>
      </div>
      <div class="muted-text" style="margin-top:8px;line-height:1.55">
        小贴士：安卓下载完成后直接点「安装」；若系统提示「未知来源应用」，允许本次安装即可。装完后点上面「第 2 步」按钮（或直接在 App 内点「📷 扫码直连」），以后每次点桌面「星屿」图标秒进工作台！
      </div>
    `;
  } else if (isIOS) {
    bodyHtml = `
      <div class="pwa-step-card" style="display:flex;flex-direction:column;gap:10px">
        <div>
          <span class="pwa-step-badge">推荐 · iPhone / iPad 一键全屏桌面 App</span><br/>
          通过苹果官方 Web Clip 描述文件生成独立桌面图标，打开无 Safari 地址栏与底部栏，并自动携带配对凭证直连您的电脑主机。
        </div>
        <a href="/api/remote/download/ios.mobileconfig" class="pwa-action-btn primary"><span>🍎 一键下载「星屿」iOS 桌面应用配置</span><span class="pwa-action-arrow">›</span></a>
        <div style="font-size:12px;color:var(--text-secondary);line-height:1.55">
          <strong>安装步骤（10 秒）：</strong><br/>
          1. 点击上方按钮并点「允许」下载描述文件；<br/>
          2. 打开 iPhone / iPad <strong>设置</strong> → 点击顶部的 <strong>「已下载描述文件」</strong> → 右上角点 <strong>「安装」</strong>，桌面立刻出现全屏「星屿」应用！
        </div>
      </div>
      <div class="muted-text" style="margin-top:8px;line-height:1.5">
        备选方式：在 Safari 底部点「分享 ⬆️」→「添加到主屏幕」也可添加。
      </div>
    `;
  } else {
    bodyHtml = `
      <div class="pwa-step-card">
        <span class="pwa-step-badge">手机 / 平板安装独立 App</span><br/>
        • <strong>Android 手机 / 平板</strong>：用手机扫码进入后，点击顶部「下载安装」即可安装约 ${apkKb} KB 的原生「星屿」独立 APK；<br/>
        • <strong>iPhone / iPad</strong>：用 Safari 扫码进入后，点「一键安装」下载官方全屏描述文件即可生成桌面图标。
      </div>
    `;
  }

  openModal("安装「星屿」手机 / 平板独立 App", `
    ${bodyHtml}
    <div class="modal-footer">
      <button type="button" id="btn-pwa-guide-ok" class="mini-btn ghost">关闭</button>
    </div>
  `);
  $("btn-pwa-guide-ok")?.addEventListener("click", closeModal);
  $("btn-guide-copy-pair")?.addEventListener("click", async () => {
    await copyTextToClipboard(pairUrl);
    showToast("已复制配对链接，打开星屿 App 会自动识别连接");
  });
  $("btn-guide-open-native")?.addEventListener("click", () => {
    copyTextToClipboard(pairUrl).catch(() => {});
  });
}

function openMobileMoreSheet() {
  const r = state.activeRoom;
  const isGroup = Boolean(r && (r.members || []).length > 1);
  const curCollab = r?.collab_mode === "relay" ? "接力串联" : "自然并行";
  const curShareMap = { facts: "纯净 · 同步态势", digest: "思绪摘要共享", off: "完全隔离" };
  const curShare = curShareMap[r?.thought_share || "facts"] || "纯净 · 同步态势";
  const isLight = document.body.classList.contains("light");
  const inNative = isNativeMobileApp();

  openModal("更多功能与设置", `
    <div class="mob-sheet-list">
      ${inNative ? `
      <button type="button" class="mob-sheet-btn highlight" id="mob-act-scan">
        <div><strong>📷 扫码连接 / 切换电脑</strong><div class="mob-sheet-sub">直接对准电脑端「星屿」二维码秒连</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-host">
        <div><strong>🔄 手动输入或更换主机地址</strong><div class="mob-sheet-sub">粘贴局域网或公网配对链接</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-app-update">
        <div><strong>⬇️ 检查手机 App 更新</strong><div class="mob-sheet-sub">有新版时直接在 App 内下载并一键覆盖安装</div></div>
        <span>›</span>
      </button>` : `
      <button type="button" class="mob-sheet-btn highlight" id="mob-act-pwa">
        <div><strong>📱 下载安装「星屿」手机独立 App</strong><div class="mob-sheet-sub">安卓直装原生 APK / iPhone 全屏桌面图标</div></div>
        <span>›</span>
      </button>`}
      ${isGroup ? `
      <button type="button" class="mob-sheet-btn" id="mob-act-collab">
        <div><strong>协作方式</strong><div class="mob-sheet-sub">当前：${escapeHtml(curCollab)}（点此切换）</div></div>
        <span>⇄</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-share">
        <div><strong>思考与态势共享</strong><div class="mob-sheet-sub">当前：${escapeHtml(curShare)}（点此轮换）</div></div>
        <span>⇄</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-review">
        <div><strong>${state.crossReviewMode ? "退出交叉评审模式" : "✓ 开启交叉评审模式"}</strong><div class="mob-sheet-sub">只读盲评找漏洞，互不干扰</div></div>
        <span>›</span>
      </button>` : ""}
      <button type="button" class="mob-sheet-btn" id="mob-act-inbox">
        <div><strong>🔔 任务提醒收件箱</strong><div class="mob-sheet-sub">查看任务完成、审批请求与自动切号动态${(state.inbox?.unread_count || 0) > 0 ? `（${state.inbox.unread_count} 条未读）` : ""}</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-skills">
        <div><strong>✨ 跨引擎 / 技能指令库</strong><div class="mob-sheet-sub">一键调用或自定义全引擎通用工作流模板</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-hosts">
        <div><strong>🌐 多主机通讯录切换</strong><div class="mob-sheet-sub">在多台电脑 / 云服务器主机之间一键切换</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-invite">
        <div><strong>+ 邀请 / 管理群成员</strong><div class="mob-sheet-sub">中途拉入或移出智能体伙伴</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-search">
        <div><strong>🔍 搜索 / 切换会话</strong><div class="mob-sheet-sub">快速定位历史群聊与单聊</div></div>
        <span>›</span>
      </button>
      <button type="button" class="mob-sheet-btn" id="mob-act-theme">
        <div><strong>${isLight ? "🌙 切换为暗夜主题" : "☀️ 切换为浅色主题"}</strong><div class="mob-sheet-sub">护眼 Obsidian / 素纸 Paper</div></div>
        <span>›</span>
      </button>
    </div>
  `);

  $("mob-act-scan")?.addEventListener("click", () => {
    closeModal();
    try {
      if (window.AetherNative?.openQrScanner) {
        window.AetherNative.openQrScanner();
      } else {
        window.AetherNative?.openHostSetup?.();
      }
    } catch {}
  });
  $("mob-act-host")?.addEventListener("click", () => {
    closeModal();
    try { window.AetherNative?.openHostSetup?.(); } catch {}
  });
  $("mob-act-app-update")?.addEventListener("click", () => {
    closeModal();
    try {
      if (window.AetherNative?.checkAppUpdate) {
        window.AetherNative.checkAppUpdate();
      } else {
        showToast("当前旧版 App 暂不支持内置更新，请先通过扫码页升级至 v2.9.0", 4000);
      }
    } catch {}
  });
  $("mob-act-pwa")?.addEventListener("click", () => openAddToHomeScreenGuide());
  $("mob-act-inbox")?.addEventListener("click", () => openInboxModal());
  $("mob-act-skills")?.addEventListener("click", () => openSkillsManagerModal());
  $("mob-act-hosts")?.addEventListener("click", () => openMultiHostModal());
  $("mob-act-invite")?.addEventListener("click", () => openInviteMemberModal());
  $("mob-act-search")?.addEventListener("click", () => openQuickSearchModal());
  $("mob-act-theme")?.addEventListener("click", () => {
    applyTheme(isLight ? "dark" : "light", { manual: true });
    closeModal();
  });
  $("mob-act-review")?.addEventListener("click", () => {
    closeModal();
    if (isMobileViewport()) closeMobileDrawer();
    setCrossReviewMode(!state.crossReviewMode);
  });
  $("mob-act-collab")?.addEventListener("click", async () => {
    if (!state.activeRoomId || !r) return;
    const next = r.collab_mode === "relay" ? "natural" : "relay";
    r.collab_mode = next;
    renderHeaderModeControls(true, next, r.thought_share || "facts");
    renderRelayOrderBar();
    await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ collab_mode: next, emit_divider: false }) });
    showToast(`已切换为「${next === "relay" ? "接力串联" : "自然并行"}」`);
    closeModal();
  });
  $("mob-act-share")?.addEventListener("click", async () => {
    if (!state.activeRoomId || !r) return;
    const order = ["facts", "digest", "off"];
    const next = order[(order.indexOf(r.thought_share || "facts") + 1) % order.length];
    r.thought_share = next;
    renderHeaderModeControls(true, r.collab_mode || "natural", next);
    await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ thought_share: next, emit_divider: false }) });
    showToast(`思考共享已切换为「${curShareMap[next]}」`);
    closeModal();
  });
}

// Android physical / gesture Back button handler (invoked by Aether-Android.apk)
window.__aetherHandleBack = function () {
  if (!$("modal-backdrop")?.classList.contains("hidden")) {
    closeModal();
    return true;
  }
  if ($("app")?.classList.contains("mobile-drawer-open") || (isMobileViewport() && !$("app")?.classList.contains("right-collapsed"))) {
    closeMobileDrawer();
    return true;
  }
  if ($("controls-strip")?.classList.contains("mobile-expanded")) {
    $("controls-strip").classList.remove("mobile-expanded");
    renderMobileControlsSummary();
    return true;
  }
  return false;
};

function syncWorktreeToggleBtn() {
  const btn = $("btn-worktree-toggle");
  const lbl = $("wt-toggle-label");
  if (!btn || !lbl) return;
  const info = state.worktreesInfo || {};
  const enabled = Boolean(state.activeRoom?.worktree_mode);
  const canUse = Boolean(info.is_git && info.has_head);
  btn.classList.toggle("active", enabled);
  btn.classList.toggle("unavailable", !canUse && !enabled);
  lbl.textContent = enabled ? "分支隔离已开" : "分支隔离";
  if (!info.is_git) {
    btn.title = "当前目录不是 Git 仓库，切换到 Git 仓库后即可开启多伙伴分支隔离 (Worktree)";
  } else if (!info.has_head) {
    btn.title = "当前 Git 仓库暂无初始 commit，提交一次后即可开启多伙伴分支隔离";
  } else if (enabled) {
    btn.title = "已开启 Git Worktree 隔离：同席伙伴各自在独立分支并行改代码（点击可切回共享工作区）";
  } else {
    btn.title = "点击开启 Git Worktree 分支隔离：同席伙伴各自在独立分支目录并行改代码，绝不互相覆盖";
  }
}

async function toggleWorktreeMode() {
  const r = state.activeRoom;
  if (!r) return;
  const btn = $("btn-worktree-toggle");
  const next = !Boolean(r.worktree_mode);
  const restore = setBtnLoading(btn, next ? "开启中…" : "关闭中…");
  try {
    const res = await api(`/api/rooms/${r.id}`, {
      method: "PATCH",
      body: JSON.stringify({ worktree_mode: next, emit_divider: true }),
    });
    if (res.room) state.activeRoom = res.room;
    await refreshRoomWorktrees();
    showToast(next ? "🌿 已开启 Git Worktree 分支隔离：各伙伴将在独立分支目录并行修改" : "已切回共享工作区模式", 3200);
  } catch (err) {
    showToast(err.message || "切换分支隔离失败", 4000);
  } finally {
    restore();
    syncWorktreeToggleBtn();
  }
}

async function refreshRoomWorktrees() {
  if (!state.activeRoomId) return;
  try {
    const info = await api(`/api/rooms/${state.activeRoomId}/worktrees`);
    state.worktreesInfo = info;
    if (state.activeRoom) state.activeRoom.worktree_mode = Boolean(info.worktree_mode);
    const ids = (info.worktrees || []).map((w) => w.id);
    if (!ids.includes(state.activeWorktreeTarget)) {
      state.activeWorktreeTarget = "main";
    }
    syncWorktreeToggleBtn();
    renderWorktreeSwitcher();
    syncTerminalTargets();
  } catch {}
}

function renderWorktreeSwitcher() {
  const bar = $("wt-switcher-bar");
  const mergeBtn = $("btn-wt-merge");
  const discBtn = $("btn-wt-discard");
  if (!bar) return;
  const wts = state.worktreesInfo?.worktrees || [];
  if (wts.length <= 1) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    mergeBtn?.classList.add("hidden");
    discBtn?.classList.add("hidden");
    return;
  }
  bar.classList.remove("hidden");
  bar.innerHTML = wts.map((w) => {
    const active = w.id === state.activeWorktreeTarget;
    const cnt = Number(w.dirty_count || 0) + Number(w.ahead_count || 0);
    const badge = cnt > 0 ? `<span class="wt-badge">${cnt}</span>` : "";
    return `<button type="button" class="wt-pill ${active ? "active" : ""}" data-wt-target="${escapeHtml(w.id)}" title="分支：${escapeHtml(w.branch)} · 目录：${escapeHtml(w.path)}"><span>${escapeHtml(w.label)}</span>${badge}</button>`;
  }).join("");
  bar.querySelectorAll("[data-wt-target]").forEach((btn) => {
    btn.onclick = () => {
      state.activeWorktreeTarget = btn.dataset.wtTarget || "main";
      state.openDiffNoteKey = null;
      renderWorktreeSwitcher();
      refreshGitDiff();
    };
  });
  const isAgentWt = state.activeWorktreeTarget !== "main";
  mergeBtn?.classList.toggle("hidden", !isAgentWt);
  discBtn?.classList.toggle("hidden", !isAgentWt);
}

async function mergeActiveWorktree() {
  if (!state.activeRoomId || state.activeWorktreeTarget === "main") return;
  const eng = state.activeWorktreeTarget;
  const btn = $("btn-wt-merge");
  const restore = setBtnLoading(btn, "合并中…");
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/worktrees/${encodeURIComponent(eng)}/merge`, {
      method: "POST",
      body: JSON.stringify({ cleanup_after: false }),
    });
    showToast(res.message || "已安全合并回主分支！", 4000);
    await refreshRoomWorktrees();
    await refreshGitDiff();
  } catch (err) {
    showToast(`合并失败：${err.message || err}`, 5000);
  } finally {
    restore();
  }
}

async function discardActiveWorktree() {
  if (!state.activeRoomId || state.activeWorktreeTarget === "main") return;
  const eng = state.activeWorktreeTarget;
  const btn = $("btn-wt-discard");
  const restore = setBtnLoading(btn, "清理中…");
  try {
    await api(`/api/rooms/${state.activeRoomId}/worktrees/${encodeURIComponent(eng)}`, { method: "DELETE" });
    state.activeWorktreeTarget = "main";
    showToast(`已清理 ${agentMeta(eng).name} 的隔离分支与目录`);
    await refreshRoomWorktrees();
    await refreshGitDiff();
  } catch (err) {
    showToast(`清理失败：${err.message || err}`, 4200);
  } finally {
    restore();
  }
}

function parseUnifiedDiffBlocks(diffText) {
  const files = [];
  let cur = null;
  let oldLn = 0;
  let newLn = 0;
  for (const raw of String(diffText || "").split("\n")) {
    if (raw.startsWith("diff --git ")) {
      const m = raw.match(/^diff --git a\/(.+?) b\/(.+)$/);
      cur = { path: m ? m[2] : raw.slice(11).trim(), added: 0, removed: 0, lines: [] };
      files.push(cur);
      continue;
    }
    if (!cur) continue;
    if (raw.startsWith("index ") || raw.startsWith("--- ") || raw.startsWith("+++ ") || raw.startsWith("new file mode") || raw.startsWith("deleted file mode")) {
      continue;
    }
    if (raw.startsWith("@@ ")) {
      const hm = raw.match(/@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      oldLn = hm ? Number(hm[1]) : 1;
      newLn = hm ? Number(hm[2]) : 1;
      cur.lines.push({ kind: "hunk", text: raw, ln: "" });
      continue;
    }
    if (raw.startsWith("+")) {
      cur.added += 1;
      cur.lines.push({ kind: "add", text: raw, ln: newLn });
      newLn += 1;
    } else if (raw.startsWith("-")) {
      cur.removed += 1;
      cur.lines.push({ kind: "del", text: raw, ln: oldLn });
      oldLn += 1;
    } else {
      cur.lines.push({ kind: "ctx", text: raw, ln: newLn });
      oldLn += 1;
      newLn += 1;
    }
  }
  return files;
}

function renderDiffNotesBar() {
  const bar = $("diff-notes-bar");
  if (!bar) return;
  const notes = state.diffNotes || [];
  if (!notes.length) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  const mems = state.activeRoom?.members || [];
  const defaultTarget = state.activeWorktreeTarget !== "main" && mems.includes(state.activeWorktreeTarget)
    ? state.activeWorktreeTarget
    : "all";
  const opts = [
    ...(mems.length > 1 ? [`<option value="all" ${defaultTarget === "all" ? "selected" : ""}>发给全员</option>`] : []),
    ...mems.map((id) => `<option value="${escapeHtml(id)}" ${defaultTarget === id ? "selected" : ""}>@${escapeHtml(agentMeta(id).name)}</option>`),
  ].join("");

  bar.classList.remove("hidden");
  bar.innerHTML = `
    <div class="diff-notes-head">
      <strong>待发送行级批注（${notes.length} 条）</strong>
      <div style="display:flex;align-items:center;gap:5px">
        <select id="diff-notes-target" class="ghost-select">${opts}</select>
        <button type="button" id="btn-diff-send-notes" class="mini-btn">一键发去修改</button>
        <button type="button" id="btn-diff-clear-notes" class="mini-btn ghost">清空</button>
      </div>
    </div>
    <div class="diff-notes-list">
      ${notes.map((n, idx) => `
        <div class="diff-note-pill">
          <span class="diff-note-loc">${escapeHtml(n.file)}:${escapeHtml(n.line)}</span>
          <span class="diff-note-body">${escapeHtml(n.comment)}</span>
          <button type="button" class="diff-note-del" data-del-diff-note="${idx}" title="移除批注">×</button>
        </div>`).join("")}
    </div>
  `;
  bar.querySelectorAll("[data-del-diff-note]").forEach((b) => {
    b.onclick = () => {
      state.diffNotes.splice(Number(b.dataset.delDiffNote), 1);
      renderDiffNotesBar();
    };
  });
  $("btn-diff-clear-notes").onclick = () => {
    state.diffNotes = [];
    renderDiffNotesBar();
  };
  $("btn-diff-send-notes").onclick = () => sendDiffNotesToChat();
}

function sendDiffNotesToChat() {
  const notes = state.diffNotes || [];
  if (!notes.length) return;
  const target = $("diff-notes-target")?.value || "all";
  const mentionMap = { codex: "@Codex", antigravity: "@Antigravity", claude: "@Claude", muse: "@Muse", deepseek: "@DeepSeek", doubao: "@豆包" };
  const prefix = target !== "all" && mentionMap[target] ? `${mentionMap[target]} ` : "";
  const branchTag = state.activeWorktreeTarget !== "main" ? `（针对 ${agentMeta(state.activeWorktreeTarget).name} 分支 Diff）` : "";
  const lines = [
    `${prefix}请按以下行级代码评审批注逐条修改${branchTag}：`,
    ...notes.map((n, i) => `${i + 1}. \`${n.file}:${n.line}\` — ${n.comment}${n.code ? `\n   > \`${n.code.trim().slice(0, 120)}\`` : ""}`),
  ];
  const inp = $("composer-input");
  inp.value = lines.join("\n");
  state.diffNotes = [];
  renderDiffNotesBar();
  autoGrowInput();
  inp.focus();
  showToast("已将行级批注填入输入框，确认后按 Enter 发送", 2800);
}

function renderInteractiveDiff(diffText) {
  const host = $("diff-review-host");
  const legacyPre = $("git-diff-box");
  if (legacyPre) legacyPre.textContent = diffText || "（暂无 diff）";
  if (!host) return;
  const files = parseUnifiedDiffBlocks(diffText);
  if (!files.length) {
    host.innerHTML = `<div class="muted-text" style="padding:12px;text-align:center">${diffText ? escapeHtml(diffText.slice(0, 400)) : "（暂无代码 diff · 点击任意代码行左侧「+」即可添加行级批注）"}</div>`;
    renderDiffNotesBar();
    return;
  }
  const notedKeys = new Set((state.diffNotes || []).map((n) => `${n.file}:${n.line}`));
  host.innerHTML = files.map((f, fi) => {
    const bodyHtml = f.lines.slice(0, 400).map((ln, li) => {
      if (ln.kind === "hunk") {
        return `<div class="diff-line hunk">${escapeHtml(ln.text)}</div>`;
      }
      const key = `${f.path}:${ln.ln}`;
      const hasNote = notedKeys.has(key);
      const isOpen = state.openDiffNoteKey === `${fi}:${li}`;
      const composerHtml = isOpen
        ? `<div class="diff-inline-box">
             <input type="text" id="diff-inline-input" placeholder="输入对该行 (${escapeHtml(key)}) 的修改意见，按 Enter 添加…" />
             <button type="button" class="mini-btn" id="btn-diff-inline-ok">添加</button>
             <button type="button" class="mini-btn ghost" id="btn-diff-inline-cancel">取消</button>
           </div>`
        : "";
      return `
        <div class="diff-line ${ln.kind} ${hasNote ? "has-note" : ""}">
          <span class="diff-ln">${escapeHtml(ln.ln)}</span>
          <button type="button" class="diff-add-btn" data-dfile="${escapeHtml(f.path)}" data-dln="${escapeHtml(ln.ln)}" data-dkey="${fi}:${li}" data-dcode="${escapeHtml(ln.text)}" title="对该行添加代码评审批注">+</button>
          <span class="diff-code">${escapeHtml(ln.text)}</span>
        </div>${composerHtml}`;
    }).join("");
    return `
      <div class="diff-file-card">
        <div class="diff-file-head">
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${escapeHtml(f.path)}">${escapeHtml(f.path)}</span>
          <span class="diff-file-stats"><span class="diff-stat-add">+${f.added}</span><span class="diff-stat-del">-${f.removed}</span></span>
        </div>
        <div class="diff-lines">${bodyHtml}</div>
      </div>`;
  }).join("");

  host.querySelectorAll(".diff-add-btn").forEach((btn) => {
    btn.onclick = () => {
      const k = btn.dataset.dkey;
      state.openDiffNoteKey = state.openDiffNoteKey === k ? null : k;
      state._pendingDiffLine = { file: btn.dataset.dfile, line: btn.dataset.dln, code: btn.dataset.dcode || "" };
      renderInteractiveDiff(diffText);
      const inp = $("diff-inline-input");
      if (inp) inp.focus();
    };
  });
  const okBtn = $("btn-diff-inline-ok");
  const cancelBtn = $("btn-diff-inline-cancel");
  const inlineInp = $("diff-inline-input");
  const commitInline = () => {
    const comment = (inlineInp?.value || "").trim();
    if (!comment || !state._pendingDiffLine) return;
    state.diffNotes.push({ ...state._pendingDiffLine, comment });
    state.openDiffNoteKey = null;
    renderInteractiveDiff(diffText);
    renderDiffNotesBar();
  };
  if (okBtn) okBtn.onclick = commitInline;
  if (cancelBtn) cancelBtn.onclick = () => { state.openDiffNoteKey = null; renderInteractiveDiff(diffText); };
  if (inlineInp) {
    inlineInp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); commitInline(); }
      else if (e.key === "Escape") { state.openDiffNoteKey = null; renderInteractiveDiff(diffText); }
    });
  }
  renderDiffNotesBar();
}

async function refreshGitDiff() {
  if (!state.activeRoomId) return;
  const btn = $("btn-refresh-diff");
  const startedAt = Date.now();
  if (btn) {
    btn.classList.add("refreshing");
    btn.disabled = true;
  }
  try {
    const tgt = encodeURIComponent(state.activeWorktreeTarget || "main");
    const res = await api(`/api/rooms/${state.activeRoomId}/git?target=${tgt}`);
    const brLabel = res.branch ? `（${res.branch}）` : "";
    $("diff-status-summary").textContent = res.is_git
      ? `${res.target === "main" ? "主工作区" : `${agentMeta(res.target).name} 隔离分支`}${brLabel}`
      : "当前目录非 Git 仓库";
    $("git-status-box").textContent = res.status || "（工作区干净）";
    renderInteractiveDiff(res.diff || "");
  } catch {
  } finally {
    const elapsed = Date.now() - startedAt;
    if (elapsed < 360) {
      await new Promise((resolve) => setTimeout(resolve, 360 - elapsed));
    }
    if (btn) {
      btn.classList.remove("refreshing");
      btn.disabled = false;
    }
  }
}

// ---------- Right-Panel Workspace Terminal ----------

function syncTerminalTargets() {
  const sel = $("term-target-sel");
  if (!sel) return;
  const cur = sel.value || "main";
  const wts = state.worktreesInfo?.worktrees || [];
  if (wts.length <= 1) {
    sel.innerHTML = `<option value="main">主工作区</option>`;
    return;
  }
  sel.innerHTML = wts.map((w) => `<option value="${escapeHtml(w.id)}" ${w.id === cur ? "selected" : ""}>${escapeHtml(w.label)}</option>`).join("");
}

function renderTerminalOutput(text) {
  const box = $("term-output");
  if (!box) return;
  state.termRawText = text;
  box.textContent = text || "（在此可直接运行 git / pytest / npm / python 等工作区命令，实时流式输出）";
  box.scrollTop = box.scrollHeight;
}

async function loadTerminalHistory() {
  if (!state.activeRoomId) return;
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/terminal`);
    state.termRunning = Boolean(res.running);
    $("btn-term-stop")?.classList.toggle("hidden", !state.termRunning);
    const parts = [];
    for (const e of res.entries || []) {
      if (e.type === "cmd") parts.push(`\n$ [${e.target || "主工作区"}] ${e.command}\n`);
      else if (e.type === "out") parts.push(e.text || "");
      else if (e.type === "exit") parts.push(`[退出码 ${e.exit_code}]\n`);
    }
    renderTerminalOutput(parts.join("").trimStart());
  } catch {}
}

function handleTerminalEvent(ev) {
  let next = state.termRawText || "";
  if (ev.event === "start") {
    state.termRunning = true;
    $("btn-term-stop")?.classList.remove("hidden");
    next += (next ? "\n" : "") + `$ [${ev.target || "主工作区"}] ${ev.command}\n`;
  } else if (ev.event === "output") {
    next += ev.text || "";
  } else if (ev.event === "exit") {
    state.termRunning = false;
    $("btn-term-stop")?.classList.add("hidden");
    next += `[退出码 ${ev.exit_code}]\n`;
  }
  if (next.length > 60000) next = next.slice(-50000);
  renderTerminalOutput(next);
}

async function runTerminalCommand() {
  const inp = $("term-input");
  const cmd = (inp?.value || "").trim();
  if (!cmd || !state.activeRoomId) return;
  const target = $("term-target-sel")?.value || "main";
  state.termCmdHistory.push(cmd);
  state.termCmdIdx = state.termCmdHistory.length;
  inp.value = "";
  const restore = setBtnLoading($("btn-term-run"), "执行中…");
  try {
    await api(`/api/rooms/${state.activeRoomId}/terminal/run`, {
      method: "POST",
      body: JSON.stringify({ command: cmd, target }),
    });
  } catch (err) {
    showToast(`命令启动失败：${err.message || err}`);
  } finally {
    restore();
  }
}

// ---------- Right-Panel Project Memory (MEMORY.md) ----------

async function loadWorkspaceMemory() {
  if (!state.activeRoomId) return;
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/memory`);
    const pathEl = $("mem-path");
    const ed = $("mem-editor");
    if (pathEl) {
      pathEl.textContent = res.exists ? `项目记忆（${res.char_count} 字）` : "项目长期记忆（MEMORY.md · 尚未创建）";
      pathEl.title = res.path || "";
    }
    if (ed) ed.value = res.content || "";
  } catch {}
}

async function saveWorkspaceMemory() {
  if (!state.activeRoomId) return;
  const btn = $("btn-mem-save");
  const content = $("mem-editor")?.value || "";
  const restore = setBtnLoading(btn, "保存中…");
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/memory`, {
      method: "PUT",
      body: JSON.stringify({ content }),
    });
    const pathEl = $("mem-path");
    if (pathEl) {
      pathEl.textContent = res.exists ? `项目记忆（${res.char_count} 字）` : "项目长期记忆（已清空）";
      pathEl.title = res.path || "";
    }
    showToast(res.exists ? "项目长期记忆已保存，同席伙伴将在新对话自动读取" : "项目记忆已清空");
  } catch (err) {
    showToast(`保存记忆失败：${err.message || err}`);
  } finally {
    restore();
  }
}

// ---------- Built-in Browser Design Mode (Element Picker) ----------

function loadBrowserPreviewUrl() {
  const frame = $("browser-frame");
  let url = ($("browser-url")?.value || "").trim();
  if (!url) {
    if (frame) {
      frame.src = "about:blank";
      frame.classList.add("is-blank");
    }
    return;
  }
  if (!/^https?:\/\//i.test(url)) {
    url = /^(?:localhost|127\.0\.0\.1|192\.168\.|10\.)/i.test(url) ? "http://" + url : "https://" + url;
    $("browser-url").value = url;
  }
  if (frame) frame.classList.remove("is-blank");
  if (state.designMode) {
    $("browser-frame").src = `/api/browser/proxy?url=${encodeURIComponent(url)}&design=1`;
  } else {
    $("browser-frame").src = url;
  }
}

function setDesignMode(enabled) {
  state.designMode = Boolean(enabled);
  $("btn-design-mode")?.classList.toggle("active", state.designMode);
  $("design-mode-banner")?.classList.toggle("hidden", !state.designMode);
  const frame = $("browser-frame");
  const url = ($("browser-url")?.value || "").trim();
  if (url) {
    if (state.designMode && !String(frame.src || "").includes("/api/browser/proxy")) {
      loadBrowserPreviewUrl();
    } else {
      try {
        frame.contentWindow?.postMessage({ type: "aether_design_toggle", enabled: state.designMode }, "*");
      } catch {}
    }
  }
}

function renderDesignPicksBar() {
  const bar = $("design-picks-bar");
  if (!bar) return;
  if (!state.designPicks.length) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }
  bar.classList.remove("hidden");
  bar.innerHTML = state.designPicks.map((p, idx) => `
    <span class="design-pick-pill" title="${escapeHtml(p.html || p.selector)}">
      <span>🎯 ${escapeHtml(p.selector)} (${escapeHtml(p.size || "")})</span>
      <button type="button" data-rm-dpick="${idx}" title="移除该元素">×</button>
    </span>`).join("");
  bar.querySelectorAll("[data-rm-dpick]").forEach((b) => {
    b.onclick = () => {
      state.designPicks.splice(Number(b.dataset.rmDpick), 1);
      renderDesignPicksBar();
    };
  });
}

function buildDesignPicksPrefix() {
  if (!state.designPicks.length) return "";
  return state.designPicks.map((p, i) => {
    const st = p.styles || {};
    const styleLine = [st.display, st.fontSize, st.color, st.backgroundColor, st.padding].filter(Boolean).join(" / ");
    return `[页面拾取元素 #${i + 1}] 页面: ${p.url || ""} | 选择器: \`${p.selector}\` (${p.size || ""})\n样式: ${styleLine}\nHTML: \`${(p.html || "").slice(0, 360)}\``;
  }).join("\n\n");
}

// ---------- Secure Remote & Mobile QR Pairing ----------

async function loadRemoteStatus(lite = false) {
  try {
    state.remoteStatus = await api(lite ? "/api/remote/status?lite=1" : "/api/remote/status");
    renderRemoteButton();
    renderMobileAppBanner();
  } catch {}
}

function renderRemoteButton() {
  const btn = $("btn-remote");
  if (!btn) return;
  const st = state.remoteStatus || {};
  const on = Boolean(st.enabled);
  const pubOn = Boolean(st.public_tunnel?.running);
  btn.classList.toggle("remote-on", on);
  btn.classList.toggle("remote-public", pubOn);
  if (pubOn) {
    btn.title = `公网随身穿透运行中（4G/5G/任意网络可用 · 已配对 ${st.active_devices || 0} 台设备）`;
  } else if (on) {
    btn.title = `局域网远程连入已开启（端口 ${st.port} · 已配对 ${st.active_devices || 0} 台设备）`;
  } else {
    btn.title = "远程与手机连入（支持局域网 / 一键公网穿透 4G·5G·任意网络随身掌控）";
  }
}

async function openRemoteAccessModal(silentRefresh = false) {
  if (!silentRefresh) await loadRemoteStatus();
  const st = state.remoteStatus || { enabled: false, port: 18766, lan_ips: [], mesh_ips: [], active_devices: 0 };
  const tunnel = st.public_tunnel || { state: "idle", running: false, download: {} };
  state.remoteModalOpen = true;

  if (!state.remoteTab) {
    state.remoteTab = (tunnel.running || tunnel.state === "downloading" || tunnel.state === "starting") ? "public" : "lan";
  }
  const tab = state.remoteTab;

  const fmtMb = (bytes) => `${(Number(bytes || 0) / (1024 * 1024)).toFixed(1)} MB`;
  const fmtSpeed = (bps) => {
    const n = Number(bps || 0);
    if (n <= 0) return "";
    return n >= 1024 * 1024 ? `${(n / (1024 * 1024)).toFixed(1)} MB/s` : `${(n / 1024).toFixed(0)} KB/s`;
  };

  const renderPairedDevicesBlock = () => {
    const devs = st.devices || [];
    const allowKick = !isRemoteWebClient();
    const onlineCnt = Number(st.online_devices ?? devs.filter((d) => d.online).length);
    const totalCnt = Number(st.active_devices || devs.length);
    const offlineCnt = Math.max(0, totalCnt - onlineCnt);
    const clearOffBtn = allowKick && offlineCnt > 0
      ? ` <button type="button" id="btn-clear-offline-devs" class="mini-btn ghost" style="padding:1px 7px;font-size:11px;margin-left:4px">清理离线 (${offlineCnt})</button>`
      : "";
    const header = `<div class="muted-text" style="display:flex;align-items:center;justify-content:center;gap:4px;flex-wrap:wrap"><span>实时在线：<strong style="color:${onlineCnt > 0 ? "var(--ok-dot,#1d9a64)" : "inherit"}">${onlineCnt}</strong> 台 · 已记忆免密：<strong>${totalCnt}</strong> 台${tab === "lan" ? ` · 端口 <code>${st.port}</code>${(st.lan_ips || []).length > 1 ? ` · IP：${escapeHtml(st.lan_ips.join(", "))}` : ""}` : ""}</span>${clearOffBtn}</div>`;
    if (!devs.length) return header;
    const chips = devs.map((d) => {
      const mode = d.connection_mode || "lan";
      const connLabel = d.connection_label || "";
      const isFixedTun = mode === "tunnel" && !d.ephemeral_tunnel;
      const isOnline = Boolean(d.online);
      const liveDot = isOnline
        ? `<span class="dev-live-dot on" title="实时在线"></span>`
        : `<span class="dev-live-dot off" title="当前已离线（30天免密记忆）"></span>`;
      const ipHint = d.ip ? ` · ${escapeHtml(d.ip)}` : "";
      const kickBtn = allowKick && d.sid_id
        ? `<button type="button" class="dev-kick-btn" data-kick-dev="${escapeHtml(d.sid_id)}" data-kick-label="${escapeHtml((d.label || "远程设备") + " · " + (connLabel || "局域网"))}" title="移除该已配对设备">×</button>`
        : "";
      return `<span class="device-chip ${isOnline ? "is-online" : "is-offline"}" title="${escapeHtml((d.label || "远程设备") + " [" + (connLabel || mode) + "]" + (isOnline ? " [实时在线]" : " [已离线]") + (d.ip ? ` (${d.ip})` : ""))}">${liveDot}${transportBadgeHtml(mode, connLabel, isFixedTun)}<span>${escapeHtml(d.label || "远程设备")}<span class="muted-text" style="font-size:10.5px">${ipHint}${isOnline ? "" : " · 离线"}</span></span>${kickBtn}</span>`;
    }).join("");
    return `${header}<div class="device-chip-list">${chips}</div>`;
  };

  const openOfficialLink = async (url) => {
    const target = String(url || "").trim();
    if (!target) return;
    if (!isRemoteWebClient()) {
      try {
        await api("/api/system/open-url", { method: "POST", body: JSON.stringify({ url: target }) });
        return;
      } catch {}
    }
    window.open(target, "_blank", "noopener,noreferrer");
  };

  const openTunnelGuideModal = (scope = "public") => {
    const isMeshGuide = scope === "mesh";
    const regUrl = tunnel.serveo_register_url || "https://console.serveo.net/ssh/keys";
    if (isMeshGuide) {
      openModal("📖 异地组网与自定义域名配置教程", `
        <div style="display:flex;flex-direction:column;gap:12px;font-size:12.5px;line-height:1.65">
          <div class="auth-panel" style="display:flex;flex-direction:column;gap:7px">
            <div style="font-weight:700;font-size:13.5px">方案 1 · EasyTier（国产开源免费 · 强推，国内 20~40ms）</div>
            <div class="muted-text" style="font-size:12px">
              针对国内宽带与手机 4G/5G 深度优化，点对点直连延迟极低、虚拟 IP 永久固定，支持多台手机和电脑同时连入互不冲突。
            </div>
            <div><strong>第 1 步：</strong>在主电脑和手机/其他电脑上安装 EasyTier，并加入同一个自定义网络名与密钥。</div>
            <div><strong>第 2 步：</strong>组网成功后，返回上一页直接点击自动识别出的 <code>10.144.144.x</code>（或手动填入主电脑的 EasyTier 虚拟 IP + 端口 <code>${st.port}</code>），点 <strong>「🔗 开启组网访问」</strong> 即可。</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px">
              <button type="button" class="mini-btn soft-primary" data-guide-url="https://easytier.cn/">前往 EasyTier 官网下载 ↗</button>
            </div>
          </div>

          <div class="auth-panel" style="display:flex;flex-direction:column;gap:7px">
            <div style="font-weight:700;font-size:13.5px">方案 2 · Tailscale / ZeroTier（跨平台虚拟内网）</div>
            <div><strong>第 1 步：</strong>在主电脑与手机/其他电脑上安装 Tailscale 或 ZeroTier 并登录同一账号（ZeroTier 需加入同一 Network ID 并勾选授权）。</div>
            <div><strong>第 2 步：</strong>返回上一页点击自动识别出的 <code>100.x.y.z</code>（Tailscale）或 <code>10.147.x.x</code>（ZeroTier）按钮，点 <strong>「🔗 开启组网访问」</strong>，后续永久固定不变。</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px">
              <button type="button" class="mini-btn ghost" data-guide-url="https://tailscale.com/download">下载 Tailscale ↗</button>
              <button type="button" class="mini-btn ghost" data-guide-url="https://www.zerotier.com/download/">下载 ZeroTier ↗</button>
            </div>
          </div>

          <div class="auth-panel" style="display:flex;flex-direction:column;gap:7px">
            <div style="font-weight:700;font-size:13.5px">方案 3 · 自有域名 / Cloudflare 永久固定隧道 Token</div>
            <div class="muted-text" style="font-size:12px">
              若已有自有域名，可在 Cloudflare Zero Trust 创建 Tunnel 指向 <code>http://127.0.0.1:${st.port}</code>，在上一页展开「☁️ Cloudflare 永久固定隧道 Token」填入域名和 Token 即可；也可直接填入自有反向代理的 <code>https://</code> 地址。
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px">
              <button type="button" class="mini-btn ghost" data-guide-url="https://one.dash.cloudflare.com/">打开 Cloudflare Zero Trust 控制台 ↗</button>
            </div>
          </div>
        </div>
        <div class="modal-footer" style="justify-content:flex-start">
          <button type="button" id="btn-guide-back" class="mini-btn">← 返回组网 / 自定义</button>
        </div>
      `);
    } else {
      openModal("📖 公网穿透详细配置教程", `
        <div style="display:flex;flex-direction:column;gap:12px;font-size:12.5px;line-height:1.65">
          <div class="auth-panel" style="display:flex;flex-direction:column;gap:5px">
            <div style="font-weight:700;font-size:13.5px">免配置临时线路 · Serveo 临时网址 / Tunnl.gg 临时网址</div>
            <div class="muted-text" style="font-size:12px">
              无需注册账号、无需填写任何密钥，直接选择线路后点 <strong>「🌍 开启此公网线路」</strong> 即可出码使用。单次开启期间网址固定，关闭重开后会分配新网址；多条公网线路可同时启用、互不干扰。
            </div>
          </div>

          <div class="auth-panel" style="display:flex;flex-direction:column;gap:7px">
            <div style="font-weight:700;font-size:13.5px">永久固定方案 1 · ngrok 免费永久静态域名（速度最快）</div>
            <div class="muted-text" style="font-size:12px">
              <strong>Authtoken 是什么？</strong>它<strong>不是账号 ID，也不是邮箱或域名</strong>，而是 ngrok 控制台左侧 <code>Your Authtoken</code> 页面里的一串约 49 位专属连接密钥（直接复制整条命令粘贴进来，星屿也会自动提取）。
            </div>
            <div><strong>第 1 步：</strong>免费注册 / 登录 ngrok（支持 Google 或 GitHub 登录）。</div>
            <div><strong>第 2 步：</strong>打开左侧 <strong>Your Authtoken</strong>，点 <code>Copy</code> 复制密钥，贴到星屿「ngrok Authtoken」框。</div>
            <div><strong>第 3 步：</strong>打开左侧 <strong>Domains</strong> → 点 <strong>Create Domain / + New Domain</strong>，免费领取 1 个永久固定域名（形如 <code>xxx.ngrok-free.app</code>），贴到星屿「ngrok 静态域名」框。</div>
            <div><strong>第 4 步：</strong>返回上一页点 <strong>「保存并开启」</strong>，以后每次开启网址永远固定不变，且已配对设备长期免密保留。</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px">
              <button type="button" class="mini-btn ghost" data-guide-url="https://dashboard.ngrok.com/signup">1. 注册/登录 ngrok ↗</button>
              <button type="button" class="mini-btn ghost" data-guide-url="https://dashboard.ngrok.com/get-started/your-authtoken">2. 复制 Authtoken ↗</button>
              <button type="button" class="mini-btn ghost" data-guide-url="https://dashboard.ngrok.com/domains">3. 领取免费域名 ↗</button>
            </div>
          </div>

          <div class="auth-panel" style="display:flex;flex-direction:column;gap:7px">
            <div style="font-weight:700;font-size:13.5px">永久固定方案 2 · Serveo 固定子域名（免下载 · 30 秒完成）</div>
            <div><strong>第 1 步：</strong>点击下方 <strong>「🔑 一键前往 Serveo 绑定本机密钥」</strong>（自动带入指纹，无需复制代码），用 Google 或 GitHub 登录确认一次即可。</div>
            <div><strong>第 2 步：</strong>返回上一页起一个<strong>不易重名</strong>的英文前缀（建议带数字，如 <code>昵称-aether88</code>），点 <strong>「保存并开启」</strong>，网址即永久固定为 <code>https://你的前缀.serveo.net</code>（不影响 Serveo 临时网址独立使用）。</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:2px">
              <button type="button" class="mini-btn soft-primary" data-guide-url="${escapeHtml(regUrl)}">🔑 一键前往 Serveo 绑定本机密钥 ↗</button>
              ${tunnel.ssh_public_key ? `<button type="button" id="btn-guide-copy-pub" class="mini-btn ghost">复制完整公钥（备用）</button>` : ""}
            </div>
          </div>
        </div>
        <div class="modal-footer" style="justify-content:flex-start">
          <button type="button" id="btn-guide-back" class="mini-btn">← 返回公网穿透</button>
        </div>
      `);
    }
    document.querySelectorAll("[data-guide-url]").forEach((b) => {
      b.addEventListener("click", () => openOfficialLink(b.dataset.guideUrl));
    });
    $("btn-guide-copy-pub")?.addEventListener("click", async () => {
      await copyTextToClipboard(tunnel.ssh_public_key || "");
      showToast("已复制本机 SSH 公钥");
    });
    $("btn-guide-back")?.addEventListener("click", () => openRemoteAccessModal(true));
  };

  const fixed24hBlock = !isRemoteWebClient()
    ? `
      <details id="fixed-24h-details" style="width:100%;margin-top:4px;border:1px solid var(--border-hairline);border-radius:10px;padding:8px 10px;background:var(--bg-surface)">
        <summary style="cursor:pointer;font-size:12px;font-weight:600;color:var(--text-primary);display:flex;align-items:center;justify-content:space-between;gap:6px">
          <span>⚡ 固定公网网址设置（ngrok / Serveo）${tunnel.ngrok_configured ? ` · 已配 ngrok` : (tunnel.serveo_subdomain ? ` · 已设 ${escapeHtml(tunnel.serveo_subdomain)}.serveo.net` : "")}</span>
        </summary>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:8px">
          <strong style="font-size:12px">1. ngrok 固定静态域名（最快）</strong>
          <button type="button" class="mini-btn ghost btn-open-tunnel-guide" data-guide-scope="public" style="padding:2px 8px;font-size:11.2px">📖 详细配置教程</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:6px;margin-top:6px">
          <input id="remote-ngrok-domain" class="auth-input" placeholder="ngrok 静态域名（如 xxx-xxx.ngrok-free.app，可选）" value="${escapeHtml(tunnel.ngrok_domain || "")}" />
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <input id="remote-ngrok-token" class="auth-input" type="password" style="flex:1;min-width:160px" placeholder="${tunnel.ngrok_configured ? "已保存 Authtoken（留空不变，或粘贴新密钥覆盖）" : "粘贴 ngrok Authtoken（点上方教程查看复制位置）"}" />
            ${tunnel.ngrok_configured ? `<button type="button" id="btn-clear-ngrok" class="mini-btn ghost">清除</button>` : ""}
            <button type="button" id="btn-save-ngrok" class="mini-btn soft-primary">保存并开启</button>
          </div>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:10px;padding-top:8px;border-top:1px solid var(--border-hairline)">
          <strong style="font-size:12px">2. Serveo 固定子域名</strong>
          <button type="button" id="btn-serveo-bind-key" class="mini-btn ghost" style="padding:2px 8px;font-size:11.2px">🔑 一键绑定本机密钥</button>
        </div>
        <div class="muted-text" style="font-size:11.3px;line-height:1.45;margin-top:4px">
          填专属前缀即可启用「Serveo 固定子域名」线路（永久固定，重开不变；不影响「Serveo 临时网址」线路独立使用）。
        </div>
        <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">
          <input id="remote-serveo-sub" class="auth-input" style="flex:1;min-width:140px" placeholder="填写专属子域名前缀（如 myaether88）" value="${escapeHtml(tunnel.serveo_subdomain || "")}" />
          ${tunnel.serveo_subdomain ? `<button type="button" id="btn-clear-serveo-sub" class="mini-btn ghost">清除</button>` : ""}
          <button type="button" id="btn-save-serveo-sub" class="mini-btn soft-primary">保存并开启</button>
        </div>
      </details>`
    : "";

  const lanOn = Boolean(st.lan_enabled);
  const customOn = Boolean(st.custom_enabled && st.custom_pair_url);
  const routesMap = tunnel.routes || {};
  const runningRoutes = Array.isArray(tunnel.running_routes) ? tunnel.running_routes : [];
  const pubOn = Boolean(runningRoutes.length > 0 || (tunnel.running && tunnel.pair_url));

  const visibleRouteIds = ["serveo_free", "tunnl_gg", "serveo_fixed", "ngrok"];
  if (tunnel.cf_tunnel_configured || routesMap.cloudflare_token?.running) {
    visibleRouteIds.push("cloudflare_token");
  }
  let selRoute = state.remoteSelectedRoute;
  if (!selRoute || !visibleRouteIds.includes(selRoute)) {
    selRoute = runningRoutes[0] || (visibleRouteIds.includes(tunnel.active_route) ? tunnel.active_route : "serveo_free");
    state.remoteSelectedRoute = selRoute;
  }
  const routeOptionLabel = (rid) => {
    const ri = routesMap[rid] || {};
    const statusTag = ri.running ? " · 🟢 运行中" : (ri.state === "starting" || ri.state === "downloading" ? " · 🟡 启动中" : "");
    if (rid === "serveo_free") return `Serveo 临时网址 · 免配置（单次固定，重开会变）${statusTag}`;
    if (rid === "tunnl_gg") return `Tunnl.gg 临时网址 · 免配置（单次固定，重开会变）${statusTag}`;
    if (rid === "serveo_fixed") {
      const subTxt = tunnel.serveo_subdomain ? `${tunnel.serveo_subdomain}.serveo.net` : "未配置前缀";
      return `Serveo 固定子域名 · 永久固定（${subTxt}）${statusTag}`;
    }
    if (rid === "ngrok") {
      const ngTxt = tunnel.ngrok_configured ? (tunnel.ngrok_domain || "已配置") : "未配置 Token";
      return `ngrok 固定静态域名 · 永久固定（${ngTxt}）${statusTag}`;
    }
    if (rid === "cloudflare_token") return `Cloudflare 固定隧道 · 永久固定（重开不变）${statusTag}`;
    return `${ri.label || rid}${statusTag}`;
  };
  const routeTitleLabel = (rid) => {
    if (rid === "serveo_free") return "Serveo 临时网址";
    if (rid === "tunnl_gg") return "Tunnl.gg 临时网址";
    if (rid === "serveo_fixed") return "Serveo 固定子域名";
    if (rid === "ngrok") return "ngrok 固定静态域名";
    if (rid === "cloudflare_token") return "Cloudflare 固定隧道";
    return rid;
  };
  const renderRouteSelector = () => `
    <div class="remote-route-bar">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%">
        <span class="muted-text" style="font-size:12px;font-weight:600">选择查看 / 操作的公网线路（多线路可同时运行）</span>
        ${!isRemoteWebClient() ? `<button type="button" class="mini-btn ghost btn-open-tunnel-guide" data-guide-scope="public" style="padding:2px 8px;font-size:11.5px;flex-shrink:0">📖 详细配置教程</button>` : ""}
      </div>
      <select id="remote-tunnel-route-sel" class="remote-route-select">
        ${visibleRouteIds.map((rid) => `<option value="${rid}" ${selRoute === rid ? "selected" : ""}>${escapeHtml(routeOptionLabel(rid))}</option>`).join("")}
      </select>
      ${runningRoutes.length > 0 ? `
        <div class="remote-running-strip">
          <span class="muted-text" style="font-size:11.3px;flex-shrink:0">运行中 (${runningRoutes.length})：</span>
          <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;flex:1;min-width:0">
            ${runningRoutes.map((rid) => {
              const ri = routesMap[rid] || {};
              const activeCls = rid === selRoute ? "active" : "";
              return `<button type="button" class="remote-running-pill ${activeCls}" data-view-route="${rid}" title="点击查看该线路二维码与链接"><span class="dev-live-dot on"></span><span>${escapeHtml(ri.short_label || routeTitleLabel(rid))}</span></button>`;
            }).join("")}
          </div>
          ${runningRoutes.length > 1 ? `<button type="button" id="btn-tunnel-stop-all" class="mini-btn ghost" style="padding:2px 8px;font-size:11.2px;color:var(--err-dot);flex-shrink:0">全部关闭公网</button>` : ""}
        </div>` : ""}
    </div>`;

  let tabContent = "";
  if (tab === "lan") {
    if (lanOn) {
      tabContent = `
        <div class="remote-qr-box">
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;justify-content:center">
            <span class="dot-pill ok">🏠 局域网直连运行中 · 端口 ${st.port}</span>
            ${!st.headless ? `<button type="button" id="btn-lan-stop" class="mini-btn ghost" style="color:var(--err-dot)">关闭局域网直连</button>` : ""}
          </div>
          <div class="remote-qr-svg">${st.qr_svg || ""}</div>
          <div class="muted-text" style="text-align:center;line-height:1.5;font-size:12px">
            同 Wi-Fi 下手机扫码即连，其他电脑浏览器粘贴下方链接即可直接操控本机。
          </div>
          <div class="remote-url-box">
            <input id="remote-pair-url" class="auth-input" type="text" readonly value="${escapeHtml(st.pair_url || "")}" />
            <button type="button" id="btn-remote-copy" class="mini-btn ghost">复制链接</button>
          </div>
          ${renderPairedDevicesBlock()}
        </div>`;
    } else {
      tabContent = `
        <div class="auth-panel" style="display:flex;flex-direction:column;gap:10px;line-height:1.55">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
            <strong>🏠 局域网零延迟直连</strong>
            <button type="button" id="btn-lan-start" class="mini-btn soft-primary">🏠 开启局域网直连</button>
          </div>
          <div class="muted-text" style="font-size:12px">
            开启后生成本机局域网配对二维码与链接，同 Wi-Fi 下的手机 App 或其他电脑浏览器均可极速直连（与公网穿透、异地组网互不冲突）。
          </div>
        </div>`;
    }
  } else if (tab === "public") {
    const rInfo = routesMap[selRoute] || {
      id: selRoute,
      kind: (selRoute === "serveo_free" || selRoute === "tunnl_gg") ? "ephemeral" : "fixed",
      state: "idle",
      running: false,
      pair_url: "",
      qr_svg: "",
      error: "",
      download: {},
    };
    const isEphemeralRoute = rInfo.kind === "ephemeral";
    const routeKindBadge = isEphemeralRoute
      ? `<span class="room-chip">⏱ 单次固定（临时网址 · 重开会变）</span>`
      : `<span class="room-chip" style="color:var(--ok-dot,#1d9a64);background:rgba(29,154,100,0.10)">🔒 永久固定（固定公网 · 重开不变）</span>`;

    let routeBodyHtml = "";
    if (rInfo.running && rInfo.pair_url) {
      const serveoBanner = !isRemoteWebClient() && selRoute === "serveo_fixed" && rInfo.serveo_subdomain_status === "needs_key_register"
        ? `<div style="width:100%;padding:8px 10px;border-radius:9px;background:rgba(217,119,6,0.10);border:1px solid rgba(217,119,6,0.28);font-size:12px;line-height:1.5;display:flex;flex-direction:column;gap:6px">
             <div>⚠️ 本机密钥尚未在 Serveo 绑定，当前暂用临时地址。点下方按钮登录绑定一次后即可启用 <code>${escapeHtml(tunnel.serveo_subdomain)}.serveo.net</code>：</div>
             <div style="display:flex;gap:6px;flex-wrap:wrap">
               <button type="button" id="btn-banner-bind-serveo" class="mini-btn soft-primary">🔑 一键前往绑定</button>
               <button type="button" id="btn-banner-retry-serveo" class="mini-btn ghost">已绑定，立即生效</button>
             </div>
           </div>`
        : (!isRemoteWebClient() && selRoute === "serveo_fixed" && rInfo.serveo_subdomain_status === "taken"
          ? `<div style="width:100%;padding:8px 10px;border-radius:9px;background:rgba(217,119,6,0.10);border:1px solid rgba(217,119,6,0.28);font-size:12px;line-height:1.5">
               ⚠️ 子域名 <code>${escapeHtml(tunnel.serveo_subdomain)}.serveo.net</code> 已被他人占用，当前暂用临时地址。请在下方「固定公网网址设置」换一个更独特的前缀后点「保存并开启」。
             </div>`
          : "");
      const refreshBtnLabel = isEphemeralRoute ? "🔄 更换临时链接" : "🔄 重连此线路";
      const refreshBtnTitle = isEphemeralRoute
        ? "仅重新连接当前线路并生成全新临时公网网址与二维码（不影响其他运行中线路）"
        : "仅重新连接当前固定域名隧道，网址保持不变（不影响其他运行中线路）";
      routeBodyHtml = `
        <div class="remote-qr-box">
          <div class="remote-route-header">
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
              <span class="dot-pill ok">🟢 当前线路：${escapeHtml(routeTitleLabel(selRoute))}</span>
              ${routeKindBadge}
            </div>
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
              <button type="button" id="btn-tunnel-refresh" class="mini-btn ghost" title="${refreshBtnTitle}">${refreshBtnLabel}</button>
              <button type="button" id="btn-tunnel-stop" class="mini-btn ghost" style="color:var(--err-dot)">关闭此线路</button>
            </div>
          </div>
          ${serveoBanner}
          <div class="remote-qr-svg">${rInfo.qr_svg || ""}</div>
          <div class="muted-text" style="text-align:center;line-height:1.5;font-size:12px">
            当前展示 <strong>${escapeHtml(routeTitleLabel(selRoute))}</strong> 的专属二维码：手机 4G/5G 优先在「星屿」App 内扫码直连，其他电脑浏览器粘贴下方链接即可。
          </div>
          <div class="remote-url-box">
            <input id="remote-pub-pair-url" class="auth-input" type="text" readonly value="${escapeHtml(rInfo.pair_url || "")}" />
            <button type="button" id="btn-remote-copy-pub" class="mini-btn soft-primary">复制公网链接</button>
          </div>
          ${renderPairedDevicesBlock()}
        </div>`;
    } else if (rInfo.state === "downloading" || rInfo.state === "starting") {
      const dl = rInfo.download || {};
      const pct = Number(dl.percent || 0);
      const speedTxt = fmtSpeed(dl.speed_bps);
      const detail = rInfo.state === "downloading"
        ? `${escapeHtml(dl.stage || "正在下载穿透组件…")} · ${fmtMb(dl.downloaded)}${dl.total > 0 ? ` / ${fmtMb(dl.total)} (${pct}%)` : ""}${speedTxt ? ` · ${speedTxt}` : ""}`
        : escapeHtml(dl.stage || "正在建立公网连接…");
      routeBodyHtml = `
        <div class="auth-panel" style="display:flex;flex-direction:column;gap:10px;padding:14px">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
            <strong><span class="spin-dot"></span> 当前线路：${escapeHtml(routeTitleLabel(selRoute))} · ${rInfo.state === "downloading" ? "正在准备组件…" : "正在开启…"}</strong>
            <button type="button" id="btn-tunnel-cancel" class="mini-btn ghost">取消</button>
          </div>
          <div class="muted-text" style="font-size:12px">${detail}</div>
          ${rInfo.state === "downloading" && dl.total > 0 ? `<div class="cli-progress-track"><div class="cli-progress-fill" style="width:${pct}%"></div></div>` : ""}
        </div>`;
    } else {
      const showClearNgrokInErr = Boolean(selRoute === "ngrok" && rInfo.error && tunnel.ngrok_configured);
      const showNgrokEndpointsBtn = Boolean(selRoute === "ngrok" && rInfo.error && /endpoints|另一处运行|already online/i.test(rInfo.error));
      routeBodyHtml = `
        <div class="auth-panel" style="display:flex;flex-direction:column;gap:10px;line-height:1.55">
          <div class="remote-route-header">
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
              <strong>当前线路：${escapeHtml(routeTitleLabel(selRoute))}</strong>
              ${routeKindBadge}
              <span class="room-chip">⚪ 未开启</span>
            </div>
            <button type="button" id="btn-tunnel-start" class="mini-btn soft-primary">🌍 开启此公网线路</button>
          </div>
          <div class="muted-text" style="font-size:12px">
            ${isEphemeralRoute
              ? "免注册即开即用，单次开启期间网址保持固定（关闭后自动清理该临时线路的离线配对记录）；可与其他公网线路同时开启。"
              : "开启后使用你的永久固定公网域名，重开不变且保留已配对设备记录；可与其他公网线路同时开启。"}
          </div>
          ${rInfo.error ? `
            <div style="color:var(--err-dot);font-size:12px;padding:8px 10px;border-radius:8px;background:rgba(214,76,76,0.10);display:flex;flex-direction:column;gap:6px">
              <div>⚠️ ${escapeHtml(rInfo.error)}</div>
              ${(showClearNgrokInErr || showNgrokEndpointsBtn) ? `<div style="display:flex;gap:6px;flex-wrap:wrap">
                ${showNgrokEndpointsBtn ? `<button type="button" id="btn-err-ngrok-endpoints" class="mini-btn ghost" style="font-size:11.5px">打开 ngrok 会话管理 ↗</button>` : ""}
                ${showClearNgrokInErr ? `<button type="button" id="btn-err-clear-ngrok" class="mini-btn ghost" style="font-size:11.5px">清除当前 ngrok 配置</button>` : ""}
              </div>` : ""}
            </div>` : ""}
          ${runningRoutes.length > 0 ? renderPairedDevicesBlock() : ""}
        </div>`;
    }

    tabContent = `
      <div style="display:flex;flex-direction:column;gap:10px;width:100%">
        ${renderRouteSelector()}
        ${routeBodyHtml}
        ${fixed24hBlock}
      </div>`;
  } else {
    const meshIpLabel = (ip) => {
      if (ip.startsWith("100.")) return `填入 Tailscale IP (${ip})`;
      if (ip.startsWith("10.144.144.") || ip.startsWith("10.126.126.")) return `填入 EasyTier IP (${ip})`;
      if (ip.startsWith("10.147.")) return `填入 ZeroTier IP (${ip})`;
      return `填入组网 IP (${ip})`;
    };
    const meshChips = (st.mesh_ips || []).map((ip) =>
      `<button type="button" class="mini-btn ghost" data-fill-mesh="http://${escapeHtml(ip)}:${st.port}">${escapeHtml(meshIpLabel(ip))}</button>`
    ).join("");
    const cfFixedBlock = !isRemoteWebClient()
      ? `
        <details style="border-top:1px solid var(--border-hairline);padding-top:8px;margin-top:4px">
          <summary style="cursor:pointer;font-size:12px;font-weight:600;color:var(--text-primary)">☁️ Cloudflare 永久固定隧道 Token（自有域名 24h 极速固定）${tunnel.cf_tunnel_configured ? ` <span class="dot-pill ok" style="margin-left:4px">已配置</span>` : ""}</summary>
          <div class="muted-text" style="font-size:11.5px;line-height:1.55;margin-top:6px">
            在 Cloudflare Zero Trust 创建 Tunnel 指向 <code>http://127.0.0.1:${st.port}</code>，填入绑定域名与 Token 后即可 24 小时固定在线（带账号鉴权、无限流）：
          </div>
          <div style="display:flex;flex-direction:column;gap:6px;margin-top:6px">
            <input id="remote-cf-url" class="auth-input" placeholder="绑定的固定 HTTPS 域名（如 https://aether.yourdomain.com）" value="${escapeHtml(tunnel.cf_fixed_url || "")}" />
            <input id="remote-cf-token" class="auth-input" type="password" placeholder="${tunnel.cf_tunnel_configured ? "已保存 Token（留空不变，或粘贴新 Token 覆盖）" : "粘贴 Cloudflare Tunnel Token（eyJ...）"}" />
            <div style="display:flex;gap:6px;justify-content:flex-end">
              ${tunnel.cf_tunnel_configured ? `<button type="button" id="btn-cf-token-clear" class="mini-btn ghost">清除</button>` : ""}
              <button type="button" id="btn-cf-token-save" class="mini-btn soft-primary">保存并开启隧道</button>
            </div>
          </div>
        </details>`
      : "";
    tabContent = `
      <div class="auth-panel" style="display:flex;flex-direction:column;gap:10px">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
            <strong>🔗 异地组网 / 自定义地址</strong>
            ${customOn ? `<span class="dot-pill ok">运行中</span>` : ""}
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            ${!isRemoteWebClient() ? `<button type="button" class="mini-btn ghost btn-open-tunnel-guide" data-guide-scope="mesh" style="font-size:11.5px">📖 组网教程</button>` : ""}
            ${customOn
              ? `<button type="button" id="btn-custom-stop" class="mini-btn ghost" style="color:var(--err-dot)">关闭组网访问</button>`
              : `<button type="button" id="btn-custom-start" class="mini-btn soft-primary">🔗 开启组网访问</button>`}
          </div>
        </div>
        <div class="muted-text" style="font-size:12px;line-height:1.55">
          推荐国产开源 <strong>EasyTier</strong> 或 <strong>Tailscale / ZeroTier</strong>（国内 20~40ms 点对点直连、24 小时永久固定、多台手机与电脑同时连入），也支持自有域名反向代理。
        </div>
        ${meshChips ? `<div style="display:flex;gap:6px;flex-wrap:wrap">${meshChips}</div>` : ""}
        <div style="display:flex;gap:6px">
          <input id="remote-custom-url" class="auth-input" placeholder="如 http://100.x.y.z:${st.port} 或 https://aether.yourdomain.com" value="${escapeHtml(st.custom_public_url || "")}" />
          ${customOn ? `<button type="button" id="btn-custom-url-save" class="mini-btn ghost" style="flex-shrink:0">更新地址</button>` : ""}
          ${st.custom_public_url ? `<button type="button" id="btn-custom-url-clear" class="mini-btn ghost" style="flex-shrink:0">清除</button>` : ""}
        </div>
        ${customOn ? `
          <div class="remote-qr-box" style="margin-top:4px">
            <div class="remote-qr-svg">${st.custom_qr_svg || ""}</div>
            <div class="remote-url-box">
              <input id="remote-custom-pair-url" class="auth-input" type="text" readonly value="${escapeHtml(st.custom_pair_url)}" />
              <button type="button" id="btn-remote-copy-custom" class="mini-btn ghost">复制链接</button>
            </div>
            ${renderPairedDevicesBlock()}
          </div>` : ""}
        ${cfFixedBlock}
      </div>`;
  }

  const qrBlock = `
    <div class="remote-tab-bar">
      <button type="button" class="remote-tab-btn ${tab === "lan" ? "active" : ""}" data-remote-tab="lan">🏠 局域网直连${lanOn ? " ●" : ""}</button>
      <button type="button" class="remote-tab-btn ${tab === "public" ? "active" : ""}" data-remote-tab="public">🌍 公网穿透 (4G/5G)${pubOn ? " ●" : ""}</button>
      <button type="button" class="remote-tab-btn ${tab === "custom" ? "active" : ""}" data-remote-tab="custom">🔗 组网 / 自定义${customOn ? " ●" : ""}</button>
    </div>
    ${tabContent}`;

  const fsScopeBlock = !isRemoteWebClient()
    ? `
      <div class="auth-panel" style="margin-top:10px;gap:10px">
        <div style="display:flex;align-items:center;gap:6px">
          <span class="muted-text" style="font-size:12px;white-space:nowrap">本机名称</span>
          <input id="remote-host-name-inp" class="auth-input" value="${escapeHtml(st.host_name || "")}" placeholder="如：家里台式机 / 实验室工作站" />
          <button type="button" id="btn-save-host-name" class="mini-btn ghost">保存</button>
        </div>
        <label style="display:flex;align-items:flex-start;gap:9px;cursor:pointer">
          <input type="checkbox" id="chk-remote-full-fs" ${st.allow_full_fs ? "checked" : ""} style="margin-top:3px;accent-color:var(--agy-tint)" />
          <div style="font-size:12.2px;line-height:1.5">
            <strong>允许手机 / 其他设备浏览主电脑全部盘符与本地文件夹（只读预览 / 下载）</strong>
            <div class="muted-text" style="font-size:11.5px">默认关闭（推荐）：远程设备仅可访问当前工作区及对话内提及的文件；开启后可随时跨设备调取主电脑任意文件夹内容（不开放远程删除）。</div>
          </div>
        </label>
        <label style="display:flex;align-items:flex-start;gap:9px;cursor:pointer;padding-top:6px;border-top:1px solid var(--border-hairline)">
          <input type="checkbox" id="chk-remote-relay" ${st.allow_remote_relay ? "checked" : ""} style="margin-top:3px;accent-color:var(--err-dot)" />
          <div style="font-size:12.2px;line-height:1.5">
            <strong>允许远程设备嵌套操控本机已连接的其他电脑（级联套娃权限）${st.allow_remote_relay ? ` <span class="dev-mode-tag" style="background:rgba(214,76,76,0.14);color:var(--err-dot);margin-left:4px">⚠️ 已开启</span>` : ""}</strong>
            <div class="muted-text" style="font-size:11.5px">默认关闭（仅本机可设置）：关闭时，远程连入本机的设备（如电脑 A）<strong>完全无法知晓</strong>本机所连接的其他远端电脑（如电脑 C）的存在，也无法借由本机套娃操控其他电脑。</div>
          </div>
        </label>
      </div>`
    : "";

  openModal("远程与手机随身连入", `
    ${qrBlock}
    ${fsScopeBlock}
    <div class="modal-footer" style="justify-content:space-between;flex-wrap:wrap;gap:6px">
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        <button type="button" id="btn-remote-hosts" class="mini-btn ghost">🌐 多主机切换</button>
        ${st.enabled ? `<button type="button" id="btn-remote-rotate" class="mini-btn ghost">重置配对码</button>` : ""}
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        ${st.enabled && !st.headless ? `<button type="button" id="btn-remote-toggle" class="mini-btn danger">全部关闭</button>` : ""}
        ${st.headless ? `<span class="dot-pill ok">无头服务运行中</span>` : ""}
      </div>
    </div>
  `);

  document.querySelectorAll("[data-remote-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.remoteTab = btn.dataset.remoteTab;
      openRemoteAccessModal(true);
    });
  });

  const cleanErrText = (err) => {
    const raw = String(err?.message || err || "未知错误");
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed.detail === "string") return parsed.detail;
    } catch {}
    return raw;
  };

  const revealNgrokConfigInput = () => {
    const det = $("fixed-24h-details");
    if (det) det.open = true;
    const inp = $("remote-ngrok-token");
    if (inp) setTimeout(() => inp.focus(), 60);
    showToast("请先在下方填写 ngrok Authtoken 并点「保存并开启」（可点「📖 详细配置教程」查看步骤）", 4800);
  };

  const revealServeoSubInput = () => {
    const det = $("fixed-24h-details");
    if (det) det.open = true;
    const inp = $("remote-serveo-sub");
    if (inp) setTimeout(() => inp.focus(), 60);
    showToast("请先在下方填写 Serveo 固定子域名前缀并点「保存并开启」（可点「📖 详细配置教程」查看步骤）", 4800);
  };

  const startPublicTunnel = async (triggerBtn, opts = {}) => {
    state.remoteTab = "public";
    const routeId = opts.provider || state.remoteSelectedRoute || "serveo_free";
    if (routeId === "ngrok" && !tunnel.ngrok_configured) {
      revealNgrokConfigInput();
      return;
    }
    if (routeId === "serveo_fixed" && !tunnel.serveo_subdomain) {
      revealServeoSubInput();
      return;
    }
    state.remoteSelectedRoute = routeId;
    const isEphem = routeId === "serveo_free" || routeId === "tunnl_gg";
    const loadingTxt = opts.forceRestart ? (isEphem ? "正在更换链接…" : "正在重连…") : "正在开启…";
    const restore = triggerBtn ? setBtnLoading(triggerBtn, loadingTxt) : () => {};
    try {
      state.remoteStatus = await api("/api/remote/tunnel/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: true, provider: routeId, force_restart: Boolean(opts.forceRestart) }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast(opts.forceRestart ? (isEphem ? "🔄 已更换此线路的临时公网链接与二维码" : "🔄 已重新连接此固定公网线路") : `🌍 ${routeTitleLabel(routeId)} 已开启！`);
    } catch (err) {
      await loadRemoteStatus();
      openRemoteAccessModal(true);
      showToast(`公网隧道开启失败：${cleanErrText(err)}`, 5500);
    } finally {
      restore();
    }
  };

  // Switching the selector ONLY switches which route's status & QR is displayed — NEVER auto-starts/restarts!
  $("remote-tunnel-route-sel")?.addEventListener("change", (e) => {
    const val = e.target.value || "serveo_free";
    state.remoteSelectedRoute = val;
    openRemoteAccessModal(true);
  });

  document.querySelectorAll("[data-view-route]").forEach((pill) => {
    pill.addEventListener("click", () => {
      const rid = pill.dataset.viewRoute;
      if (rid && rid !== state.remoteSelectedRoute) {
        state.remoteSelectedRoute = rid;
        openRemoteAccessModal(true);
      }
    });
  });

  $("btn-tunnel-start")?.addEventListener("click", (e) => startPublicTunnel(e.currentTarget, { provider: selRoute }));
  $("btn-tunnel-refresh")?.addEventListener("click", (e) =>
    startPublicTunnel(e.currentTarget, { provider: selRoute, forceRestart: true })
  );

  const stopPublicTunnel = async (triggerBtn, targetRoute = selRoute) => {
    const restore = triggerBtn ? setBtnLoading(triggerBtn, "正在关闭…") : () => {};
    try {
      state.remoteStatus = await api("/api/remote/tunnel/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: false, provider: targetRoute || "all" }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast(targetRoute === "all" ? "已关闭全部公网穿透线路" : `已关闭 ${routeTitleLabel(targetRoute)}`);
    } catch (err) {
      showToast(`关闭失败：${err.message || err}`, 4000);
    } finally {
      restore();
    }
  };
  $("btn-tunnel-stop")?.addEventListener("click", (e) => stopPublicTunnel(e.currentTarget, selRoute));
  $("btn-tunnel-cancel")?.addEventListener("click", (e) => stopPublicTunnel(e.currentTarget, selRoute));
  $("btn-tunnel-stop-all")?.addEventListener("click", (e) => stopPublicTunnel(e.currentTarget, "all"));

  $("btn-lan-start")?.addEventListener("click", async (e) => {
    const restore = setBtnLoading(e.currentTarget, "正在开启…");
    try {
      state.remoteStatus = await api("/api/remote/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: true, scope: "lan" }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast("🏠 已开启局域网直连");
    } catch (err) {
      showToast(`开启失败：${cleanErrText(err)}`, 4200);
    } finally {
      restore();
    }
  });
  $("btn-lan-stop")?.addEventListener("click", async (e) => {
    const restore = setBtnLoading(e.currentTarget, "正在关闭…");
    try {
      state.remoteStatus = await api("/api/remote/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: false, scope: "lan" }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast("已关闭局域网直连");
    } catch (err) {
      showToast(`关闭失败：${cleanErrText(err)}`, 4200);
    } finally {
      restore();
    }
  });

  $("btn-custom-start")?.addEventListener("click", async (e) => {
    const urlVal = ($("remote-custom-url")?.value || "").trim();
    if (!urlVal) {
      showToast("请先输入或点选上方组网 IP / 自定义域名后再开启", 3800);
      $("remote-custom-url")?.focus();
      return;
    }
    const restore = setBtnLoading(e.currentTarget, "正在开启…");
    try {
      state.remoteStatus = await api("/api/remote/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: true, scope: "custom", url: urlVal }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast("🔗 已开启异地组网 / 自定义地址访问");
    } catch (err) {
      showToast(`开启失败：${cleanErrText(err)}`, 4200);
    } finally {
      restore();
    }
  });
  $("btn-custom-stop")?.addEventListener("click", async (e) => {
    const restore = setBtnLoading(e.currentTarget, "正在关闭…");
    try {
      state.remoteStatus = await api("/api/remote/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: false, scope: "custom" }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast("已关闭组网 / 自定义访问");
    } catch (err) {
      showToast(`关闭失败：${cleanErrText(err)}`, 4200);
    } finally {
      restore();
    }
  });

  const btnToggle = $("btn-remote-toggle");
  if (btnToggle) {
    btnToggle.onclick = async () => {
      const restore = setBtnLoading(btnToggle, "正在关闭…");
      try {
        state.remoteStatus = await api("/api/remote/toggle", {
          method: "POST",
          body: JSON.stringify({ enabled: false, scope: "all" }),
        });
        renderRemoteButton();
        openRemoteAccessModal(true);
        showToast("已全部关闭局域网、公网穿透与组网接入");
      } catch (err) {
        showToast(`关闭失败：${cleanErrText(err)}`, 4200);
      } finally {
        restore();
      }
    };
  }
  const btnRotate = $("btn-remote-rotate");
  if (btnRotate) {
    btnRotate.onclick = async () => {
      const restore = setBtnLoading(btnRotate, "重置中…");
      try {
        state.remoteStatus = await api("/api/remote/rotate", { method: "POST" });
        openRemoteAccessModal(true);
        showToast("配对令牌已重置，所有旧设备已安全下线");
      } catch (err) {
        showToast(`重置失败：${err.message || err}`);
      } finally {
        restore();
      }
    };
  }
  $("btn-remote-copy")?.addEventListener("click", async () => {
    await copyTextToClipboard(st.pair_url || "");
    showToast("已复制局域网配对链接");
  });
  $("btn-remote-copy-pub")?.addEventListener("click", async () => {
    const curPair = ($("remote-pub-pair-url")?.value || "").trim() || (routesMap[selRoute]?.pair_url || tunnel.pair_url || "");
    await copyTextToClipboard(curPair);
    showToast(`已复制 ${routeTitleLabel(selRoute)} 配对链接`);
  });
  $("btn-remote-copy-custom")?.addEventListener("click", async () => {
    await copyTextToClipboard(st.custom_pair_url || "");
    showToast("已复制组网 / 自定义配对链接");
  });
  document.querySelectorAll("[data-fill-mesh]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const inp = $("remote-custom-url");
      if (inp) inp.value = btn.dataset.fillMesh || "";
    });
  });
  $("btn-custom-url-save")?.addEventListener("click", async (e) => {
    const inp = $("remote-custom-url");
    const restore = setBtnLoading(e.currentTarget, "更新中…");
    try {
      state.remoteStatus = await api("/api/remote/custom-url", {
        method: "POST",
        body: JSON.stringify({ url: inp?.value || "" }),
      });
      openRemoteAccessModal(true);
      showToast("✅ 已更新自定义地址并刷新二维码");
    } catch (err) {
      showToast(cleanErrText(err) || "保存失败", 4000);
    } finally {
      restore();
    }
  });
  $("btn-custom-url-clear")?.addEventListener("click", async () => {
    state.remoteStatus = await api("/api/remote/custom-url", {
      method: "POST",
      body: JSON.stringify({ url: "" }),
    });
    openRemoteAccessModal(true);
  });
  $("btn-remote-hosts")?.addEventListener("click", () => openMultiHostModal(true));
  $("btn-save-host-name")?.addEventListener("click", async (e) => {
    const inp = $("remote-host-name-inp");
    const restore = setBtnLoading(e.currentTarget, "保存…");
    try {
      state.remoteStatus = await api("/api/remote/host-name", {
        method: "POST",
        body: JSON.stringify({ host_name: inp?.value || "" }),
      });
      renderHostSwitcherPill();
      showToast("✅ 已更新本机展示名称（手机与多主机列表将自动同步）");
    } catch (err) {
      showToast(`修改失败：${err.message || err}`, 3600);
    } finally {
      restore();
    }
  });
  $("chk-remote-full-fs")?.addEventListener("change", async (e) => {
    const allowed = Boolean(e.target.checked);
    try {
      state.remoteStatus = await api("/api/remote/fs-scope", {
        method: "POST",
        body: JSON.stringify({ allow_full_fs: allowed }),
      });
      showToast(allowed ? "🔓 已允许远程只读浏览主电脑全部盘符与目录" : "🔒 已恢复仅允许远程访问工作区与对话文件");
    } catch (err) {
      e.target.checked = !allowed;
      showToast(`设置失败：${err.message || err}`, 3600);
    }
  });

  $("chk-remote-relay")?.addEventListener("change", async (e) => {
    const wantEnable = Boolean(e.target.checked);
    if (!wantEnable) {
      try {
        state.remoteStatus = await api("/api/remote/relay-permission", {
          method: "POST",
          body: JSON.stringify({ allow_remote_relay: false }),
        });
        openRemoteAccessModal(true);
        showToast("🔒 已关闭嵌套远程操控权限：远程设备已完全无法知晓或操作本机关联的其他电脑");
      } catch (err) {
        e.target.checked = true;
        showToast(`设置失败：${err.message || err}`, 3600);
      }
      return;
    }
    // Enabling nested remote control (A -> B -> C) MUST require explicit red high-risk confirmation!
    e.target.checked = false;
    openModal("⚠️ 高风险安全警告：开启嵌套远程操控", `
      <div class="danger-warn-box">
        <div class="danger-warn-title">⚠️ 正在为本机开启「嵌套远程操控 / 级联套娃」权限</div>
        <div>请仔细阅读以下安全风险，确认后再启用：</div>
        <div>1. <strong>暴露下游主机存在与地址</strong>：远程连入本机的设备（例如电脑 A）将能够看到本机保存的所有其他远端电脑（例如电脑 C）及其配对连接；</div>
        <div>2. <strong>允许链式嵌套操控（A → B → C）</strong>：远程设备可借由本机继续测活、添加、编辑并级联操控其他远端电脑；</div>
        <div>3. <strong>安全边界扩散风险</strong>：一旦本机远程会话或配对链接意外泄露，风险将扩散至所有本机关联的下游电脑。</div>
        <div class="muted-text" style="font-size:11.8px">建议仅在完全信任当前全部远程设备且确需跨机级联时临时开启，使用完毕后立即关闭。</div>
      </div>
      <div class="modal-footer" style="justify-content:flex-end;gap:8px">
        <button type="button" id="btn-relay-warn-cancel" class="mini-btn ghost">取消</button>
        <button type="button" id="btn-relay-warn-confirm" class="mini-btn danger">⚠️ 已知晓风险，确认开启</button>
      </div>
    `);
    $("btn-relay-warn-cancel").onclick = () => openRemoteAccessModal(true);
    $("btn-relay-warn-confirm").onclick = async () => {
      const btn = $("btn-relay-warn-confirm");
      const restore = setBtnLoading(btn, "开启中…");
      try {
        state.remoteStatus = await api("/api/remote/relay-permission", {
          method: "POST",
          body: JSON.stringify({ allow_remote_relay: true }),
        });
        openRemoteAccessModal(true);
        showToast("⚠️ 已开启嵌套远程操控权限（仅限受信任远程设备使用）", 4200);
      } catch (err) {
        openRemoteAccessModal(true);
        showToast(`开启失败：${err.message || err}`, 3800);
      } finally {
        restore();
      }
    };
  });

  $("btn-clear-offline-devs")?.addEventListener("click", async (e) => {
    const restore = setBtnLoading(e.currentTarget, "清理中…");
    try {
      const res = await api("/api/remote/devices/offline", { method: "DELETE" });
      if (res.status) state.remoteStatus = res.status;
      openRemoteAccessModal(true);
      showToast(`已清理 ${res.removed || 0} 台已离线设备记录`);
    } catch (err) {
      showToast(`清理失败：${err.message || err}`, 3600);
    } finally {
      restore();
    }
  });

  document.querySelectorAll(".btn-open-tunnel-guide").forEach((b) => {
    b.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      openTunnelGuideModal(b.dataset.guideScope || (tab === "custom" ? "mesh" : "public"));
    });
  });

  const clearNgrokConfig = async () => {
    state.remoteStatus = await api("/api/remote/tunnel/config", {
      method: "POST",
      body: JSON.stringify({ ngrok_authtoken: "", ngrok_domain: "" }),
    });
    openRemoteAccessModal(true);
    showToast("已清除 ngrok 配置");
  };
  $("btn-clear-ngrok")?.addEventListener("click", clearNgrokConfig);
  $("btn-err-clear-ngrok")?.addEventListener("click", clearNgrokConfig);
  $("btn-err-ngrok-endpoints")?.addEventListener("click", () =>
    openOfficialLink("https://dashboard.ngrok.com/endpoints")
  );

  $("btn-save-ngrok")?.addEventListener("click", async (e) => {
    const dom = ($("remote-ngrok-domain")?.value || "").trim();
    const tok = ($("remote-ngrok-token")?.value || "").trim();
    if (!tok && !tunnel.ngrok_configured) {
      showToast("请先粘贴 ngrok Authtoken（可点上方「📖 详细配置教程」查看复制位置）", 4200);
      return;
    }
    const hadPrevNgrok = Boolean(tunnel.ngrok_configured);
    const restore = setBtnLoading(e.currentTarget, "正在连接…");
    try {
      const body = { ngrok_domain: dom };
      if (tok) body.ngrok_authtoken = tok;
      state.remoteStatus = await api("/api/remote/tunnel/config", {
        method: "POST",
        body: JSON.stringify(body),
      });
      state.remoteTab = "public";
      state.remoteSelectedRoute = "ngrok";
      state.remoteStatus = await api("/api/remote/tunnel/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: true, provider: "ngrok", force_restart: true }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast("🚀 ngrok 固定公网隧道已开启！");
    } catch (err) {
      const msg = cleanErrText(err);
      // Roll back newly-saved broken token on auth error so it never blocks auto-mode later!
      if (tok && !hadPrevNgrok && /authtoken|无效|填错/i.test(msg)) {
        await api("/api/remote/tunnel/config", {
          method: "POST",
          body: JSON.stringify({ ngrok_authtoken: "" }),
        }).catch(() => {});
      }
      await loadRemoteStatus();
      openRemoteAccessModal(true);
      showToast(`启动失败：${msg}`, 5500);
    } finally {
      restore();
    }
  });

  const openServeoKeyBinder = () => {
    const regUrl = tunnel.serveo_register_url || "https://console.serveo.net/ssh/keys";
    openOfficialLink(regUrl);
    showToast("已打开 Serveo 密钥绑定页，登录后确认一次即可回到星屿点「保存并启用」", 5000);
  };
  $("btn-serveo-bind-key")?.addEventListener("click", openServeoKeyBinder);
  $("btn-banner-bind-serveo")?.addEventListener("click", openServeoKeyBinder);

  $("btn-banner-retry-serveo")?.addEventListener("click", async (e) => {
    const restore = setBtnLoading(e.currentTarget, "重连中…");
    try {
      state.remoteSelectedRoute = "serveo_fixed";
      state.remoteStatus = await api("/api/remote/tunnel/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: true, provider: "serveo_fixed", force_restart: true }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      const st2 = state.remoteStatus?.public_tunnel?.routes?.serveo_fixed?.serveo_subdomain_status;
      if (st2 === "active") {
        showToast("✅ Serveo 固定子域名已生效！");
      } else if (st2 === "needs_key_register") {
        showToast("尚未检测到绑定生效，请确认已在打开的 Serveo 页面完成登录并保存密钥", 4500);
      } else if (st2 === "taken") {
        showToast("该子域名已被他人占用，请换一个更独特的前缀", 4500);
      }
    } catch (err) {
      showToast(`重连失败：${cleanErrText(err)}`, 4200);
    } finally {
      restore();
    }
  });

  $("btn-clear-serveo-sub")?.addEventListener("click", async () => {
    state.remoteStatus = await api("/api/remote/tunnel/config", {
      method: "POST",
      body: JSON.stringify({ serveo_subdomain: "" }),
    });
    openRemoteAccessModal(true);
    showToast("已清除自定义 Serveo 子域名");
  });

  $("btn-save-serveo-sub")?.addEventListener("click", async (e) => {
    const sub = ($("remote-serveo-sub")?.value || "").trim();
    const restore = setBtnLoading(e.currentTarget, sub ? "开启中…" : "保存中…");
    try {
      state.remoteStatus = await api("/api/remote/tunnel/config", {
        method: "POST",
        body: JSON.stringify({ serveo_subdomain: sub }),
      });
      if (sub) {
        state.remoteTab = "public";
        state.remoteSelectedRoute = "serveo_fixed";
        state.remoteStatus = await api("/api/remote/tunnel/toggle", {
          method: "POST",
          body: JSON.stringify({ enabled: true, provider: "serveo_fixed", force_restart: true }),
        });
        renderRemoteButton();
        openRemoteAccessModal(true);
        const rf = state.remoteStatus?.public_tunnel?.routes?.serveo_fixed || {};
        if (rf.serveo_subdomain_status === "active") {
          showToast(`✅ Serveo 固定子域名已开启：${rf.public_url}`);
        } else if (rf.serveo_subdomain_status === "needs_key_register") {
          showToast("已连接 Serveo；请先点上方「🔑 一键前往绑定」绑定本机密钥后再点「立即生效」", 5200);
        } else if (rf.serveo_subdomain_status === "taken") {
          showToast(`子域名「${sub}」已被他人占用，请换一个更独特的前缀再保存`, 4800);
        } else {
          showToast("✅ Serveo 固定线路已连接");
        }
      } else {
        openRemoteAccessModal(true);
        showToast("已清空自定义子域名");
      }
    } catch (err) {
      await loadRemoteStatus();
      openRemoteAccessModal(true);
      showToast(`启用失败：${cleanErrText(err)}`, 4500);
    } finally {
      restore();
    }
  });

  $("btn-cf-token-save")?.addEventListener("click", async (e) => {
    const cfUrl = ($("remote-cf-url")?.value || "").trim();
    const cfTok = ($("remote-cf-token")?.value || "").trim();
    if (!cfUrl) { showToast("请先填写绑定的固定 HTTPS 域名"); return; }
    const restore = setBtnLoading(e.currentTarget, "启动中…");
    try {
      const body = { cf_fixed_url: cfUrl };
      if (cfTok) body.cf_tunnel_token = cfTok;
      state.remoteStatus = await api("/api/remote/tunnel/config", {
        method: "POST",
        body: JSON.stringify(body),
      });
      state.remoteTab = "public";
      state.remoteSelectedRoute = "cloudflare_token";
      state.remoteStatus = await api("/api/remote/tunnel/toggle", {
        method: "POST",
        body: JSON.stringify({ enabled: true, provider: "cloudflare_token" }),
      });
      renderRemoteButton();
      openRemoteAccessModal(true);
      showToast("☁️ Cloudflare 永久固定隧道已启动（24 小时稳定不断线）！");
    } catch (err) {
      showToast(`启动失败：${cleanErrText(err)}`, 4800);
    } finally {
      restore();
    }
  });

  $("btn-cf-token-clear")?.addEventListener("click", async () => {
    state.remoteStatus = await api("/api/remote/tunnel/config", {
      method: "POST",
      body: JSON.stringify({ cf_tunnel_token: "", cf_fixed_url: "" }),
    });
    openRemoteAccessModal(true);
    showToast("已清除 Cloudflare 固定隧道配置");
  });

  document.querySelectorAll("[data-kick-dev]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sidId = btn.dataset.kickDev;
      const label = btn.dataset.kickLabel || "该设备";
      openModal("移除已配对设备", `
        <div style="font-size:13px;line-height:1.6">
          确定要移除已配对设备 <strong>${escapeHtml(label)}</strong> 吗？<br/>
          <span class="muted-text">移除后该设备的会话将立即失效并断开连接，主电脑列表会即时更新。</span>
        </div>
        <div class="modal-footer" style="justify-content:flex-end;gap:8px">
          <button type="button" id="btn-kick-cancel" class="mini-btn ghost">取消</button>
          <button type="button" id="btn-kick-confirm" class="mini-btn danger">确认移除</button>
        </div>
      `);
      $("btn-kick-cancel").onclick = () => openRemoteAccessModal(true);
      $("btn-kick-confirm").onclick = async () => {
        const cbtn = $("btn-kick-confirm");
        const restore = setBtnLoading(cbtn, "移除中…");
        try {
          state.remoteStatus = await api(`/api/remote/devices/${encodeURIComponent(sidId)}`, { method: "DELETE" });
          openRemoteAccessModal(true);
          showToast(`已移除设备「${label}」并断开其连接`);
        } catch (err) {
          openRemoteAccessModal(true);
          showToast(`移除失败：${err.message || err}`, 3600);
        } finally {
          restore();
        }
      };
    });
  });
}

// ---------- v2.1.0: Task Inbox, Checkpoints, aether.yaml, Git/PR/CI Loop, /Slash Skills & Multi-Host ----------

window.__aetherJumpRoom = function (roomId) {
  if (roomId) selectRoom(roomId);
};

async function loadInbox() {
  try {
    const data = await api("/api/notifications");
    state.inbox = data;
    if (data.room_statuses) state.roomStatuses = data.room_statuses;
    renderInboxBadge();
    renderRoomList();
  } catch {}
}

function renderInboxBadge() {
  const b = $("inbox-badge");
  if (!b) return;
  const n = Number(state.inbox?.unread_count || 0);
  b.textContent = n > 99 ? "99+" : String(n);
  b.classList.toggle("hidden", n <= 0);
}

async function openInboxModal() {
  await loadInbox();
  const allItems = state.inbox?.items || [];
  const unreadItems = allItems.filter((it) => !it.read);
  const readItems = allItems.filter((it) => Boolean(it.read));
  const kindGlyph = { task_done: "✅", approval: "🔐", account_switch: "⚡", error: "⚠️" };

  const renderCard = (it) => `
    <div class="inbox-card clickable ${it.read ? "is-read" : "unread"}" data-inbox-room="${escapeHtml(it.room_id || "")}" data-inbox-id="${escapeHtml(it.id)}">
      <div style="flex:1;min-width:0">
        <div style="font-size:13px;font-weight:${it.read ? "500" : "650"}">${kindGlyph[it.kind] || "🔔"} ${escapeHtml(it.title || "")}</div>
        <div class="muted-text" style="margin-top:2px;line-height:1.45;word-break:break-word">${escapeHtml(it.body || "")}</div>
        <div class="muted-text" style="font-size:11px;margin-top:4px">${escapeHtml(it.room_title || "")} · ${new Date((it.created_at || 0) * 1000).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}</div>
      </div>
    </div>`;

  const unreadHtml = unreadItems.length
    ? unreadItems.map(renderCard).join("")
    : `<div class="muted-text" style="padding:18px 12px;text-align:center">✅ 暂无未读动态（进入对应对话或已读的内容不再重复提醒）</div>`;

  const readHistoryHtml = readItems.length
    ? `<details style="margin-top:10px;border-top:1px solid var(--border-hairline);padding-top:8px">
         <summary style="cursor:pointer;font-size:12px;color:var(--text-muted);user-select:none">查看已读历史（${readItems.length} 条）</summary>
         <div class="inbox-list" style="margin-top:8px;opacity:.76">${readItems.map(renderCard).join("")}</div>
       </details>`
    : "";

  openModal("任务动态与待办收件箱", `
    <div class="inbox-list">${unreadHtml}</div>
    ${readHistoryHtml}
    <div class="modal-footer" style="justify-content:space-between">
      <button type="button" id="btn-inbox-clear" class="mini-btn ghost">清空全部</button>
      ${unreadItems.length ? `<button type="button" id="btn-inbox-readall" class="mini-btn">全部标记已读 (${unreadItems.length})</button>` : `<button type="button" id="btn-inbox-close" class="mini-btn ghost">关闭</button>`}
    </div>
  `);
  $("btn-inbox-close")?.addEventListener("click", closeModal);
  document.querySelectorAll("[data-inbox-id]").forEach((el) => {
    el.addEventListener("click", async () => {
      const rid = el.dataset.inboxRoom;
      const nid = el.dataset.inboxId;
      await api("/api/notifications/read", { method: "POST", body: JSON.stringify({ id: nid }) }).catch(() => {});
      closeModal();
      if (rid) await selectRoom(rid);
      await loadInbox();
    });
  });
  $("btn-inbox-readall")?.addEventListener("click", async () => {
    state.inbox = await api("/api/notifications/read", { method: "POST", body: JSON.stringify({}) });
    renderInboxBadge();
    renderRoomList();
    closeModal();
  });
  $("btn-inbox-clear")?.addEventListener("click", async () => {
    state.inbox = await api("/api/notifications", { method: "DELETE" });
    renderInboxBadge();
    closeModal();
  });
}

async function saveQuickCheckpoint() {
  if (!state.activeRoomId) return;
  const btn = $("btn-cp-save");
  const restore = setBtnLoading(btn, "存档中…");
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/checkpoints`, {
      method: "POST",
      body: JSON.stringify({
        label: `手动存档 (${new Date().toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })})`,
        target: state.activeWorktreeTarget || "main",
      }),
    });
    showToast(`📸 已保存检查点「${res.checkpoint?.label || "快照"}」`);
  } catch (err) {
    showToast(`存档失败：${err.message || err}`, 4000);
  } finally {
    restore();
  }
}

async function openCheckpointsModal() {
  if (!state.activeRoomId) return;
  const tgt = state.activeWorktreeTarget || "main";
  let items = [];
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/checkpoints?target=${encodeURIComponent(tgt)}`);
    items = res.checkpoints || [];
  } catch {}
  const listHtml = items.length
    ? items.map((cp) => `
        <div class="cp-card">
          <div style="flex:1;min-width:0">
            <div style="font-size:13px;font-weight:600">${cp.auto ? "🔄" : "📸"} ${escapeHtml(cp.label || cp.id)}</div>
            <div class="muted-text" style="font-size:11.2px;margin-top:3px">
              分支 <code>${escapeHtml(cp.branch || "-")}</code> · 变更 ${cp.dirty_count || 0} 处 · ${new Date((cp.created_at || 0) * 1000).toLocaleString("zh-CN")}
            </div>
          </div>
          <button type="button" class="mini-btn ghost" data-cp-restore="${escapeHtml(cp.id)}">一键回滚</button>
        </div>`).join("")
    : `<div class="muted-text" style="padding:18px;text-align:center">暂无检查点。每次智能体修改代码前会自动存档，也可随时点「📸 存档」手动保存。</div>`;

  openModal(`代码检查点与秒级回滚（${tgt === "main" ? "主工作区" : agentMeta(tgt).name}）`, `
    <div class="muted-text" style="margin-bottom:8px;line-height:1.5">零污染 Git 树快照（不弄脏提交记录），回滚前会自动保留一份保护快照，可放心回退。</div>
    <div class="cp-list">${listHtml}</div>
    <div class="modal-footer">
      <button type="button" id="btn-cp-new-now" class="mini-btn">📸 立即存档当前状态</button>
    </div>
  `);
  $("btn-cp-new-now")?.addEventListener("click", async () => {
    await saveQuickCheckpoint();
    openCheckpointsModal();
  });
  document.querySelectorAll("[data-cp-restore]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cpId = btn.dataset.cpRestore;
      const restore = setBtnLoading(btn, "回滚中…");
      try {
        await api(`/api/rooms/${state.activeRoomId}/checkpoints/${encodeURIComponent(cpId)}/restore`, { method: "POST" });
        showToast("⏪ 已无损回滚工作区至选定检查点！");
        closeModal();
        refreshGitDiff();
      } catch (err) {
        showToast(`回滚失败：${err.message || err}`, 4200);
      } finally {
        restore();
      }
    });
  });
}

async function openWorkflowConfigModal() {
  if (!state.activeRoomId) return;
  const cfg = await api(`/api/rooms/${state.activeRoomId}/workflow-config`).catch(() => ({
    setup: "", verify: "", verify_before_merge: false, copy_files: [".env", ".env.local"], path: "",
  }));
  openModal("项目自动化脚本（aether.yaml）", `
    <div style="display:flex;flex-direction:column;gap:10px">
      <div class="muted-text" style="font-size:11.5px">配置文件：<code>${escapeHtml(cfg.path || ".aether/config.yaml")}</code></div>
      <label class="field-label">新建隔离分支（Worktree）自动复制的本地文件（逗号分隔）
        <input id="wf-copy" class="auth-input" value="${escapeHtml((cfg.copy_files || []).join(", "))}" placeholder=".env, .env.local" />
      </label>
      <label class="field-label">初始化命令（setup · 新建隔离分支后自动运行，如 npm ci）
        <input id="wf-setup" class="auth-input" value="${escapeHtml(cfg.setup || "")}" placeholder="留空跳过，例如：npm ci 或 pip install -r requirements.txt" />
      </label>
      <label class="field-label">验收门禁命令（verify · 点「🧪 验收」或合并前自动执行）
        <input id="wf-verify" class="auth-input" value="${escapeHtml(cfg.verify || "")}" placeholder="例如：pytest -q 或 npm test" />
      </label>
      <label style="display:flex;align-items:center;gap:8px;font-size:12.5px;cursor:pointer">
        <input type="checkbox" id="wf-vbm" ${cfg.verify_before_merge ? "checked" : ""} />
        <span>合并回主分支前强制运行验收门禁（测试不通过自动阻止合并）</span>
      </label>
    </div>
    <div class="modal-footer">
      <button type="button" id="btn-wf-save" class="mini-btn">保存配置</button>
    </div>
  `);
  $("btn-wf-save")?.addEventListener("click", async () => {
    const btn = $("btn-wf-save");
    const restore = setBtnLoading(btn, "保存中…");
    try {
      const copyFiles = ($("wf-copy").value || "").split(",").map((s) => s.trim()).filter(Boolean);
      await api(`/api/rooms/${state.activeRoomId}/workflow-config`, {
        method: "PUT",
        body: JSON.stringify({
          setup: $("wf-setup").value || "",
          verify: $("wf-verify").value || "",
          verify_before_merge: Boolean($("wf-vbm").checked),
          copy_files: copyFiles,
        }),
      });
      showToast("✅ 项目自动化脚本已保存");
      closeModal();
    } catch (err) {
      showToast(`保存失败：${err.message || err}`);
    } finally {
      restore();
    }
  });
}

async function runVerifyGateUi() {
  if (!state.activeRoomId) return;
  const btn = $("btn-wf-verify");
  const restore = setBtnLoading(btn, "验收中…");
  try {
    const res = await api(`/api/rooms/${state.activeRoomId}/verify`, {
      method: "POST",
      body: JSON.stringify({ target: state.activeWorktreeTarget || "main" }),
    });
    if (!res.configured) {
      showToast(res.error || "尚未配置验收命令");
      openWorkflowConfigModal();
      return;
    }
    const ok = Boolean(res.ok);
    openModal(ok ? "✅ 项目验收门禁通过" : "❌ 项目验收门禁未通过", `
      <div class="muted-text" style="margin-bottom:8px">命令：<code>${escapeHtml(res.command || "")}</code> · 退出码 <strong>${res.exit_code}</strong> · 耗时 ${((res.duration_ms || 0) / 1000).toFixed(1)}s</div>
      <pre class="term-output" style="max-height:42vh">${escapeHtml(res.output || "（无输出）")}</pre>
      <div class="modal-footer">
        ${!ok ? `<button type="button" id="btn-verify-send-fix" class="mini-btn">🔧 发给伙伴自动修复</button>` : ""}
        <button type="button" id="btn-verify-close" class="mini-btn ghost">关闭</button>
      </div>
    `);
    $("btn-verify-close")?.addEventListener("click", closeModal);
    $("btn-verify-send-fix")?.addEventListener("click", () => {
      const inp = $("composer-input");
      inp.value = `验收门禁命令 \`${res.command}\` 执行失败（退出码 ${res.exit_code}），请定位根因并修复至全绿：\n\`\`\`\n${(res.output || "").slice(-3000)}\n\`\`\``;
      closeModal();
      autoGrowInput();
      inp.focus();
    });
  } catch (err) {
    showToast(`验收执行失败：${err.message || err}`);
  } finally {
    restore();
  }
}

async function openGitOpsModal() {
  if (!state.activeRoomId) return;
  const tgt = state.activeWorktreeTarget || "main";
  openModal("Git 提交推送 & GitHub PR / CI 闭环", `<div class="muted-text" style="padding:18px;text-align:center">正在读取 Git 与 GitHub Actions 状态…</div>`);
  let info = {};
  try {
    info = await api(`/api/rooms/${state.activeRoomId}/git/ops?target=${encodeURIComponent(tgt)}`);
  } catch (err) {
    openModal("Git 提交推送 & GitHub PR / CI 闭环", `<div class="muted-text">${escapeHtml(err.message || String(err))}</div>`);
    return;
  }
  const runsHtml = (info.runs || []).length
    ? info.runs.map((r) => {
        const failed = r.conclusion === "failure";
        const ok = r.conclusion === "success";
        return `
          <div class="cp-card">
            <div style="flex:1;min-width:0">
              <div style="font-size:12.5px;font-weight:600">${ok ? "✅" : failed ? "❌" : "⏳"} ${escapeHtml(r.displayTitle || r.workflowName || "Workflow")}</div>
              <div class="muted-text" style="font-size:11px">${escapeHtml(r.headBranch || "")} · ${escapeHtml(r.conclusion || r.status || "")}</div>
            </div>
            ${failed ? `<button type="button" class="mini-btn" data-ci-fix="${escapeHtml(String(r.databaseId))}">🔧 拉报错修 Bug</button>` : ""}
          </div>`;
      }).join("")
    : `<div class="muted-text" style="font-size:12px">${escapeHtml(info.warning || info.error || "暂无 GitHub Actions 记录")}</div>`;

  openModal(`Git 提交推送 & GitHub PR / CI（${escapeHtml(info.branch || tgt)}）`, `
    <div style="display:flex;flex-direction:column;gap:12px">
      <div class="auth-panel" style="display:flex;flex-direction:column;gap:8px">
        <strong>1. 一键提交 / 推送 / 创建 Draft PR</strong>
        <input id="git-commit-msg" class="auth-input" value="${escapeHtml(info.suggested_commit || "feat: update")}" placeholder="输入 Git Commit 提交说明…" />
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button type="button" id="btn-do-commit" class="mini-btn">仅本地提交</button>
          <button type="button" id="btn-do-commit-push" class="mini-btn">提交并推送 origin</button>
          ${info.gh_available ? `<button type="button" id="btn-do-draft-pr" class="mini-btn ghost">🐙 创建 Draft PR</button>` : ""}
        </div>
      </div>
      <div class="auth-panel" style="display:flex;flex-direction:column;gap:8px">
        <strong>2. 最近 GitHub Actions CI 状态（红灯一键拉日志发给伙伴修）</strong>
        <div class="cp-list" style="max-height:30vh">${runsHtml}</div>
      </div>
    </div>
  `);

  const runCommit = async (push, btn) => {
    const msg = ($("git-commit-msg")?.value || "").trim();
    const restore = setBtnLoading(btn, push ? "提交并推送中…" : "提交中…");
    try {
      const res = await api(`/api/rooms/${state.activeRoomId}/git/commit`, {
        method: "POST",
        body: JSON.stringify({ message: msg, push, target: tgt }),
      });
      showToast(res.pushed ? `✅ 已提交 (${res.sha}) 并推送至远端！` : `✅ 已提交 (${res.sha})！`);
      refreshGitDiff();
      closeModal();
    } catch (err) {
      showToast(err.message || "操作失败", 4500);
    } finally {
      restore();
    }
  };
  $("btn-do-commit")?.addEventListener("click", () => runCommit(false, $("btn-do-commit")));
  $("btn-do-commit-push")?.addEventListener("click", () => runCommit(true, $("btn-do-commit-push")));
  $("btn-do-draft-pr")?.addEventListener("click", async () => {
    const btn = $("btn-do-draft-pr");
    const restore = setBtnLoading(btn, "创建 PR 中…");
    try {
      const title = ($("git-commit-msg")?.value || "").trim() || "feat: Aether collaborative changes";
      const res = await api(`/api/rooms/${state.activeRoomId}/git/pr`, {
        method: "POST",
        body: JSON.stringify({ title, draft: true, target: tgt }),
      });
      showToast(`🐙 Draft PR 已创建：${res.url || "成功"}`, 4500);
      closeModal();
    } catch (err) {
      showToast(`创建 PR 失败：${err.message || err}`, 4500);
    } finally {
      restore();
    }
  });
  document.querySelectorAll("[data-ci-fix]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const runId = btn.dataset.ciFix;
      const restore = setBtnLoading(btn, "拉取日志…");
      try {
        const res = await api(`/api/rooms/${state.activeRoomId}/git/ci-log`, {
          method: "POST",
          body: JSON.stringify({ run_id: runId }),
        });
        const inp = $("composer-input");
        inp.value = `GitHub Actions 流水线 #${runId} 运行失败，请根据以下失败日志定位根因并修复至全绿：\n\`\`\`\n${res.log}\n\`\`\``;
        closeModal();
        autoGrowInput();
        inp.focus();
        showToast("已将 CI 失败日志填入输入框，按 Enter 即可派伙伴修复！");
      } catch (err) {
        showToast(`拉取日志失败：${err.message || err}`, 4200);
      } finally {
        restore();
      }
    });
  });
}

async function loadSkills(roomId = "") {
  try {
    const rid = roomId || state.activeRoomId || "";
    const res = await api(`/api/skills?room_id=${encodeURIComponent(rid)}`);
    state.skills = res.skills || [];
  } catch {}
}

async function openSkillsManagerModal() {
  await loadSkills();
  const list = state.skills || [];
  const scopeTag = { builtin: "内置", global: "全局自定义", workspace: "本项目" };
  const listHtml = list.map((sk, idx) => `
    <div class="skill-card">
      <div style="flex:1;min-width:0">
        <div style="font-size:13px;font-weight:600"><code>${escapeHtml(sk.command)}</code> · ${escapeHtml(sk.title)} <span class="room-chip">${scopeTag[sk.scope] || sk.scope}</span></div>
        <div class="muted-text" style="font-size:11.5px;margin-top:3px">${escapeHtml(sk.description || "")}</div>
      </div>
      <div style="display:flex;gap:5px;flex-shrink:0">
        <button type="button" class="mini-btn" data-use-skill="${idx}">使用</button>
        ${!sk.builtin ? `<button type="button" class="mini-btn ghost" data-del-skill="${escapeHtml(sk.scope)}:${escapeHtml(sk.slug)}">删除</button>` : ""}
      </div>
    </div>`).join("");

  openModal("跨引擎 / 技能指令库（全 6 位伙伴共享）", `
    <div class="muted-text" style="margin-bottom:8px">在输入框开头直接敲 <code>/</code> 即可快速联想调用；也可新建常用提示词技能包复用到所有引擎。</div>
    <div class="skill-list">${listHtml}</div>
    <div class="auth-panel" style="margin-top:10px;display:flex;flex-direction:column;gap:7px">
      <strong>+ 新增自定义技能指令</strong>
      <div style="display:flex;gap:6px">
        <input id="sk-cmd" class="auth-input" style="max-width:130px" placeholder="/my-skill" />
        <input id="sk-title" class="auth-input" placeholder="技能名称（如：论文查重润色）" />
        <select id="sk-scope" class="ghost-select"><option value="global">全局可用</option><option value="workspace">仅当前项目</option></select>
      </div>
      <textarea id="sk-prompt" class="auth-input" rows="2" style="height:auto;padding:8px" placeholder="输入调用该指令时自动展开的完整指令模板…"></textarea>
      <div style="display:flex;justify-content:flex-end">
        <button type="button" id="btn-sk-save" class="mini-btn">保存技能</button>
      </div>
    </div>
  `);
  document.querySelectorAll("[data-use-skill]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sk = list[Number(btn.dataset.useSkill)];
      if (!sk) return;
      const inp = $("composer-input");
      inp.value = sk.prompt + "\n\n";
      closeModal();
      autoGrowInput();
      inp.focus();
    });
  });
  document.querySelectorAll("[data-del-skill]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const [scope, slug] = String(btn.dataset.delSkill).split(":");
      await api(`/api/skills/${encodeURIComponent(scope)}/${encodeURIComponent(slug)}?room_id=${encodeURIComponent(state.activeRoomId || "")}`, { method: "DELETE" });
      openSkillsManagerModal();
    });
  });
  $("btn-sk-save")?.addEventListener("click", async () => {
    const btn = $("btn-sk-save");
    const restore = setBtnLoading(btn, "保存中…");
    try {
      await api("/api/skills", {
        method: "POST",
        body: JSON.stringify({
          command: $("sk-cmd").value,
          title: $("sk-title").value,
          prompt: $("sk-prompt").value,
          scope: $("sk-scope").value,
          room_id: state.activeRoomId || "",
        }),
      });
      showToast("✅ 技能指令已保存，输入 / 即可立即调用");
      openSkillsManagerModal();
    } catch (err) {
      showToast(err.message || "保存失败");
    } finally {
      restore();
    }
  });
}

// ---------- v2.7.0: Unified Multi-Host Simultaneous Login & 1-Tap Switcher (Android / iOS / Desktop / Browser) ----------

function hasNativeMultiHost() {
  return Boolean(
    window.AetherNative
    && typeof window.AetherNative.getSavedHostsJson === "function"
    && typeof window.AetherNative.switchToHost === "function"
  );
}

function _encodeHostsHash(hosts) {
  try {
    const slim = (hosts || []).slice(0, 16).map((h) => ({
      id: h.id || "",
      host_id: h.host_id || "",
      name: h.name || "",
      url: h.url || h.pair_url || "",
      base_url: h.base_url || "",
      updated_at: Number(h.updated_at || 0),
      alt_urls: h.alt_urls && typeof h.alt_urls === "object" ? h.alt_urls : undefined,
    }));
    const payload = { cid: getOrCreateClientUid(), hosts: slim };
    const bytes = new TextEncoder().encode(JSON.stringify(payload));
    let bin = "";
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  } catch {
    return "";
  }
}

function _decodeHostsHash(b64u) {
  try {
    let s = String(b64u || "").replace(/-/g, "+").replace(/_/g, "/");
    while (s.length % 4) s += "=";
    const bin = atob(s);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const parsed = JSON.parse(new TextDecoder().decode(bytes));
    if (Array.isArray(parsed)) return { cid: "", hosts: parsed };
    if (parsed && typeof parsed === "object") {
      return {
        cid: String(parsed.cid || "").trim(),
        hosts: Array.isArray(parsed.hosts) ? parsed.hosts : [],
      };
    }
    return { cid: "", hosts: [] };
  } catch {
    return { cid: "", hosts: [] };
  }
}

function _extractOrigin(rawUrl) {
  try {
    const u = new URL(rawUrl);
    return `${u.protocol}//${u.host}`;
  } catch {
    return String(rawUrl || "").split("?")[0].replace(/\/p\/[^/]+$/, "").replace(/\/+$/, "");
  }
}

function _extractPairTokenFromUrl(rawUrl) {
  try {
    const u = new URL(/^https?:\/\//i.test(rawUrl) ? rawUrl : `http://${rawUrl}`);
    if (u.pathname.startsWith("/p/")) {
      return u.pathname.slice(3).replace(/^\/+|\/+$/g, "").split("/")[0] || "";
    }
    return u.searchParams.get("pair") || u.searchParams.get("token") || "";
  } catch {
    return "";
  }
}

function loadClientBrowserHosts() {
  try {
    const arr = JSON.parse(localStorage.getItem("aether_client_hosts") || "[]");
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

function saveClientBrowserHosts(arr) {
  try {
    localStorage.setItem("aether_client_hosts", JSON.stringify((arr || []).slice(0, 24)));
  } catch {}
}

function upsertClientBrowserHost(entry, opts = {}) {
  if (!entry || (!entry.url && !entry.base_url)) return;
  const cleanUrl = String(entry.url || entry.base_url).trim();
  const base = String(entry.base_url || _extractOrigin(cleanUrl)).replace(/\/+$/, "");
  if (!base) return;
  const list = loadClientBrowserHosts();
  const hid = String(entry.host_id || "").trim();
  const eid = String(entry.id || "").trim();
  const tr = classifyHostUrlTransport(cleanUrl);
  const incomingTs = Number(entry.updated_at || Date.now());
  let idx = list.findIndex(
    (x) =>
      (eid && x.id === eid)
      || (hid && x.host_id === hid)
      || (x.base_url || "").toLowerCase() === base.toLowerCase()
  );
  if (idx >= 0) {
    const cur = list[idx];
    const curTs = Number(cur.updated_at || 0);
    // Merge alternate transport URLs so LAN + Mesh + Tunnel NEVER clobber each other!
    const mergedAlts = { ...(cur.alt_urls || {}), ...(entry.alt_urls || {}) };
    mergedAlts[tr] = cleanUrl;
    cur.alt_urls = mergedAlts;
    if (hid) cur.host_id = hid;
    if (entry.name && (!cur.name || entry.forceName)) cur.name = entry.name;
    // CRITICAL BUG FIX: Never let an older incoming `#aether_hosts=` hash overwrite a NEWER valid URL!
    if (opts.fromHash && curTs > 0 && incomingTs > 0 && incomingTs < curTs) {
      saveClientBrowserHosts(list);
      return;
    }
    // Never let an incoming hash overwrite the currently live connected origin either!
    if (opts.fromHash && (cur.base_url || "").toLowerCase() === location.origin.toLowerCase()) {
      saveClientBrowserHosts(list);
      return;
    }
    cur.url = cleanUrl;
    cur.base_url = base;
    cur.updated_at = opts.fromHash ? Math.max(curTs, incomingTs) : Date.now();
  } else {
    const alts = { ...(entry.alt_urls || {}) };
    alts[tr] = cleanUrl;
    list.push({
      id: eid || ("h_" + Math.random().toString(36).slice(2, 10)),
      host_id: hid,
      name: entry.name || base.replace(/^https?:\/\//, ""),
      url: cleanUrl,
      base_url: base,
      alt_urls: alts,
      updated_at: opts.fromHash ? incomingTs : Date.now(),
    });
  }
  saveClientBrowserHosts(list);
}

function absorbIncomingHostsHash() {
  try {
    const m = String(location.hash || "").match(/aether_hosts=([A-Za-z0-9_-]+)/);
    if (!m) return;
    const decoded = _decodeHostsHash(m[1]);
    if (decoded.cid) {
      try { localStorage.setItem("aether_device_uid", decoded.cid); } catch {}
    }
    for (const h of decoded.hosts || []) {
      if (h && (h.url || h.base_url)) upsertClientBrowserHost(h, { fromHash: true });
    }
    history.replaceState(null, "", location.pathname + location.search);
  } catch {}
}

function syncAuthorizedHostEndpoints(hostId, hostName, endpoints, opts = {}) {
  if (!hostId || !endpoints) return;
  const pubPair = String(endpoints.public_pair_url || "").trim();
  const pubBase = String(endpoints.public_base_url || (pubPair ? _extractOrigin(pubPair) : "")).trim();
  const lanPair = String(endpoints.lan_pair_url || "").trim();
  const customPair = String(endpoints.custom_pair_url || "").trim();

  // 1. Notify Android native shell so phone's saved host entry automatically follows auto-healed public URL!
  if (pubPair && window.AetherNative && typeof window.AetherNative.onHostUrlUpdated === "function") {
    try {
      window.AetherNative.onHostUrlUpdated(hostId, pubPair, pubBase, lanPair, customPair);
    } catch {}
  }

  // 2. Sync browser multi-host directory (Web / iOS / iPadOS / remote PCs)
  if (isRemoteWebClient() && !hasNativeMultiHost()) {
    const list = loadClientBrowserHosts();
    const cur = list.find((x) => x.host_id === hostId || (x.base_url || "").toLowerCase() === location.origin.toLowerCase());
    if (cur) {
      cur.alt_urls = cur.alt_urls || {};
      if (lanPair) cur.alt_urls.lan = lanPair;
      if (customPair) cur.alt_urls.mesh = customPair;
      if (pubPair) {
        cur.alt_urls.tunnel = pubPair;
        // If this entry is currently pointing to a public tunnel OR explicitly auto-healed, update primary URL automatically!
        if (opts.autoHealed || classifyHostUrlTransport(cur.url || cur.base_url) === "tunnel") {
          cur.url = pubPair;
          cur.base_url = pubBase;
          cur.updated_at = Date.now();
        }
      }
      if (hostName && (!cur.name || cur.name === location.host)) cur.name = hostName;
      saveClientBrowserHosts(list);
    }
  }
}

async function tryAutoFallbackToLiveHostEndpoint() {
  if (!isRemoteWebClient() || hasNativeMultiHost()) return false;
  const st = state.remoteStatus || {};
  const list = loadClientBrowserHosts();
  const cur = list.find(
    (x) => (st.host_id && x.host_id === st.host_id) || (x.base_url || "").toLowerCase() === location.origin.toLowerCase()
  );
  if (!cur || !cur.alt_urls) return false;
  const candidates = [cur.alt_urls.lan, cur.alt_urls.mesh, cur.alt_urls.tunnel]
    .filter((u) => u && _extractOrigin(u).toLowerCase() !== location.origin.toLowerCase());
  for (const candUrl of candidates) {
    const origin = _extractOrigin(candUrl);
    try {
      const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      const timer = ctrl ? setTimeout(() => ctrl.abort(), 2800) : null;
      const r = await fetch(`${origin}/api/remote/ping?t=${Date.now()}`, {
        mode: "cors",
        cache: "no-store",
        headers: { "serveo-skip-browser-warning": "true", "tunnl-skip-browser-warning": "true", "ngrok-skip-browser-warning": "true", Accept: "application/json" },
        signal: ctrl ? ctrl.signal : undefined,
      });
      if (timer) clearTimeout(timer);
      if (r.ok) {
        const j = await r.json().catch(() => null);
        if (j && j.ok && j.enabled !== false) {
          showToast("🔄 检测到该主电脑有更快可用线路，正在自动无缝切换…", 2600);
          const enc = _encodeHostsHash(loadClientBrowserHosts());
          const clean = String(candUrl).split("#")[0];
          location.href = enc ? `${clean}#aether_hosts=${enc}` : clean;
          return true;
        }
      }
    } catch {}
  }
  return false;
}

function syncCurrentRemoteHostIntoDirectory() {
  if (!isRemoteWebClient() || hasNativeMultiHost()) return;
  const st = state.remoteStatus || {};
  const pairUrl = getMobilePairUrl();
  if (!pairUrl || /127\.0\.0\.1|localhost/i.test(pairUrl)) return;
  const alts = {};
  if (st.pair_url && !/127\.0\.0\.1|localhost/i.test(st.pair_url)) alts.lan = st.pair_url;
  if (st.custom_pair_url) alts.mesh = st.custom_pair_url;
  if (st.public_tunnel?.running && st.public_tunnel?.pair_url) alts.tunnel = st.public_tunnel.pair_url;
  upsertClientBrowserHost({
    host_id: st.host_id || "",
    name: st.host_name || location.host,
    url: pairUrl,
    base_url: location.origin,
    alt_urls: alts,
  });
}

function _openExternalOrPopupUrl(targetUrl, title, newWindow = false, slotKey = "") {
  const cleanUrl = String(targetUrl || "").trim();
  if (!cleanUrl) return;
  if (window.pywebview?.api?.open_remote_host_window) {
    window.pywebview.api.open_remote_host_window(cleanUrl, title || "星屿 · 远端主机", Boolean(newWindow), slotKey || "");
    return;
  }
  if (window.pywebview?.api?.open_browser_window) {
    window.pywebview.api.open_browser_window(cleanUrl);
    return;
  }
  if (!newWindow) {
    location.href = cleanUrl;
    return;
  }
  const win = window.open(cleanUrl, "_blank", "noopener");
  if (!win) {
    const a = document.createElement("a");
    a.href = cleanUrl;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    a.remove();
  }
}

async function _notifyRemoteHostUnpairDirect(rawUrl) {
  const origin = _extractOrigin(rawUrl);
  if (!origin) return false;
  const tok = _extractPairTokenFromUrl(rawUrl);
  const cid = getOrCreateClientUid();
  const isSameOrigin = origin.toLowerCase() === location.origin.toLowerCase();
  const headers = {
    "Content-Type": "application/json",
    "serveo-skip-browser-warning": "true",
    ...(cid ? { "X-Aether-Client-Id": cid } : {}),
    ...(tok ? { Authorization: `Bearer ${tok}` } : {}),
  };
  if (isSameOrigin) {
    const sid = getStoredRemoteSid();
    if (sid) headers["X-Aether-Session"] = sid;
  }
  try {
    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => ctrl.abort(), 3500) : null;
    const res = await fetch(`${origin}/api/remote/unpair-self`, {
      method: "POST",
      mode: isSameOrigin ? "same-origin" : "cors",
      credentials: isSameOrigin ? "same-origin" : "omit",
      headers: { ...headers, "tunnl-skip-browser-warning": "true", "ngrok-skip-browser-warning": "true" },
      body: JSON.stringify({ token: tok, client_id: cid }),
      signal: ctrl ? ctrl.signal : undefined,
    });
    if (timer) clearTimeout(timer);
    return res.ok;
  } catch {
    return false;
  }
}

function renderHostSwitcherPill() {
  const nameEl = $("host-sw-name");
  const subEl = $("host-sw-sub");
  const badgeEl = $("host-sw-badge");
  if (!nameEl || !subEl || !badgeEl) return;
  const st = state.remoteStatus || {};
  const hName = st.host_name || (isRemoteWebClient() ? location.host : "本机工作台");

  if (hasNativeMultiHost()) {
    let cnt = 1;
    try {
      const list = JSON.parse(window.AetherNative.getSavedHostsJson() || "[]");
      cnt = Math.max(1, list.length);
    } catch {}
    nameEl.textContent = `🌐 ${hName}`;
    subEl.textContent = cnt > 1 ? `已同时保持 ${cnt} 台主电脑 · 点击切换` : "点击扫码添加更多主电脑";
    badgeEl.textContent = `${cnt} 台 ▾`;
  } else if (isRemoteWebClient()) {
    syncCurrentRemoteHostIntoDirectory();
    const list = loadClientBrowserHosts();
    const cnt = Math.max(1, list.length);
    nameEl.textContent = `🌐 ${hName}`;
    subEl.textContent = cnt > 1 ? `多主机同时登录 (${cnt} 台) · 点此切换` : "点击添加更多主电脑随时切换";
    badgeEl.textContent = `${cnt} 台 ▾`;
  } else {
    nameEl.textContent = `💻 ${hName}`;
    const cnt = (state.savedHostsCount || 0) + 1;
    subEl.textContent = cnt > 1 ? `本机 + ${cnt - 1} 台远端主机 · 点此切换` : "本机主工作台 · 可添加多台远端电脑";
    badgeEl.textContent = cnt > 1 ? `${cnt} 台 ▾` : "多主机 ▾";
  }
}

async function openMultiHostModal(fromRemote = false) {
  const isNative = hasNativeMultiHost();
  const isRemote = isRemoteWebClient();
  const st = state.remoteStatus || {};
  const curHostId = st.host_id || "";
  const curOrigin = location.origin;
  const canSeeRelay = isRemote && Boolean(st.allow_remote_relay);

  let hosts = [];
  let relayHosts = [];
  let activeNativeId = "";
  if (isNative) {
    try {
      hosts = JSON.parse(window.AetherNative.getSavedHostsJson() || "[]").map((h) => ({
        id: h.id,
        host_id: h.host_id || "",
        name: h.name || "星屿主电脑",
        url: h.pair_url || h.base_url || "",
        base_url: h.base_url || "",
        disconnected: Boolean(h.disconnected),
      }));
      activeNativeId = window.AetherNative.getActiveHostId?.() || "";
    } catch { hosts = []; }
  } else if (isRemote) {
    syncCurrentRemoteHostIntoDirectory();
    hosts = loadClientBrowserHosts();
  } else {
    const res = await api("/api/hosts").catch(() => ({ hosts: [] }));
    hosts = (res.hosts || []).map((h) => ({
      id: h.id,
      host_id: h.remote_host_id || h.host_id || "",
      name: h.name,
      url: h.url,
      base_url: _extractOrigin(h.url),
      note: h.note || "",
    }));
    state.savedHostsCount = hosts.length;
    renderHostSwitcherPill();
  }

  // Strictly zero-knowledge nested relay: ONLY query Host B's saved hosts when Host B explicitly granted relay permission!
  if (canSeeRelay) {
    try {
      const rRes = await api("/api/hosts");
      relayHosts = (rRes.hosts || []).map((h) => ({
        id: h.id,
        host_id: h.remote_host_id || h.host_id || "",
        name: h.name,
        url: h.url,
        base_url: _extractOrigin(h.url),
        note: h.note || "",
      }));
    } catch {
      relayHosts = [];
    }
  }

  const localSelfCard = !isRemote
    ? `
      <div class="host-card current-host-card">
        <div style="flex:1;min-width:0">
          <div style="font-size:13.5px;font-weight:650">💻 ${escapeHtml(st.host_name || "本机工作台")} <span class="dot-pill ok" style="margin-left:4px">当前本机</span></div>
          <div class="muted-text" style="font-size:11.2px">本机直连工作台${st.enabled ? ` · 远程接入已开 (${escapeHtml(st.base_url || "")})` : " · 远程接入未开启"}</div>
        </div>
        <button type="button" id="btn-mh-edit-self" class="mini-btn ghost">远程设置</button>
      </div>`
    : "";

  const renderHostCardHtml = (h, opts = {}) => {
    const scope = opts.relay ? "relay" : "own";
    const probeKey = `${scope}-${h.id}`;
    const isCurrent = !opts.relay && (isNative
      ? (h.id === activeNativeId)
      : (isRemote && ((curHostId && h.host_id === curHostId) || (h.base_url || "").toLowerCase() === curOrigin.toLowerCase())));
    const transport = classifyHostUrlTransport(h.url || h.base_url);
    const cleanAddr = (h.base_url || _extractOrigin(h.url || "")).replace(/^https?:\/\//, "");
    const switchLabel = opts.relay ? "🚀 级联进入" : "🚀 切换进入";
    return `
      <div class="host-card ${isCurrent ? "current-host-card" : ""}">
        <div style="flex:1;min-width:0">
          <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;font-size:13.5px;font-weight:650">
            <span>🖥️ ${escapeHtml(h.name)}</span>
            ${transportBadgeHtml(transport)}
            ${isCurrent ? `<span class="dot-pill ok">当前使用</span>` : ""}
          </div>
          <div class="muted-text" style="font-size:11.2px;word-break:break-all;margin-top:2px">${escapeHtml(cleanAddr)}${h.note ? ` · ${escapeHtml(h.note)}` : ""}</div>
          <div class="muted-text" id="host-probe-${escapeHtml(probeKey)}" style="font-size:11.2px;margin-top:3px">${isCurrent ? "🟢 已连接并保持登录" : "检测在线状态中…"}</div>
        </div>
        <div style="display:flex;gap:5px;flex-shrink:0;flex-wrap:wrap;justify-content:flex-end">
          ${isCurrent ? "" : `<button type="button" class="mini-btn" data-switch-host="${escapeHtml(h.id)}" data-switch-scope="${scope}" data-switch-name="${escapeHtml(h.name)}" data-switch-url="${escapeHtml(h.url)}">${switchLabel}</button>`}
          ${!isNative && !isCurrent ? `<button type="button" class="mini-btn ghost" data-newtab-host="${escapeHtml(h.url)}" data-newtab-name="${escapeHtml(h.name)}" title="在新窗口并排同时操控">↗ 并排开</button>` : ""}
          <button type="button" class="mini-btn ghost" data-edit-host="${escapeHtml(h.id)}" data-edit-scope="${scope}" data-edit-name="${escapeHtml(h.name)}" data-edit-url="${escapeHtml(h.url)}">编辑</button>
          <button type="button" class="mini-btn ghost" data-copy-host="${escapeHtml(h.url)}">复制</button>
          <button type="button" class="mini-btn ghost" data-del-host="${escapeHtml(h.id)}" data-del-scope="${scope}" data-del-name="${escapeHtml(h.name)}" data-del-url="${escapeHtml(h.url)}" style="color:var(--err-dot)">删</button>
        </div>
      </div>`;
  };

  const listHtml = hosts.length
    ? hosts.map((h) => renderHostCardHtml(h, { relay: false })).join("")
    : `<div class="muted-text" style="padding:14px;text-align:center">暂未添加其他主电脑。${isNative ? "点上方「📷 扫码添加新主电脑」或在下方粘贴配对链接，即可在同一台手机上同时管理多台电脑！" : "在下方粘贴目标电脑的配对链接并保存，即可同时保持多台主电脑登录、一键随时切换！"}</div>`;

  const relaySectionHtml = canSeeRelay
    ? `
      <div class="mh-section-head">
        <span>🔗 经由「${escapeHtml(st.host_name || location.host)}」授权的级联主机（嵌套套娃 · ${relayHosts.length} 台）</span>
      </div>
      <div class="host-list">
        ${relayHosts.length
          ? relayHosts.map((h) => renderHostCardHtml(h, { relay: true })).join("")
          : `<div class="muted-text" style="padding:10px;text-align:center;font-size:12px">该主电脑已授权嵌套操控，但暂未保存其他下游电脑，可在下方选择「添加到当前主电脑的级联列表」。</div>`}
      </div>`
    : "";

  const topScanBtn = isNative
    ? `<button type="button" id="btn-mh-scan-qr" class="mini-btn" style="width:100%;height:40px;margin-bottom:10px">📷 扫码添加 / 登录新主电脑（不影响已登录电脑）</button>`
    : "";

  openModal("多主电脑同时登录与切换中心", `
    ${topScanBtn}
    <div class="auth-panel" style="margin-bottom:8px;gap:4px;font-size:12px;line-height:1.55">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
        <div style="font-weight:600">✨ 一台设备同时管理多台主电脑（独立 30 天免密会话，互不踢下线）</div>
        <button type="button" id="btn-mh-refresh-all" class="mini-btn ghost" style="padding:3px 9px;font-size:11.5px">↻ 刷新在线状态</button>
      </div>
      <div class="muted-text">每台主电脑各自保持独立登录态；切换或并排打开后可同时操控多台主机，若公网地址变更可点卡片「编辑」即时更新。</div>
    </div>
    <div class="host-list">${localSelfCard}${listHtml}</div>
    ${relaySectionHtml}
    <div class="auth-panel" style="margin-top:10px;display:flex;flex-direction:column;gap:7px">
      <strong>+ 添加新主电脑</strong>
      <input id="host-name" class="auth-input" placeholder="主机名称（如：家里台式机 / 办公室主力机 / 云主机）" />
      <input id="host-url" class="auth-input" placeholder="粘贴配对链接（如 http://192.168.x.x:18766/p/... 或 https://.../p/...）" />
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
        ${canSeeRelay
          ? `<label style="display:flex;align-items:center;gap:5px;font-size:11.8px;cursor:pointer"><input type="checkbox" id="host-add-as-relay" /> <span>保存到「${escapeHtml(st.host_name || "主电脑")}」的级联列表</span></label>`
          : `<span></span>`}
        <button type="button" id="btn-host-add" class="mini-btn">保存并加入列表</button>
      </div>
    </div>
    ${fromRemote ? `<div class="modal-footer" style="justify-content:flex-start"><button type="button" id="btn-host-back-remote" class="mini-btn ghost">← 返回远程与手机连入</button></div>` : ""}
  `);

  $("btn-host-back-remote")?.addEventListener("click", () => openRemoteAccessModal(true));
  $("btn-mh-edit-self")?.addEventListener("click", () => openRemoteAccessModal(false));
  $("btn-mh-scan-qr")?.addEventListener("click", () => {
    closeModal();
    try { window.AetherNative?.openQrScanner?.(); } catch {}
  });

  const probeOneHostCard = async (h, scope) => {
    const probeKey = `${scope}-${h.id}`;
    const slot = $(`host-probe-${probeKey}`);
    if (!slot || slot.textContent.includes("已连接并保持登录")) return;
    slot.textContent = "检测在线状态中…";
    const transport = classifyHostUrlTransport(h.url || h.base_url);

    // Desktop (!isRemote) or Authorized Relay (scope === "relay") uses backend server-side probe (zero CORS, bypasses Serveo interstitial!)
    if (!isRemote || scope === "relay") {
      try {
        const p = await api("/api/hosts/probe", { method: "POST", body: JSON.stringify({ url: h.url }) });
        const el = $(`host-probe-${probeKey}`);
        if (!el) return;
        if (p.online) {
          el.innerHTML = `<span style="color:var(--ok-dot,#1d9a64);font-weight:600">🟢 在线 · ${p.latency_ms}ms</span>${p.host_name ? ` · ${escapeHtml(p.host_name)}` : ""}`;
        } else if (p.ephemeral_dead && transport === "tunnel") {
          el.innerHTML = `<span style="color:var(--err-dot)">⚠️ 临时公网穿透已失效（可点「编辑」换新链接或「删」清理）</span>`;
        } else {
          el.textContent = `⚪ ${p.error || "未开启远程 / 离线"}`;
        }
      } catch {
        const el = $(`host-probe-${probeKey}`);
        if (el) el.textContent = "⚪ 离线";
      }
      return;
    }

    // Remote browser probing its own directly paired hosts
    const origin = _extractOrigin(h.url || h.base_url);
    const t0 = performance.now();
    try {
      const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      const timer = ctrl ? setTimeout(() => ctrl.abort(), 5000) : null;
      const r = await fetch(`${origin}/api/remote/ping?t=${Date.now()}`, {
        mode: "cors",
        cache: "no-store",
        headers: { "serveo-skip-browser-warning": "true", "tunnl-skip-browser-warning": "true", "ngrok-skip-browser-warning": "true", Accept: "application/json" },
        signal: ctrl ? ctrl.signal : undefined,
      });
      if (timer) clearTimeout(timer);
      const el = $(`host-probe-${probeKey}`);
      if (!el) return;
      const ms = Math.round(performance.now() - t0);
      if (r.ok) {
        const j = await r.json().catch(() => null);
        if (j && j.ok && j.enabled !== false) {
          el.innerHTML = `<span style="color:var(--ok-dot,#1d9a64);font-weight:600">🟢 在线 · ${ms}ms</span>${j.host_name ? ` · ${escapeHtml(j.host_name)}` : ""}`;
          return;
        }
      }
      if (r.status === 403 || (transport === "tunnel" && [404, 502, 503, 504].includes(r.status))) {
        el.innerHTML = transport === "tunnel"
          ? `<span style="color:var(--err-dot)">⚠️ 临时公网穿透已失效（可点「编辑」换新链接或「删」清理）</span>`
          : `⚪ 主电脑已关闭远程接入（固定地址已保留）`;
        return;
      }
      el.textContent = "⚪ 未开启远程 / 离线";
    } catch {
      const el = $(`host-probe-${probeKey}`);
      if (!el) return;
      el.textContent = transport === "tunnel"
        ? "🌐 公网通道（受跨域安全页限制，点「切换进入」直连验证）"
        : "⚪ 未开启远程或跨网不可达";
    }
  };

  const runAllProbes = async () => {
    const tasks = [
      ...hosts.map((h) => probeOneHostCard(h, "own")),
      ...relayHosts.map((h) => probeOneHostCard(h, "relay")),
    ];
    await Promise.allSettled(tasks);
  };

  runAllProbes();

  $("btn-mh-refresh-all")?.addEventListener("click", async (e) => {
    const restore = setBtnLoading(e.currentTarget, "刷新中…");
    try {
      await runAllProbes();
      showToast("✅ 已完成全部主电脑在线状态检测");
    } finally {
      restore();
    }
  });

  // Only carry client's OWN direct hosts (NEVER leak Host B's private relay list into another origin's storage!)
  const buildSyncedTargetUrl = (rawUrl, includeSelf = true) => {
    const allToCarry = [...hosts];
    if (includeSelf && !isRemote && st.enabled && st.pair_url) {
      allToCarry.unshift({
        id: "self_" + (st.host_id || "local"),
        host_id: st.host_id || "",
        name: st.host_name || "主电脑",
        url: (st.public_tunnel?.running && st.public_tunnel?.pair_url) ? st.public_tunnel.pair_url : st.pair_url,
        base_url: (st.public_tunnel?.running && st.public_tunnel?.public_url) ? st.public_tunnel.public_url : (st.base_url || ""),
      });
    }
    const enc = _encodeHostsHash(allToCarry);
    const clean = String(rawUrl || "").split("#")[0];
    return enc ? `${clean}#aether_hosts=${enc}` : clean;
  };

  document.querySelectorAll("[data-copy-host]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await copyTextToClipboard(btn.dataset.copyHost || "");
      showToast("已复制主机配对链接");
    });
  });

  document.querySelectorAll("[data-switch-host]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const hid = btn.dataset.switchHost;
      const scope = btn.dataset.switchScope;
      const hName = btn.dataset.switchName || "远端主机";
      const rawUrl = btn.dataset.switchUrl;
      closeModal();
      if (isNative && scope !== "relay") {
        window.AetherNative.switchToHost(hid);
      } else if (isNative && scope === "relay") {
        window.AetherNative.connectUrl(rawUrl);
      } else {
        const target = buildSyncedTargetUrl(rawUrl, scope !== "relay");
        _openExternalOrPopupUrl(target, `星屿 · ${hName}`, false, `${scope}_${hid}`);
      }
    });
  });

  document.querySelectorAll("[data-newtab-host]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const hName = btn.dataset.newtabName || "远端主机";
      const target = buildSyncedTargetUrl(btn.dataset.newtabHost, true);
      closeModal();
      _openExternalOrPopupUrl(target, `星屿 · ${hName}`, true, "");
    });
  });

  document.querySelectorAll("[data-edit-host]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const hid = btn.dataset.editHost;
      const scope = btn.dataset.editScope;
      const curName = btn.dataset.editName || "";
      const curUrl = btn.dataset.editUrl || "";
      openModal("编辑主电脑名称与连接地址", `
        <div style="display:flex;flex-direction:column;gap:10px">
          <label class="field-label">主机名称
            <input id="mh-edit-name" class="auth-input" value="${escapeHtml(curName)}" placeholder="输入主机名称…" />
          </label>
          <label class="field-label">配对 / 访问链接（公网隧道更新后直接粘贴替换即可）
            <input id="mh-edit-url" class="auth-input" value="${escapeHtml(curUrl)}" placeholder="http://... 或 https://.../p/..." />
          </label>
        </div>
        <div class="modal-footer">
          <button type="button" id="mh-edit-cancel" class="mini-btn ghost">取消</button>
          <button type="button" id="mh-edit-ok" class="mini-btn">保存并重新检测</button>
        </div>
      `);
      $("mh-edit-cancel").onclick = () => openMultiHostModal(fromRemote);
      $("mh-edit-ok").onclick = async () => {
        const nv = ($("mh-edit-name")?.value || "").trim();
        const uv = ($("mh-edit-url")?.value || "").trim();
        if (!uv) { showToast("访问链接不能为空"); return; }
        const finalName = nv || _extractOrigin(uv).replace(/^https?:\/\//, "");
        const restore = setBtnLoading($("mh-edit-ok"), "保存中…");
        try {
          if (scope === "relay" || !isRemote) {
            await api("/api/hosts", { method: "POST", body: JSON.stringify({ id: hid, name: finalName, url: uv }) });
          } else if (isNative) {
            if (typeof window.AetherNative.updateHost === "function") {
              window.AetherNative.updateHost(hid, finalName, uv);
            } else {
              window.AetherNative.deleteHost(hid);
              window.AetherNative.saveOrUpdateHost(finalName, uv);
            }
          } else {
            const list = loadClientBrowserHosts();
            const it = list.find((x) => x.id === hid);
            if (it) {
              it.name = finalName;
              it.url = uv;
              it.base_url = _extractOrigin(uv);
              it.updated_at = Date.now();
              saveClientBrowserHosts(list);
            }
          }
          renderHostSwitcherPill();
          showToast("✅ 已更新主机信息，正在重新检测在线状态…");
          openMultiHostModal(fromRemote);
        } catch (err) {
          showToast(`更新失败：${err.message || err}`, 3800);
        } finally {
          restore();
        }
      };
    });
  });

  document.querySelectorAll("[data-del-host]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const hid = btn.dataset.delHost;
      const scope = btn.dataset.delScope;
      const hName = btn.dataset.delName || "该主电脑";
      const hUrl = btn.dataset.delUrl || "";
      const isDeletingCurrentRemote = isRemote && scope === "own" && _extractOrigin(hUrl).toLowerCase() === curOrigin.toLowerCase();

      openModal("确认移除主电脑配对", `
        <div style="font-size:13px;line-height:1.65">
          确定要删除主电脑 <strong>${escapeHtml(hName)}</strong> 的配对信息吗？<br/>
          <span class="muted-text">删除后，将同步通知该主电脑从「已配对设备」中动态清除本设备${isDeletingCurrentRemote ? "，并断开当前远程连接" : ""}。</span>
        </div>
        <div class="modal-footer" style="justify-content:flex-end;gap:8px">
          <button type="button" id="mh-del-cancel" class="mini-btn ghost">取消</button>
          <button type="button" id="mh-del-confirm" class="mini-btn danger">确认删除</button>
        </div>
      `);
      $("mh-del-cancel").onclick = () => openMultiHostModal(fromRemote);
      $("mh-del-confirm").onclick = async () => {
        const cbtn = $("mh-del-confirm");
        const restore = setBtnLoading(cbtn, "移除中…");
        try {
          if (scope === "relay" || !isRemote) {
            const cid = encodeURIComponent(getOrCreateClientUid());
            await api(`/api/hosts/${encodeURIComponent(hid)}?notify_remote=true&client_id=${cid}`, { method: "DELETE" });
          } else if (isNative) {
            await _notifyRemoteHostUnpairDirect(hUrl);
            window.AetherNative.deleteHost(hid);
          } else {
            await _notifyRemoteHostUnpairDirect(hUrl);
            saveClientBrowserHosts(loadClientBrowserHosts().filter((x) => x.id !== hid));
          }
          renderHostSwitcherPill();
          showToast(`已移除主电脑「${hName}」并同步清除配对状态`);
          if (isDeletingCurrentRemote) {
            closeModal();
            notifyRemoteDisconnected(`已主动移除主电脑「${hName}」并解除配对。`, { removed: true, reason: "unpaired_self" });
            return;
          }
          openMultiHostModal(fromRemote);
        } catch (err) {
          showToast(`移除失败：${err.message || err}`, 3800);
          openMultiHostModal(fromRemote);
        } finally {
          restore();
        }
      };
    });
  });

  $("btn-host-add")?.addEventListener("click", async () => {
    const btn = $("btn-host-add");
    const nameVal = ($("host-name")?.value || "").trim();
    const urlVal = ($("host-url")?.value || "").trim();
    const saveAsRelay = Boolean($("host-add-as-relay")?.checked) && canSeeRelay;
    if (!urlVal) { showToast("请先粘贴目标主电脑的配对链接"); return; }
    const restore = setBtnLoading(btn, "保存中…");
    try {
      const cleanName = nameVal || _extractOrigin(urlVal).replace(/^https?:\/\//, "");
      if (saveAsRelay || !isRemote) {
        // Probe first to learn stable remote_host_id so updating a renewed public tunnel URL deduplicates cleanly!
        let rhid = "";
        let probedName = "";
        try {
          const p = await api("/api/hosts/probe", { method: "POST", body: JSON.stringify({ url: urlVal }) });
          if (p && p.host_id) rhid = p.host_id;
          if (p && p.host_name) probedName = p.host_name;
        } catch {}
        await api("/api/hosts", {
          method: "POST",
          body: JSON.stringify({
            name: nameVal || probedName || cleanName,
            url: urlVal,
            remote_host_id: rhid,
          }),
        });
      } else if (isNative) {
        window.AetherNative.saveOrUpdateHost(nameVal, urlVal);
      } else {
        upsertClientBrowserHost({ name: cleanName, url: urlVal, forceName: Boolean(nameVal) });
      }
      renderHostSwitcherPill();
      showToast("✅ 主电脑已加入多主机列表（可随时切换）");
      openMultiHostModal(fromRemote);
    } catch (err) {
      showToast(err.message || "保存失败");
    } finally {
      restore();
    }
  });
}

async function loadPlatformInfo() {
  try {
    state.platform = await api("/api/system/platform");
  } catch {}
}

// ---------- Wiring Events ----------

function wireEvents() {
  // Antigravity-style right-click context menu (Cut / Copy / Paste / Select All) on all inputs & textareas
  installInputContextMenu();

  // Frameless custom titlebar drag across entire blank bar, double-click maximize, & 8-edge resize
  const tb = $("titlebar");
  tb.addEventListener("mousedown", (e) => {
    if (e.button !== 0 || e.target.closest("button, select, input")) return;
    window.pywebview?.api?.win_start_drag?.();
  });
  tb.addEventListener("dblclick", (e) => {
    if (e.target.closest("button, select, input")) return;
    window.pywebview?.api?.win_toggle_maximize?.();
  });
  document.querySelectorAll(".win-resize").forEach((h) => {
    h.addEventListener("mousedown", (e) => {
      if (e.button === 0) window.pywebview?.api?.win_start_resize?.(h.dataset.edge);
    });
  });
  $("win-min").onclick = () => window.pywebview?.api?.win_minimize?.();
  $("win-max").onclick = () => window.pywebview?.api?.win_toggle_maximize?.();
  $("win-close").onclick = () => window.pywebview?.api?.win_close?.();

  // Topbar Online Update button
  $("btn-update").onclick = () => openUpdateModal();

  // Floating Scroll-to-Bottom button & smart scroll lock
  $("message-list").addEventListener("scroll", updateScrollBottomBtn, { passive: true });
  $("btn-scroll-bottom").onclick = () => scrollToBottom(true, true);

  // Left & Right Symmetric Resizable Sidebars (Unified 260px min for Left, Center & Right!)
  const PANE_MIN = 260;
  const SASH_W = 4;
  const applyPaneWidths = (persist = false) => {
    const appEl = $("app");
    if (!appEl) return;
    const totalW = appEl.clientWidth || window.innerWidth;
    const leftOpen = !appEl.classList.contains("left-collapsed");
    const rightOpen = !appEl.classList.contains("right-collapsed");
    const sashTotal = (leftOpen ? SASH_W : 0) + (rightOpen ? SASH_W : 0);

    let lw = Math.max(PANE_MIN, state.paneWidths.left);
    let rw = Math.max(PANE_MIN, state.paneWidths.right);

    if (leftOpen && rightOpen) {
      const maxBoth = Math.max(PANE_MIN * 2, totalW - sashTotal - PANE_MIN);
      if (lw + rw > maxBoth) {
        const excess = lw + rw - maxBoth;
        const shrinkR = Math.min(rw - PANE_MIN, Math.ceil(excess / 2));
        rw -= shrinkR;
        lw = Math.max(PANE_MIN, lw - (excess - shrinkR));
      }
    } else if (leftOpen) {
      lw = Math.min(lw, Math.max(PANE_MIN, totalW - sashTotal - PANE_MIN));
    } else if (rightOpen) {
      rw = Math.min(rw, Math.max(PANE_MIN, totalW - sashTotal - PANE_MIN));
    }

    state.paneWidths.left = Math.round(lw);
    state.paneWidths.right = Math.round(rw);
    appEl.style.setProperty("--left-w", `${state.paneWidths.left}px`);
    appEl.style.setProperty("--right-w", `${state.paneWidths.right}px`);
    if (persist) {
      try {
        localStorage.setItem("aether_left_w", String(state.paneWidths.left));
        localStorage.setItem("aether_right_w", String(state.paneWidths.right));
      } catch {}
    }
  };

  const wireSash = (sashId, side, defaultW) => {
    const sash = $(sashId);
    if (!sash) return;
    sash.addEventListener("dblclick", () => {
      state.paneWidths[side] = defaultW;
      applyPaneWidths(true);
    });
    sash.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      const appEl = $("app");
      const rect = appEl.getBoundingClientRect();
      appEl.classList.add("resizing");
      sash.classList.add("dragging");

      const onMove = (ev) => {
        const leftOpen = !appEl.classList.contains("left-collapsed");
        const rightOpen = !appEl.classList.contains("right-collapsed");
        const sashTotal = (leftOpen ? SASH_W : 0) + (rightOpen ? SASH_W : 0);
        if (side === "left") {
          const otherW = rightOpen ? state.paneWidths.right : 0;
          const maxW = Math.max(PANE_MIN, rect.width - sashTotal - otherW - PANE_MIN);
          state.paneWidths.left = Math.max(PANE_MIN, Math.min(maxW, Math.round(ev.clientX - rect.left)));
        } else {
          const otherW = leftOpen ? state.paneWidths.left : 0;
          const maxW = Math.max(PANE_MIN, rect.width - sashTotal - otherW - PANE_MIN);
          state.paneWidths.right = Math.max(PANE_MIN, Math.min(maxW, Math.round(rect.right - ev.clientX)));
        }
        appEl.style.setProperty("--left-w", `${state.paneWidths.left}px`);
        appEl.style.setProperty("--right-w", `${state.paneWidths.right}px`);
      };
      const onUp = () => {
        appEl.classList.remove("resizing");
        sash.classList.remove("dragging");
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
        applyPaneWidths(true);
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    });
  };

  wireSash("sash-left", "left", 260);
  wireSash("sash-right", "right", 360);
  window.addEventListener("resize", () => applyPaneWidths(false));
  applyPaneWidths(false);

  $("btn-toggle-left").onclick = () => {
    if (isMobileViewport()) {
      if ($("app").classList.contains("mobile-drawer-open")) closeMobileDrawer();
      else openMobileLeftDrawer();
      return;
    }
    const collapsed = $("app").classList.toggle("left-collapsed");
    $("btn-toggle-left").classList.toggle("active", !collapsed);
    applyPaneWidths(false);
  };
  $("mobile-sidebar-backdrop")?.addEventListener("click", closeMobileDrawer);
  $("btn-mob-close-left")?.addEventListener("click", closeMobileDrawer);
  $("btn-mob-search")?.addEventListener("click", () => { openQuickSearchModal(); });
  $("btn-mob-theme-drawer")?.addEventListener("click", () => {
    const curLight = document.body.classList.contains("light");
    applyTheme(curLight ? "dark" : "light", { manual: true });
  });
  $("btn-host-switcher")?.addEventListener("click", () => {
    openMultiHostModal(false);
  });
  $("btn-mob-host-bar")?.addEventListener("click", () => {
    openMultiHostModal(false);
  });
  $("btn-mob-more-bar")?.addEventListener("click", () => { openMobileMoreSheet(); });
  $("btn-mob-new-chat")?.addEventListener("click", () => openCreateRoomModal("group"));
  $("btn-mob-plus")?.addEventListener("click", openMobileQuickToolsSheet);
  $("btn-mobile-more")?.addEventListener("click", openMobileMoreSheet);
  $("btn-close-right-mobile")?.addEventListener("click", closeMobileDrawer);
  $("btn-inbox")?.addEventListener("click", openInboxModal);
  $("btn-skills-mgr")?.addEventListener("click", openSkillsManagerModal);
  $("btn-cp-save")?.addEventListener("click", saveQuickCheckpoint);
  $("btn-cp-list")?.addEventListener("click", openCheckpointsModal);
  $("btn-wf-cfg")?.addEventListener("click", openWorkflowConfigModal);
  $("btn-wf-verify")?.addEventListener("click", runVerifyGateUi);
  $("btn-git-ops")?.addEventListener("click", openGitOpsModal);
  $("btn-remote")?.addEventListener("click", () => openRemoteAccessModal(false));
  $("btn-worktree-toggle")?.addEventListener("click", toggleWorktreeMode);
  $("btn-wt-merge")?.addEventListener("click", mergeActiveWorktree);
  $("btn-wt-discard")?.addEventListener("click", discardActiveWorktree);
  $("btn-toggle-right").onclick = () => {
    if (isMobileViewport()) {
      if ($("app").classList.contains("right-collapsed")) openMobileRightDrawer();
      else closeMobileDrawer();
      return;
    }
    const collapsed = $("app").classList.toggle("right-collapsed");
    $("btn-toggle-right").classList.toggle("active", !collapsed);
    applyPaneWidths(false);
  };

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    state.deferredPwaPrompt = e;
  });

  // Room history navigation & Quick Search
  $("btn-nav-back").onclick = () => {
    if (state.navIndex > 0) {
      state.navIndex -= 1;
      selectRoom(state.navHistory[state.navIndex], true);
    }
  };
  $("btn-nav-fwd").onclick = () => {
    if (state.navIndex < state.navHistory.length - 1) {
      state.navIndex += 1;
      selectRoom(state.navHistory[state.navIndex], true);
    }
  };
  $("btn-quick-search").onclick = openQuickSearchModal;
  $("btn-rename-room").onclick = () => {
    if (isMobileViewport()) openMobileRoomSheet();
    else openRenameRoomModal();
  };

  // Global keyboard shortcuts (Ctrl+B left sidebar, Ctrl+K quick search, Space barge-in during Live)
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "b") {
      e.preventDefault();
      $("btn-toggle-left").click();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      openQuickSearchModal();
    } else if (e.key === "Escape") {
      if (!$("modal-backdrop").classList.contains("hidden")) {
        closeModal();
      } else if (!$("mention-popup").classList.contains("hidden")) {
        hideMentionPopup();
      } else if (state.pendingReply) {
        clearPendingReply();
      } else if (state.crossReviewMode) {
        setCrossReviewMode(false, { focus: false });
      }
    } else if (e.code === "Space" && state.live.active && document.activeElement?.tagName !== "TEXTAREA" && document.activeElement?.tagName !== "INPUT") {
      e.preventDefault();
      liveBargeIn(true);
    }
  });

  // Theme, Engines, Modals
  $("btn-theme").onclick = () => applyTheme(document.body.classList.contains("light") ? "dark" : "light", { manual: true });
  $("btn-refresh-engines").onclick = () => loadEngines(true, { manual: true });
  $("card-codex").onclick = () => openEngineModal("codex");
  $("card-agy").onclick = () => openEngineModal("antigravity");
  $("card-claude").onclick = () => openEngineModal("claude");
  $("card-muse").onclick = () => openEngineModal("muse");
  $("card-deepseek").onclick = () => openEngineModal("deepseek");
  $("card-doubao").onclick = () => openEngineModal("doubao");
  $("modal-close").onclick = closeModal;
  $("modal-backdrop").onclick = (e) => { if (e.target.id === "modal-backdrop") closeModal(); };
  $("lightbox").onclick = () => $("lightbox").classList.add("hidden");

  // Multi-select Group, Single-select 1-on-1 & Mid-chat Invite Member Modals
  $("btn-new-group").onclick = () => openCreateRoomModal("group");
  $("btn-new-single").onclick = () => openCreateRoomModal("single");
  $("btn-invite-peer").onclick = () => openInviteMemberModal();

  // Workspace
  $("btn-open-workspace").onclick = () => {
    if (state.activeRoom?.workspace_dir) api("/api/fs/reveal", { method: "POST", body: JSON.stringify({ path: state.activeRoom.workspace_dir }) });
  };
  $("active-workspace").onclick = () => $("btn-open-workspace").click();
  $("btn-pick-workspace").onclick = async () => {
    if (window.pywebview?.api?.pick_folder) {
      const dir = await window.pywebview.api.pick_folder();
      if (dir && state.activeRoomId) {
        await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ workspace_dir: dir }) });
      }
    } else {
      openModal("切换工作区目录", `
        <input id="ws-manual" class="field-input" value="${escapeHtml(state.activeRoom?.workspace_dir || "")}" />
        <div class="modal-footer"><button id="ws-ok" class="mini-btn">确定</button></div>
      `);
      $("ws-ok").onclick = async () => {
        const dir = $("ws-manual").value.trim();
        const restore = setBtnLoading($("ws-ok"), "切换中…");
        try {
          if (dir && state.activeRoomId) await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ workspace_dir: dir }) });
          closeModal();
        } catch (err) {
          showToast("切换目录失败：" + (err.message || err));
        } finally {
          restore();
        }
      };
    }
  };

  // Self-explaining Collab Mode & Thought Share Popovers, Cross review, Sound
  const toggleHeaderMenu = (kind) => {
    const next = state.openHeaderMenu === kind ? null : kind;
    closeHeaderMenus();
    state.openSteerPopoverId = null;
    if (next === "collab") {
      state.openHeaderMenu = "collab";
      $("menu-collab-mode")?.classList.remove("hidden");
      $("select-collab-mode")?.classList.add("open");
    } else if (next === "thought") {
      state.openHeaderMenu = "thought";
      $("menu-thought-share")?.classList.remove("hidden");
      $("select-thought-share")?.classList.add("open");
    }
  };
  $("select-collab-mode")?.addEventListener("click", (e) => {
    e.stopPropagation();
    toggleHeaderMenu("collab");
  });
  $("select-thought-share")?.addEventListener("click", (e) => {
    e.stopPropagation();
    toggleHeaderMenu("thought");
  });
  $("menu-collab-mode")?.addEventListener("click", (e) => e.stopPropagation());
  $("menu-thought-share")?.addEventListener("click", (e) => e.stopPropagation());

  document.querySelectorAll("[data-collab-opt]").forEach((opt) => {
    opt.addEventListener("click", async () => {
      const val = opt.dataset.collabOpt;
      closeHeaderMenus();
      if (!state.activeRoomId || !val) return;
      if (state.activeRoom) {
        state.activeRoom.collab_mode = val;
        renderHeaderModeControls(state.activeRoom.members.length > 1, val, state.activeRoom.thought_share || "facts");
        renderRelayOrderBar();
      }
      await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ collab_mode: val, emit_divider: false }) });
    });
  });
  document.querySelectorAll("[data-thought-opt]").forEach((opt) => {
    opt.addEventListener("click", async () => {
      const val = opt.dataset.thoughtOpt;
      closeHeaderMenus();
      if (!state.activeRoomId || !val) return;
      if (state.activeRoom) {
        state.activeRoom.thought_share = val;
        const mVal = state.activeRoom.collab_mode === "relay" || state.activeRoom.collab_mode === "pipeline" ? "relay" : "natural";
        renderHeaderModeControls(state.activeRoom.members.length > 1, mVal, val);
      }
      await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ thought_share: val, emit_divider: false }) });
    });
  });
  document.addEventListener("click", () => {
    if (state.openHeaderMenu) closeHeaderMenus();
    if (state.openSteerPopoverId) {
      state.openSteerPopoverId = null;
      renderPendingQueueStrip(true);
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (state.openHeaderMenu) closeHeaderMenus();
      if (state.openSteerPopoverId) {
        state.openSteerPopoverId = null;
        renderPendingQueueStrip(true);
      }
    }
  });
  $("btn-cross-review").onclick = () => {
    if (!state.activeRoom || state.activeRoom.members.length <= 1) return;
    setCrossReviewMode(!state.crossReviewMode);
  };
  $("btn-sound").onclick = () => {
    state.soundEnabled = !state.soundEnabled;
    $("btn-sound").classList.toggle("active", state.soundEnabled);
    $("icon-bell-on").classList.toggle("hidden", !state.soundEnabled);
    $("icon-bell-off").classList.toggle("hidden", state.soundEnabled);
  };

  // Live Call Controls (per-member voice selectors are wired dynamically inside renderLiveOrbs)
  $("btn-live-call").onclick = startLiveCall;
  $("live-btn-hangup").onclick = stopLiveCall;
  $("live-btn-barge").onclick = () => liveBargeIn(true);
  $("live-btn-settings").onclick = openLiveSettingsModal;
  $("live-btn-mute").onclick = () => {
    state.live.muted = !state.live.muted;
    $("live-btn-mute").textContent = state.live.muted ? "取消静音" : "静音";
    setLiveOrbState("user", false, state.live.muted ? "已静音" : "自动聆听中");
  };
  $("live-mode-vad").onclick = () => {
    state.live.mode = "vad";
    $("live-mode-vad").classList.add("active");
    $("live-mode-ptt").classList.remove("active");
    $("live-btn-talk").classList.add("hidden");
    setLiveOrbState("user", false, "自动聆听中");
  };
  $("live-mode-ptt").onclick = () => {
    state.live.mode = "ptt";
    $("live-mode-ptt").classList.add("active");
    $("live-mode-vad").classList.remove("active");
    $("live-btn-talk").classList.remove("hidden");
    setLiveOrbState("user", false, "点击开始说话");
  };
  $("live-btn-talk").onclick = () => {
    const L = state.live;
    if (!L.recordingManual) {
      liveBargeIn(false);
      L.vadPcm = [];
      L.recordingManual = true;
      $("live-btn-talk").textContent = "说完了 · 发送";
      setLiveOrbState("user", true, "正在说话…");
    } else {
      L.recordingManual = false;
      const cap = L.vadPcm;
      L.vadPcm = [];
      $("live-btn-talk").textContent = "开始说话";
      setLiveOrbState("user", false, "识别中…");
      handleLiveUserAudio(cap, L.vadSampleRate);
    }
  };

  // Bottom Native Controls
  const bindCtrl = (elId, field, extraHook) => {
    $(elId).onchange = async (e) => {
      if (extraHook) extraHook();
      if (!state.activeRoomId) return;
      if (state.activeRoom) state.activeRoom[field] = e.target.value;
      renderMobileControlsSummary();
      await api(`/api/rooms/${state.activeRoomId}`, { method: "PATCH", body: JSON.stringify({ [field]: e.target.value, emit_divider: true }) });
    };
  };
  bindCtrl("sel-codex-model", "codex_model", refreshCodexEffortOptions);
  bindCtrl("sel-codex-effort", "codex_effort");
  bindCtrl("sel-codex-approval", "codex_approval");
  bindCtrl("sel-codex-sandbox", "codex_sandbox");
  bindCtrl("sel-agy-model", "agy_model");
  bindCtrl("sel-agy-effort", "agy_effort");
  bindCtrl("sel-agy-mode", "agy_mode");

  // Files & Voice (dynamic @ chips are bound inside syncBottomControls)
  $("btn-attach-file").onclick = async () => {
    if (window.pywebview?.api?.pick_files) {
      const paths = await window.pywebview.api.pick_files();
      for (const p of paths) await attachLocalPath(p);
    } else {
      const inp = document.createElement("input");
      inp.type = "file";
      inp.multiple = true;
      inp.onchange = async () => { for (const f of inp.files) await uploadFileObj(f); };
      inp.click();
    }
  };
  $("btn-attach-folder").onclick = async () => {
    if (window.pywebview?.api?.pick_folder) {
      const dir = await window.pywebview.api.pick_folder();
      if (dir) await attachLocalPath(dir);
    }
  };
  $("btn-voice").onclick = toggleComposerVoice;

  // Unified Morphing Send / Stop Button (Antigravity-style: ■ when busy & empty, ↑ when typing!)
  const doStopAll = async (triggerBtn = null) => {
    if (!state.activeRoomId) return;
    const restore = setBtnLoading(triggerBtn, "中止中…");
    try {
      await api(`/api/rooms/${state.activeRoomId}/stop`, { method: "POST", body: JSON.stringify({}) });
    } catch (err) {
      showToast("中止失败：" + (err.message || err));
    } finally {
      restore();
    }
  };
  $("btn-send").onclick = () => {
    if (isStopActionMode()) doStopAll();
    else sendCurrentMessage();
  };
  $("btn-stop-top").onclick = () => doStopAll($("btn-stop-top"));

  const inp = $("composer-input");
  inp.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendCurrentMessage(); }
    else if (e.key === "Escape") {
      if (!$("mention-popup").classList.contains("hidden")) {
        hideMentionPopup();
      } else if (state.pendingReply) {
        clearPendingReply();
      } else if (state.crossReviewMode) {
        setCrossReviewMode(false, { focus: false });
      }
    }
  });
  inp.addEventListener("input", () => {
    updateComposerActionBtn();
    renderRoutingPreview();
    handleMentionAutocomplete();
  });
  inp.addEventListener("paste", async (e) => {
    for (const item of e.clipboardData?.items || []) {
      if (item.kind === "file") { const f = item.getAsFile(); if (f) await uploadFileObj(f); }
    }
  });

  // Drag & Drop (ignore internal relay-order chip drags!)
  const dz = $("drop-zone");
  const isFileDrag = (e) => state.relayDragIndex < 0 && Array.from(e.dataTransfer?.types || []).includes("Files");
  dz.addEventListener("dragover", (e) => { if (!isFileDrag(e)) return; e.preventDefault(); dz.classList.add("drag-over"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("drag-over"));
  dz.addEventListener("drop", async (e) => {
    if (!isFileDrag(e)) { dz.classList.remove("drag-over"); return; }
    e.preventDefault();
    dz.classList.remove("drag-over");
    for (const f of e.dataTransfer?.files || []) {
      if (f.path) await attachLocalPath(f.path);
      else await uploadFileObj(f);
    }
  });

  // Right Tabs, Host File Explorer, Browser Design Mode, Terminal & Memory
  document.querySelectorAll(".rtab").forEach((tab) => {
    tab.onclick = () => switchRightTab(tab.dataset.tab);
  });
  let fsSearchTimer = null;
  $("fs-search")?.addEventListener("input", () => {
    clearTimeout(fsSearchTimer);
    fsSearchTimer = setTimeout(() => loadFileExplorer(state.fsCurrentPath || "", { silent: true }), 180);
  });
  $("btn-fs-sort")?.addEventListener("click", () => {
    state.fsSortBy = state.fsSortBy === "name" ? "mtime" : "name";
    const lbl = $("lbl-fs-sort");
    if (lbl) lbl.textContent = state.fsSortBy === "name" ? "名称" : "最新";
    loadFileExplorer(state.fsCurrentPath || "", { silent: true });
  });
  $("btn-fs-refresh")?.addEventListener("click", () => loadFileExplorer(state.fsCurrentPath || ""));
  $("btn-fs-upload")?.addEventListener("click", () => $("fs-upload-input")?.click());
  $("fs-upload-input")?.addEventListener("change", async (e) => {
    const files = [...(e.target.files || [])];
    e.target.value = "";
    if (!files.length || !state.fsCurrentPath) return;
    let okCnt = 0;
    for (const f of files) {
      try {
        const fd = new FormData();
        fd.append("file", f);
        await api(`/api/fs/upload-to-dir?dir_path=${encodeURIComponent(state.fsCurrentPath)}`, { method: "POST", body: fd });
        okCnt += 1;
      } catch (err) {
        showToast(`上传 ${f.name} 失败：${err.message || err}`, 3600);
      }
    }
    if (okCnt > 0) {
      showToast(`✅ 已上传 ${okCnt} 个文件到主电脑当前目录`);
      loadFileExplorer(state.fsCurrentPath, { silent: true });
    }
  });
  $("btn-browser-go").onclick = loadBrowserPreviewUrl;
  $("browser-url")?.addEventListener("keydown", (e) => { if (e.key === "Enter") loadBrowserPreviewUrl(); });
  $("btn-design-mode")?.addEventListener("click", () => setDesignMode(!state.designMode));
  $("btn-design-off")?.addEventListener("click", () => setDesignMode(false));
  window.addEventListener("message", (ev) => {
    if (ev?.data?.type === "aether_design_pick" && ev.data.payload) {
      state.designPicks.push(ev.data.payload);
      if (state.designPicks.length > 6) state.designPicks.shift();
      renderDesignPicksBar();
      showToast(`🎯 已拾取元素 ${ev.data.payload.selector} 到输入框`, 2200);
    }
  });
  $("btn-browser-popout").onclick = () => {
    const url = $("browser-url").value.trim() || "https://www.google.com";
    if (window.pywebview?.api?.open_browser_window) window.pywebview.api.open_browser_window(url);
    else window.open(url, "_blank");
  };
  $("btn-refresh-diff").onclick = () => refreshRoomWorktrees().then(() => refreshGitDiff());

  $("btn-term-run")?.addEventListener("click", runTerminalCommand);
  $("term-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); runTerminalCommand(); }
    else if (e.key === "ArrowUp" && state.termCmdHistory.length) {
      e.preventDefault();
      state.termCmdIdx = Math.max(0, state.termCmdIdx - 1);
      e.target.value = state.termCmdHistory[state.termCmdIdx] || "";
    } else if (e.key === "ArrowDown" && state.termCmdHistory.length) {
      e.preventDefault();
      state.termCmdIdx = Math.min(state.termCmdHistory.length, state.termCmdIdx + 1);
      e.target.value = state.termCmdHistory[state.termCmdIdx] || "";
    }
  });
  $("btn-term-stop")?.addEventListener("click", async () => {
    if (!state.activeRoomId) return;
    const restore = setBtnLoading($("btn-term-stop"), "中止中…");
    try { await api(`/api/rooms/${state.activeRoomId}/terminal/stop`, { method: "POST" }); }
    finally { restore(); }
  });
  $("btn-term-clear")?.addEventListener("click", async () => {
    if (!state.activeRoomId) return;
    await api(`/api/rooms/${state.activeRoomId}/terminal`, { method: "DELETE" });
    renderTerminalOutput("");
  });
  $("btn-term-send-chat")?.addEventListener("click", () => {
    const snippet = (state.termRawText || "").trim().slice(-2400);
    if (!snippet) { showToast("终端暂无输出可发送"); return; }
    const inp = $("composer-input");
    inp.value = `请帮我分析以下工作区终端输出：\n\`\`\`\n${snippet}\n\`\`\`\n` + (inp.value ? "\n" + inp.value : "");
    autoGrowInput();
    inp.focus();
  });
  $("btn-mem-save")?.addEventListener("click", saveWorkspaceMemory);
}

// ---------- Bootstrap ----------

async function init() {
  unlockPywebviewTextSelect();
  syncShellChromeMode();
  window.addEventListener("pywebviewready", () => {
    unlockPywebviewTextSelect();
    syncShellChromeMode();
  });
  setTimeout(() => { unlockPywebviewTextSelect(); syncShellChromeMode(); }, 350);
  // Default to crisp Paper Light across Desktop, Mobile Web & Android App; user can toggle Dark anytime
  const savedTheme = (() => {
    try {
      const saved = localStorage.getItem("aether_theme");
      if (saved === "dark" || saved === "light") return saved;
      if (window.AetherNative && typeof window.AetherNative.isSystemLight === "function") {
        return window.AetherNative.isSystemLight() ? "light" : "dark";
      }
      return "light";
    } catch {
      return "light";
    }
  })();
  applyTheme(savedTheme, { manual: false });
  if (isRemoteWebClient()) {
    const isFreshPairUrl = /^\/p\/[^/]+\/?$/.test(location.pathname || "")
      || Boolean(location.search && /[?&](pair|sid)=/.test(location.search));
    if (isFreshPairUrl) {
      try { localStorage.removeItem("aether_remote_disconnected"); } catch {}
    } else if (!isNativeMobileApp()) {
      // iOS / iPadOS Home Screen WebClip & remote browser: stay calmly on disconnect screen
      // when host previously closed remote access (don't loop connect errors!)
      try {
        const prevDisc = localStorage.getItem("aether_remote_disconnected");
        if (prevDisc) {
          const probe = await probeRemoteAlive();
          if (!probe.alive) {
            notifyRemoteDisconnected(prevDisc);
            return;
          }
          localStorage.removeItem("aether_remote_disconnected");
        }
      } catch {}
    }
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible" && !state.remoteKicked) {
        // Give mobile 4G/5G/Wi-Fi radio 800ms to wake after screen unlock; NEVER kick on transient blips!
        setTimeout(async () => {
          if (document.visibilityState !== "visible" || state.remoteKicked) return;
          const wsOpen = state.ws && state.ws.readyState === WebSocket.OPEN;
          if (!wsOpen) connectWS();
          const probe = await probeRemoteAlive();
          if (probe.alive) {
            state.tunnelDeadStreak = 0;
          } else if (probe.confirmed) {
            notifyRemoteDisconnected(probe.reason);
          }
        }, 800);
      }
    });
    // Gentle disconnected-only liveness guard: when WebSocket is OPEN, NEVER poll or false-kick on 4G jitter!
    setInterval(async () => {
      if (state.remoteKicked || document.visibilityState !== "visible") return;
      const wsOpen = state.ws && state.ws.readyState === WebSocket.OPEN;
      if (wsOpen) {
        state.tunnelDeadStreak = 0;
        return;
      }
      const probe = await probeRemoteAlive();
      if (probe.alive) {
        state.tunnelDeadStreak = 0;
        connectWS();
      } else if (probe.confirmed) {
        notifyRemoteDisconnected(probe.reason);
      } else if (probe.tunnelDead) {
        state.tunnelDeadStreak = (state.tunnelDeadStreak || 0) + 1;
        if (state.tunnelDeadStreak >= 2) {
          notifyRemoteDisconnected(probe.reason);
        }
      } else if (probe.transient) {
        // Transient mobile network blip: stay calmly in workspace and let WebSocket auto-reconnect!
        connectWS();
      }
    }, 25000);
  }
  absorbIncomingHostsHash();
  wireEvents();
  installMobileTapGuard();
  setupMobileSwipeGestures();
  setupMobileModalSwipeDown();
  setupSelectionToolbar();
  setupMessageListAutoPin();

  // Clean `/p/<token>`, `?pair=`, `?sid=`, and tunnel warning params from address bar once paired —
  // EXCEPT in WeChat/QQ/Alipay scanner mini-browsers so tapping "在浏览器打开" still carries the pairing URL!
  try {
    const ua = navigator.userAgent || "";
    const inMiniScanner = /MicroMessenger|QQ\/|AlipayClient/i.test(ua);
    const hasPairPath = /^\/p\/[^/]+\/?$/.test(location.pathname || "");
    const hasPairQuery = Boolean(location.search && /[?&](pair|sid|serveo-skip-browser-warning)=/.test(location.search));
    if (!inMiniScanner && (hasPairPath || hasPairQuery)) {
      history.replaceState(null, "", "/");
    }
  } catch {}

  connectWS();
  if ("Notification" in window && Notification.permission === "default") {
    Notification.requestPermission().catch(() => {});
  }

  // Zero-round-trip instant bootstrap hydration! (Renders rooms, messages & PC's live engine statuses on Frame 1!)
  const boot = window.__AETHER_BOOTSTRAP || null;
  if (boot) {
    if (boot.platform) state.platform = boot.platform;
    if (boot.remote_status) {
      state.remoteStatus = boot.remote_status;
      renderRemoteButton();
      renderMobileAppBanner();
      renderHostSwitcherPill();
    }
    if (boot.inbox) {
      state.inbox = boot.inbox;
      if (boot.inbox.room_statuses) state.roomStatuses = boot.inbox.room_statuses;
      renderInboxBadge();
    }
    if (Array.isArray(boot.skills)) state.skills = boot.skills;
    if (Array.isArray(boot.rooms)) {
      state.rooms = boot.rooms;
      if (boot.active_room_id && boot.active_room) {
        state.activeRoomId = boot.active_room_id;
        state.activeRoom = boot.active_room;
        state.messages = boot.active_messages || [];
        state.busyEngines = boot.active_busy_engines || [];
        state.queuedEngines = boot.active_queued_engines || {};
        state.queueItems = boot.active_queue_items || [];
        state.roomCache.set(boot.active_room_id, {
          room: boot.active_room,
          messages: state.messages,
          busy_engines: state.busyEngines,
          queued_engines: state.queuedEngines,
          queue_items: state.queueItems,
        });
        state.navHistory = [boot.active_room_id];
        state.navIndex = 0;
        updateNavButtons();
        renderRoomList();
        renderRoomHeader();
        renderBusyBar();
        syncBottomControls();
        renderAllMessages();
      } else {
        renderRoomList();
      }
    }
    if (boot.engines) {
      applyEnginesPayload(boot.engines, null, { manual: false });
    }
    // Tell Android Native shell the UI is rendered immediately (eliminates black screen!)
    try { window.AetherNative?.notifyAppReady?.(); } catch {}

    // Quietly fill any uncached items in background without showing "加载中" flicker
    setTimeout(() => {
      const bg = [];
      if (!boot.engines || boot.engines.antigravity?.starting || boot.engines.codex?.starting) bg.push(loadEngines());
      if (!isRemoteWebClient()) {
        bg.push(loadUpdateState());
        bg.push(api("/api/hosts").then((r) => { state.savedHostsCount = (r?.hosts || []).length; renderHostSwitcherPill(); }).catch(() => {}));
      }
      const rightOpen = !$("app")?.classList.contains("right-collapsed") && !isMobileViewport();
      if (rightOpen && state.activeRoomId) {
        bg.push(refreshRoomWorktrees().then(() => refreshGitDiff()));
        bg.push(loadTerminalHistory());
        bg.push(loadWorkspaceMemory());
      }
      Promise.all(bg).catch(() => {});
    }, isRemoteWebClient() ? 180 : 30);
    return;
  }

  // Fallback path (when bootstrap wasn't injected)
  await Promise.all([loadRooms(), loadEngines(), loadPlatformInfo()]);
  try { window.AetherNative?.notifyAppReady?.(); } catch {}
  setTimeout(() => {
    Promise.all([loadRemoteStatus(true), loadInbox(), loadSkills(), loadUpdateState()]).catch(() => {});
  }, isRemoteWebClient() ? 220 : 40);
}

init();

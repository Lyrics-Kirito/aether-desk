"""Single source of truth for 星屿 · Aether version and official update channel."""

from __future__ import annotations

APP_NAME = "星屿 · Aether"
APP_VERSION = "2.14.1"

# Official locked GitHub Releases repository
DEFAULT_UPDATE_SOURCE = "Lyrics-Kirito/aether-desk"

# Download / check route modes
MIRROR_PRESETS = [
    {"id": "auto", "name": "智能满速（多源聚合 · 24线程不限速抢片）", "prefix": ""},
    {"id": "edgeone", "name": "国内节点 · edgeone.gh-proxy.org（20线程）", "prefix": "https://edgeone.gh-proxy.org/"},
    {"id": "hkproxy", "name": "国内节点 · hk.gh-proxy.org（20线程）", "prefix": "https://hk.gh-proxy.org/"},
    {"id": "ghfast", "name": "国内节点 · ghfast.top（20线程）", "prefix": "https://ghfast.top/"},
    {"id": "direct", "name": "直连 GitHub（系统代理 / 海外满速直连）", "prefix": ""},
]

# High-speed mirrors aggregated simultaneously under 'auto' swarm mode (bypass local proxy!)
FAST_MIRROR_PREFIXES = [
    "https://edgeone.gh-proxy.org/",
    "https://hk.gh-proxy.org/",
    "https://ghfast.top/",
    "https://gh-proxy.com/",
]


































































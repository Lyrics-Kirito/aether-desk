"""Single source of truth for 星屿 · Aether version and official update channel."""

from __future__ import annotations

APP_NAME = "星屿 · Aether"
APP_VERSION = "1.0.5"

# Official locked GitHub Releases repository
DEFAULT_UPDATE_SOURCE = "Lyrics-Kirito/aether-desk"

# Download / check route modes
MIRROR_PRESETS = [
    {"id": "auto", "name": "智能极速（自动竞速最快节点 + 12线程并发）", "prefix": ""},
    {"id": "edgeone", "name": "国内极速 · edgeone.gh-proxy.org", "prefix": "https://edgeone.gh-proxy.org/"},
    {"id": "hkproxy", "name": "国内加速 · hk.gh-proxy.com", "prefix": "https://hk.gh-proxy.com/"},
    {"id": "ghfast", "name": "国内加速 · ghfast.top", "prefix": "https://ghfast.top/"},
    {"id": "direct", "name": "直连 GitHub（走系统代理 / 海外直连）", "prefix": ""},
]

# Fast China mainland mirrors raced in parallel under 'auto' mode (bypass local proxy!)
FAST_MIRROR_PREFIXES = [
    "https://edgeone.gh-proxy.org/",
    "https://hk.gh-proxy.com/",
    "https://ghfast.top/",
]


"""Single source of truth for 星屿 · Aether version and official update channel."""

from __future__ import annotations

APP_NAME = "星屿 · Aether"
APP_VERSION = "1.0.4"

# Official locked GitHub Releases repository
DEFAULT_UPDATE_SOURCE = "Lyrics-Kirito/aether-desk"

# Download / check route modes
MIRROR_PRESETS = [
    {"id": "auto", "name": "智能自动（直连优先，无代理自动切国内加速）", "prefix": ""},
    {"id": "direct", "name": "直连 GitHub（代理环境推荐）", "prefix": ""},
    {"id": "ghfast", "name": "国内加速 · ghfast.top", "prefix": "https://ghfast.top/"},
    {"id": "ghproxy", "name": "国内加速 · gh-proxy.com", "prefix": "https://gh-proxy.com/"},
]

FALLBACK_MIRROR_PREFIXES = [
    "https://ghfast.top/",
    "https://gh-proxy.com/",
]


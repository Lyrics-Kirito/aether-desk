"""Single source of truth for 星屿 · Aether version and default update channel."""

from __future__ import annotations

APP_NAME = "星屿 · Aether"
APP_VERSION = "1.0.3"

# Default GitHub Releases repository ("owner/repo") or custom latest.json URL.
# Can be overridden anytime inside the app's Update Settings modal.
DEFAULT_UPDATE_SOURCE = "Lyrics-Kirito/aether-desk"

# Optional China mainland mirror prefixes for GitHub Release downloads
MIRROR_PRESETS = [
    {"id": "direct", "name": "直连 GitHub（默认 / 代理环境推荐）", "prefix": ""},
    {"id": "ghfast", "name": "国内加速 · ghfast.top", "prefix": "https://ghfast.top/"},
    {"id": "ghproxy", "name": "国内加速 · gh-proxy.com", "prefix": "https://gh-proxy.com/"},
]


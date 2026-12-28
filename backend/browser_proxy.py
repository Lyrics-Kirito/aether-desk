"""Lightweight Local Preview Proxy with Injectable Design Mode (Element Picker).

Allows the right-panel Built-in Browser to inspect live web pages (especially local dev servers
such as `http://localhost:3000`, `127.0.0.1:5173`, etc.): clicking any DOM element highlights
it and sends its exact CSS selector, bounding box, key computed styles, and compact HTML snippet
directly back to the Aether composer via `window.parent.postMessage`.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx

from .platform_compat import get_system_proxy_url

_DESIGN_PICKER_SCRIPT = r"""
<script data-aether-design-picker="1">
(function () {
  if (window.__aetherDesignInit) return;
  window.__aetherDesignInit = true;
  var enabled = __INITIAL_ENABLED__;

  var box = document.createElement("div");
  box.id = "__aether_hover_box";
  box.style.cssText =
    "position:fixed;pointer-events:none;z-index:2147483646;border:2px solid #5b8def;" +
    "background:rgba(91,141,239,0.14);border-radius:3px;display:none;box-sizing:border-box;" +
    "transition:all 45ms ease-out;";

  var tip = document.createElement("div");
  tip.id = "__aether_hover_tip";
  tip.style.cssText =
    "position:fixed;pointer-events:none;z-index:2147483647;background:#181b24;color:#fff;" +
    "font:11px/1.35 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;padding:3px 7px;" +
    "border-radius:5px;white-space:nowrap;display:none;box-shadow:0 4px 14px rgba(0,0,0,0.3);";

  function mount() {
    if (!box.parentNode && document.body) {
      document.body.appendChild(box);
      document.body.appendChild(tip);
    }
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }

  function buildSelector(el) {
    if (!el || el.nodeType !== 1) return "";
    if (el.id) return "#" + el.id;
    var parts = [];
    var cur = el;
    var depth = 0;
    while (cur && cur.nodeType === 1 && depth < 4) {
      var seg = cur.tagName.toLowerCase();
      if (cur.id) {
        parts.unshift("#" + cur.id);
        break;
      }
      var cls = Array.from(cur.classList || []).filter(function (c) { return c && c.indexOf("__aether") !== 0; }).slice(0, 2);
      if (cls.length) seg += "." + cls.join(".");
      parts.unshift(seg);
      cur = cur.parentElement;
      depth++;
    }
    return parts.join(" > ");
  }

  function hideOverlay() {
    box.style.display = "none";
    tip.style.display = "none";
  }

  window.addEventListener("message", function (ev) {
    if (ev && ev.data && ev.data.type === "aether_design_toggle") {
      enabled = Boolean(ev.data.enabled);
      if (!enabled) hideOverlay();
    }
  });

  document.addEventListener("mousemove", function (e) {
    if (!enabled) return;
    mount();
    var el = document.elementFromPoint(e.clientX, e.clientY);
    if (!el || el === box || el === tip || el === document.documentElement || el === document.body) {
      hideOverlay();
      return;
    }
    var r = el.getBoundingClientRect();
    box.style.display = "block";
    box.style.left = r.left + "px";
    box.style.top = r.top + "px";
    box.style.width = r.width + "px";
    box.style.height = r.height + "px";

    var sel = buildSelector(el);
    tip.textContent = sel + "  " + Math.round(r.width) + "×" + Math.round(r.height);
    tip.style.display = "block";
    tip.style.left = Math.max(4, Math.min(window.innerWidth - 220, r.left)) + "px";
    tip.style.top = (r.top > 28 ? r.top - 24 : r.bottom + 6) + "px";
  }, true);

  document.addEventListener("click", function (e) {
    if (!enabled) return;
    var el = document.elementFromPoint(e.clientX, e.clientY);
    if (!el || el === box || el === tip) return;
    e.preventDefault();
    e.stopPropagation();
    var r = el.getBoundingClientRect();
    var cs = window.getComputedStyle(el);
    var html = (el.outerHTML || "").replace(/\s+/g, " ").trim();
    if (html.length > 520) html = html.slice(0, 520) + "…";
    var txt = (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
    if (txt.length > 140) txt = txt.slice(0, 140) + "…";
    window.parent.postMessage({
      type: "aether_design_pick",
      payload: {
        url: __SOURCE_URL__,
        tag: el.tagName.toLowerCase(),
        id: el.id || "",
        classes: Array.from(el.classList || []).slice(0, 6),
        selector: buildSelector(el),
        text: txt,
        size: Math.round(r.width) + "×" + Math.round(r.height),
        styles: {
          display: cs.display,
          color: cs.color,
          backgroundColor: cs.backgroundColor,
          fontSize: cs.fontSize,
          fontWeight: cs.fontWeight,
          padding: cs.padding,
          margin: cs.margin,
          borderRadius: cs.borderRadius
        },
        html: html
      }
    }, "*");
  }, true);
})();
</script>
"""


def _is_local_host(hostname: str | None) -> bool:
    h = (hostname or "").lower()
    return h in ("localhost", "127.0.0.1", "::1") or h.startswith("192.168.") or h.startswith("10.")


async def fetch_design_proxy_page(raw_url: str, *, design_enabled: bool = True) -> tuple[bytes, str, int]:
    """Fetch `raw_url` and inject the Design Mode element picker if the response is HTML."""
    u = (raw_url or "").strip()
    if not u:
        raise ValueError("网址不能为空")
    if not re.match(r"^https?://", u, re.I):
        u = "http://" + u if re.match(r"^(?:localhost|127\.0\.0\.1|192\.168\.|10\.)", u, re.I) else "https://" + u
    parsed = urlparse(u)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("仅支持 http:// 或 https:// 网址")

    proxy = None if _is_local_host(parsed.hostname) else get_system_proxy_url()
    timeout = httpx.Timeout(connect=10.0, read=20.0, write=10.0, pool=10.0)
    async with httpx.AsyncClient(
        proxy=proxy,
        follow_redirects=True,
        timeout=timeout,
        trust_env=False,
    ) as client:
        resp = await client.get(
            u,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )
        final_url = str(resp.url)
        ctype = resp.headers.get("content-type", "text/html; charset=utf-8")
        if "text/html" not in ctype.lower():
            return resp.content, ctype, resp.status_code

        html = resp.text
        fp = urlparse(final_url)
        base_href = f"{fp.scheme}://{fp.netloc}{fp.path}"
        if not base_href.endswith("/") and "." in fp.path.rsplit("/", 1)[-1]:
            base_href = base_href.rsplit("/", 1)[0] + "/"
        elif not base_href.endswith("/"):
            base_href += "/"

        # Inject <base> so relative assets load cleanly
        if "<base " not in html.lower():
            base_tag = f'<base href="{base_href}" />'
            if re.search(r"<head\b[^>]*>", html, re.I):
                html = re.sub(
                    r"(<head\b[^>]*>)",
                    lambda m: m.group(1) + base_tag,
                    html,
                    count=1,
                    flags=re.I,
                )
            else:
                html = base_tag + html

        safe_url_js = final_url.replace("\\", "\\\\").replace('"', '\\"')
        script = (
            _DESIGN_PICKER_SCRIPT
            .replace("__INITIAL_ENABLED__", "true" if design_enabled else "false")
            .replace("__SOURCE_URL__", f'"{safe_url_js}"')
        )
        if re.search(r"</body>", html, re.I):
            html = re.sub(
                r"</body>",
                lambda m: script + m.group(0),
                html,
                count=1,
                flags=re.I,
            )
        else:
            html = html + script

        return html.encode("utf-8"), "text/html; charset=utf-8", resp.status_code

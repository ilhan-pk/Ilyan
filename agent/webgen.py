"""HTML/CSS/JS generation helpers shared by the Python agent interface.

The small GGUF model can generate useful web apps, but it is also prone to
cutting a page off at the token limit, forgetting the viewport meta tag, or
using CSS classes that were never defined.  These helpers detect a web-app
generation request, extract the HTML document from the reply, validate it, and
drive one deterministic repair pass when needed.  Android mirrors the same
checks in HtmlQuality.kt so both interfaces behave consistently.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}

HTML_RULES = (
    "This request is for a web page or HTML/CSS/JavaScript app. Do not call any tool. "
    "Output one complete, valid, responsive HTML document and nothing else: start with "
    "<!DOCTYPE html>, include <meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">, "
    "keep all HTML tags balanced, define every CSS class you use, put JavaScript after the "
    "elements it uses, and finish with </html>. Keep the page compact so it fits in one reply."
)

REPAIR_PREFIX = (
    "SYSTEM: The previous HTML document had problems: "
)

# Compact HTML-only system prompt (no long tool instructions) so a full page
# plus the output tokens fit inside a small 2048-token context window.
HTML_SYSTEM = "You are Ilyan, a helpful AI assistant. " + HTML_RULES

_CREATE_VERB = re.compile(
    r"(?i)\b(?:build|create|make|design|develop|code|write|generate|craft|prototype|clone|draw)\b"
)
_WEB_TERM = re.compile(
    r"(?i)\b(?:html|css|javascript|js|webpage|web\s*page|website|web\s*app|"
    r"landing\s+page|single[-\s]?file|front[-\s]?end)\b"
)
_UI_TERM = re.compile(
    r"(?i)\b(?:app|application|ui|interface|page|screen|website|dashboard|"
    r"landing\s+page|form|game|mockup|layout|design|template)\b"
)
_NOT_GENERATION = re.compile(
    r"(?i)^\s*(?:how|what|why|when|where|which|who|explain|show\s+me\s+how|"
    r"can\s+you\s+explain)\b"
)


def is_html_generation_request(message: str) -> bool:
    """True when the user asks Ilyan to build/design a web page or UI."""
    text = str(message or "").strip()
    if not text or _NOT_GENERATION.match(text):
        return False
    lower = text.lower()
    create = bool(_CREATE_VERB.search(text))
    web = bool(_WEB_TERM.search(text))
    if "python" in lower and not web:
        return False
    if web and (create or "design" in lower):
        return True
    return create and bool(_UI_TERM.search(text))


class _Balance(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.stack: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}>")
        else:
            self.stack.pop()

    def close(self):
        super().close()
        if self.stack:
            self.errors.append("unclosed " + ",".join(self.stack))


def extract_html(text: str) -> str | None:
    """Extract an HTML document from a plain or fenced model reply."""
    raw = str(text or "").strip()
    if not raw:
        return None
    fence = re.search(r"```(?:html)?\s*(.*?)```", raw, re.S | re.I)
    candidates = []
    if fence:
        candidates.append(fence.group(1).strip())
    match = re.search(r"(?is)<!doctype\s+html\b.*", raw)
    if match:
        candidates.append(match.group(0).strip())
    start = re.search(r"(?is)<html\b.*", raw)
    if start:
        candidates.append(start.group(0).strip())
    for cand in candidates:
        if not cand:
            continue
        end = cand.lower().rfind("</html>")
        if end != -1:
            cand = cand[: end + len("</html>")]
        if re.match(r"(?is)^<!doctype\s+html>", cand) or re.match(r"(?is)^<html\b", cand):
            return cand.strip()
    return None


def auto_fix_html(text: str | None) -> str:
    """Repair small, safe HTML omissions locally before validation.

    Mirrors HtmlQuality.autoFix in the Android agent so a nearly complete page
    does not always need a slow second model pass.
    """
    raw = str(text or "").strip()
    if not raw:
        return ""
    html = (extract_html(raw) or raw).strip()
    if not re.match(r"(?is)^\s*<!doctype\s+html>", html) and re.match(r"(?is)^\s*<html\b", html):
        html = "<!DOCTYPE html>\n" + html
    viewport = re.compile(r"""(?is)<meta[^>]+name=["']viewport["'][^>]*>""")
    if not viewport.search(html):
        meta = '<meta name="viewport" content="width=device-width,initial-scale=1">'
        head = re.search(r"(?is)<head\b[^>]*>", html)
        if head:
            html = html[: head.end()] + meta + html[head.end() :]
        else:
            root = re.search(r"(?is)<html\b[^>]*>", html)
            if root:
                html = html[: root.end()] + f"<head>{meta}</head>" + html[root.end() :]
    trimmed = html.rstrip()
    if not re.search(r"(?is)</html>\s*$", trimmed) and re.search(r"(?is)</body>\s*$", trimmed):
        html = trimmed + "\n</html>"
    return html.strip()


def validate_html(html: str) -> list[str]:
    """Return a short list of structural/quality errors (empty if valid)."""
    text = str(html or "")
    errors: list[str] = []
    if not re.match(r"(?is)^\s*<!doctype\s+html>", text):
        errors.append("missing <!DOCTYPE html>")
    if not re.search(r"(?is)</html>\s*$", text):
        errors.append("missing closing </html>")
    if not re.search(r"""(?i)<meta[^>]+name=["']viewport["'][^>]*>""", text):
        errors.append("missing responsive viewport meta")

    balance = _Balance()
    balance.feed(text)
    balance.close()
    errors.extend(balance.errors[:3])

    style = "\n".join(re.findall(r"(?is)<style[^>]*>(.*?)</style>", text))
    if style.count("{") != style.count("}"):
        errors.append("unbalanced CSS braces")
    defined = set(re.findall(r"\.([A-Za-z][\w-]*)", style))
    used: set[str] = set()
    for attr in re.findall(r"""(?i)class\s*=\s*["']([^"']+)["']""", text):
        used.update(attr.split())
    for attr in re.findall(r"""(?i)className\s*=\s*["']([^"']+)["']""", text):
        used.update(attr.split())
    script = "\n".join(re.findall(r"(?is)<script[^>]*>(.*?)</script>", text))
    for attr in re.findall(r"""(?i)classList\.(?:add|toggle)\(\s*["']([^"']+)["']""", script):
        used.update(attr.split())
    missing = sorted(cls for cls in used if cls not in defined)
    if missing:
        errors.append("undefined CSS classes: " + ", ".join(missing[:5]))

    no_script = re.sub(r"(?is)<script.*?</script>", "", text)
    ids = set(re.findall(r"""(?i)\bid\s*=\s*["']([^"']+)["']""", no_script))
    refs = set(re.findall(r"""(?i)getElementById\(\s*["']([^"']+)["']""", script))
    refs.update(re.findall(r"""(?i)\$\(\s*["']([^"']+)["']""", script))
    missing_ids = sorted(x for x in refs if x not in ids)
    if missing_ids:
        errors.append("JS references missing ids: " + ", ".join(missing_ids[:5]))
    if len(text) > 12000:
        errors.append("HTML is too long")
    return errors

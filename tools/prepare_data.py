"""Download and clean the training pools into trainer/prepared/*.jsonl.

Only dataset fetching/cleaning lives here; all tokenisation, sampling, LoRA
training, evaluation and merging happen in the Rust trainer (trainer/).
"""
import json
import os
import re
from html.parser import HTMLParser

from datasets import load_dataset

OUT = os.environ.get("PREPARED_DIR", "trainer/prepared")
os.makedirs(OUT, exist_ok=True)
BLOCK = ("jacinto", "diakos")
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "param", "source", "track", "wbr"}


def blocked(text):
    low = text.lower()
    return any(b in low for b in BLOCK)


def write(name, rows):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(name, len(rows), flush=True)


def msgs_from_row(row):
    if row.get("messages"):
        m = [x for x in row["messages"] if x.get("role") != "system"]
        if len(m) >= 2 and m[-1].get("role") == "assistant":
            return [{"role": x.get("role"), "content": str(x.get("content", ""))} for x in m]
    q = row.get("instruction") or row.get("question") or row.get("prompt") or row.get("design_spec")
    a = row.get("response") or row.get("answer") or row.get("output") or row.get("code") or row.get("html")
    if q and a:
        return [{"role": "user", "content": str(q)}, {"role": "assistant", "content": str(a)}]
    if row.get("html"):
        parts = [str(row["html"])]
        if row.get("css"):
            parts.append("<style>\n" + str(row["css"]) + "\n</style>")
        if row.get("js"):
            parts.append("<script>\n" + str(row["js"]) + "\n</script>")
        desc = row.get("description") or row.get("title") or "Build this web page."
        return [{"role": "user", "content": "Build this web page: " + str(desc)},
                {"role": "assistant", "content": "\n".join(parts)}]
    return None


# ---------------------------------------------------------------- GSM8K
rows = []
try:
    ds = load_dataset("openai/gsm8k", "main", split="train").shuffle(seed=1)
    for row in ds:
        q, a = (row.get("question") or "").strip(), (row.get("answer") or "").strip()
        a = re.sub(r"<<[^>]*>>", "", a)
        if not q or not a or blocked(q + a):
            continue
        rows.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]})
except Exception as e:
    print("SKIPPED gsm8k", repr(e)[:200], flush=True)
write("gsm8k.jsonl", rows)

# ------------------------------------------------------------ MetaMathQA
rows = []
try:
    ds = load_dataset("meta-math/MetaMathQA", split="train", streaming=True)
    try:
        ds = ds.shuffle(seed=1, buffer_size=1000)
    except Exception:
        pass
    for row in ds:
        q = (row.get("query") or row.get("question") or "").strip()
        a = (row.get("response") or row.get("answer") or "").strip()
        if not q or not a or blocked(q + a):
            continue
        rows.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]})
        if len(rows) >= 8500:
            break
except Exception as e:
    print("SKIPPED metamathqa", repr(e)[:200], flush=True)
write("metamath.jsonl", rows)

# ------------------------------------------------------------- smoltalk
rows = []
try:
    ds = load_dataset("HuggingFaceTB/smoltalk", "all", split="train").shuffle(seed=1).select(range(2500))
    for row in ds:
        msgs = [{"role": x.get("role"), "content": str(x.get("content", ""))} for x in row["messages"]]
        if msgs and msgs[0]["role"] == "system":
            msgs = msgs[1:]
        if len(msgs) < 2 or msgs[-1]["role"] != "assistant" or not 25 <= len(msgs[-1]["content"]) <= 1200:
            continue
        if blocked(" ".join(m["content"] for m in msgs)):
            continue
        rows.append({"messages": msgs})
except Exception as e:
    print("SKIPPED smoltalk", repr(e)[:200], flush=True)
write("chats.jsonl", rows)

# --------------------------------------------------------- fineweb-edu
rows = []
try:
    fw = load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT", split="train", streaming=True)
    for row in fw:
        text = (row.get("text") or "").strip()
        if len(text) < 300 or row.get("score", 5) < 3.0 or blocked(text):
            continue
        rows.append({"text": text})
        if len(rows) >= 6500:
            break
except Exception as e:
    print("SKIPPED fineweb-edu", repr(e)[:200], flush=True)
write("fineweb.jsonl", rows)


# -------------------------------------------------------------- web pages
def pack_pieces(pieces, max_chars):
    groups, cur = [], ""
    for piece in pieces:
        piece = piece.strip()
        if not piece or len(piece) > max_chars:
            continue
        if cur and len(cur) + len(piece) + 2 > max_chars:
            groups.append(cur)
            cur = piece
        else:
            cur = (cur + "\n" + piece) if cur else piece
    if cur:
        groups.append(cur)
    return groups


def split_css(css):
    rules, start, depth, i, n = [], 0, 0, 0, len(css)
    quote = ""
    while i < n:
        c = css[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c == "/" and css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "\"'":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                rules.append(css[start:i + 1])
                start = i + 1
        i += 1
    return rules


def split_html(html):
    m = re.search(r"<body[^>]*>", html, re.I)
    inner = html[m.end():] if m else html
    m = re.search(r"</body\s*>", inner, re.I)
    if m:
        inner = inner[:m.start()]
    offsets = [0]
    for line in inner.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))

    def pos(p):
        line, col = p
        return offsets[line - 1] + col if 0 < line <= len(offsets) else 0

    class TopLevel(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.depth = 0
            self.spans = []
            self.cur = None

        def handle_starttag(self, tag, attrs):
            if tag in VOID_TAGS:
                if self.depth == 0:
                    self.spans.append((pos(self.getpos()), None))
                return
            if self.depth == 0:
                self.cur = pos(self.getpos())
            self.depth += 1

        def handle_endtag(self, tag):
            if tag in VOID_TAGS or self.depth == 0:
                return
            self.depth -= 1
            if self.depth == 0 and self.cur is not None:
                self.spans.append((self.cur, pos(self.getpos())))
                self.cur = None

    parser = TopLevel()
    parser.feed(inner)
    parser.close()
    if parser.cur is not None:
        parser.spans.append((parser.cur, len(inner)))
    out = []
    for start, end in parser.spans:
        if end is None or end <= start:
            gt = inner.find(">", start)
            end = gt + 1 if gt >= 0 else len(inner)
        out.append(inner[start:end])
    return out


def balance_html(snippet):
    stack, bad = [], []

    class Balancer(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)

        def handle_starttag(self, tag, attrs):
            if tag not in VOID_TAGS:
                stack.append(tag)

        def handle_endtag(self, tag):
            if tag in VOID_TAGS:
                return
            if stack and stack[-1] == tag:
                stack.pop()
            elif tag in stack:
                while stack and stack.pop() != tag:
                    pass
            else:
                bad.append(tag)

    parser = Balancer()
    parser.feed(snippet)
    parser.close()
    if bad:
        return None
    return snippet + "".join("</%s>" % t for t in reversed(stack))


def explode_html(html, max_chars, depth=0):
    out = []
    for piece in split_html(html):
        if len(piece) <= max_chars or depth >= 8:
            out.append(piece)
            continue
        inner = re.sub(r"^\s*<[^>]+>", "", piece)
        inner = re.sub(r"</[a-zA-Z][\w-]*>\s*$", "", inner)
        sub = explode_html(inner, max_chars, depth + 1) if inner.strip() else []
        out.extend(sub or [piece])
    return out


def web_pairs(row, max_chars):
    if blocked(json.dumps(row, default=str)):
        return []
    desc = str(row.get("description") or row.get("title") or "this web page").strip()
    html = str(row.get("html") or "")
    css = str(row.get("css") or "")
    js = str(row.get("js") or "")
    html_budget = int(max_chars * 0.8)
    if html:
        parts = [html]
        if css:
            parts.append("<style>\n" + css + "\n</style>")
        if js:
            parts.append("<script>\n" + js + "\n</script>")
        page = "\n".join(parts)
        if len(page) <= max_chars:
            return [[{"role": "user", "content": "Build this web page: " + desc},
                     {"role": "assistant", "content": page}]]
        pairs = []
        ask = "Build one complete section of this page: " + desc
        sections = [balance_html(x) for x in explode_html(html, html_budget)]
        sections = [x for x in sections if x]
        for section in pack_pieces(sections, html_budget)[:3]:
            pairs.append([{"role": "user", "content": ask}, {"role": "assistant", "content": section}])
        ask = "Write the CSS for this page: " + desc
        for chunk in pack_pieces(split_css(css), max_chars)[:2]:
            pairs.append([{"role": "user", "content": ask}, {"role": "assistant", "content": chunk}])
        return pairs
    m = msgs_from_row(row)
    if not m:
        return []
    body = m[-1]["content"]
    if len(body) > max_chars:
        body = re.sub(r"<style[^>]*>.*?</style>", "", body, flags=re.S | re.I).strip()
        if len(body) > max_chars:
            fixed = [balance_html(x) for x in explode_html(body, html_budget)]
            body = max(pack_pieces([x for x in fixed if x], html_budget)[:3], key=len, default="")
        if not body:
            return []
        m = [m[0], {"role": "assistant", "content": body}]
    return [m]


def load_web(name, limit, require=None, forbid=None, **kw):
    rows = []
    try:
        ds = load_dataset(name, split="train", **kw).shuffle(seed=1)
        for row in ds:
            m = msgs_from_row(row)
            if not m or not 20 <= len(m[-1]["content"]) <= 6000:
                continue
            if blocked(" ".join(str(x.get("content", "")) for x in m)):
                continue
            answer = m[-1]["content"].lower()
            if require and not any(x in answer for x in require):
                continue
            if forbid and any(x in answer for x in forbid):
                continue
            rows.append({"messages": m})
            if len(rows) >= limit:
                break
    except Exception as e:
        print("SKIPPED", name, repr(e)[:300], flush=True)
    return rows


def load_web_pages(name, limit, **kw):
    rows = []
    max_chars = 768 * 3.2
    try:
        ds = load_dataset(name, split="train", **kw)
        if hasattr(ds, "shuffle"):
            try:
                ds = ds.shuffle(seed=1, buffer_size=1000)
            except TypeError:
                ds = ds.shuffle(seed=1)
        for row in ds:
            for m in web_pairs(row, max_chars):
                if not 40 <= len(m[-1]["content"]) <= 8000:
                    continue
                rows.append({"messages": m})
            if len(rows) >= limit:
                break
    except Exception as e:
        print("SKIPPED", name, repr(e)[:300], flush=True)
    return rows


write("web.jsonl", load_web("xlelords/vulcan", 6000, require=["<body", "<!doctype"]))
write("web_css.jsonl", load_web("xlelords/vulcan", 1800, forbid=["<body"]))
write("web2.jsonl", load_web_pages("Reubencf/webui-react-htmlcssjs-8740", 3000, streaming=True))
write("web3.jsonl", load_web_pages("InstateLabs/website-code-dataset", 900))
write("webfix.jsonl", load_web("gamansai/Alpha-WebDesign-LoopFix", 300))
write("sites.jsonl", load_web("CodeByBB/1000s-websites", 9000, token=os.environ.get("HF_TOKEN") or None))
print("prepared in", OUT, flush=True)

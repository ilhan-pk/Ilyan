#!/usr/bin/env python3
"""Generate web_lessons.jsonl: complete, valid, functional HTML/CSS/JS apps and debugging lessons.

Every full-page lesson is self-contained, responsive, uses only CSS classes that
are defined in its own <style> block, and keeps JavaScript element IDs matched
to the HTML. The generator refuses to write a page that fails these checks.

Run from the repo root:  python3 tools/gen_web.py
"""
import json
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}

rows = []
seen = set()


def add(user, answer, kind="lesson"):
    user, answer = user.strip(), answer.strip()
    if not user or not answer:
        raise SystemExit("empty lesson")
    if user in seen:
        return
    seen.add(user)
    rows.append({"user": user, "assistant": answer, "kind": kind})


class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}>")
        else:
            self.stack.pop()

    def close(self):
        super().close()
        if self.stack:
            self.errors.append("unclosed: " + ",".join(self.stack))


def check_page(user, html):
    """Verify tag balance, viewport, CSS braces/classes, JS ids and length."""
    if not html.lstrip().lower().startswith("<!doctype html>"):
        raise SystemExit(f"{user!r}: missing doctype")
    if 'name="viewport"' not in html and "name='viewport'" not in html:
        raise SystemExit(f"{user!r}: missing viewport")
    b = Balance()
    b.feed(html)
    b.close()
    if b.errors:
        raise SystemExit(f"{user!r}: HTML errors {b.errors}")
    style = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I))
    if style.count("{") != style.count("}"):
        raise SystemExit(f"{user!r}: CSS braces unbalanced")
    defined = set(re.findall(r"\.([A-Za-z][\w-]*)", style))
    used = set()
    for attr in re.findall(r'class=["\']([^"\']+)["\']', html):
        used.update(attr.split())
    for js in re.findall(r'className\s*=\s*["\']([^"\']+)["\']', html):
        used.update(js.split())
    # classes added through setAttribute / classList
    for js in re.findall(r'classList\.(?:add|toggle)\(\s*["\']([^"\']+)["\']', html):
        used.update(js.split())
    missing = sorted(c for c in used if c not in defined)
    if missing:
        raise SystemExit(f"{user!r}: undefined CSS classes {missing}")
    ids = set(re.findall(r'\bid=["\']([^"\']+)["\']', re.sub(r"<script.*?</script>", "", html, flags=re.S | re.I)))
    refs = set(re.findall(r'getElementById\(\s*["\']([^"\']+)["\']', html))
    refs.update(re.findall(r'\$\(\s*["\']([^"\']+)["\']', html))
    missing_ids = sorted(x for x in refs if x not in ids)
    if missing_ids:
        raise SystemExit(f"{user!r}: JS references missing ids {missing_ids}")
    if len(html) > 3900:
        raise SystemExit(f"{user!r}: too long for 1024-token budget ({len(html)} chars)")
    return html


def page(user, html, kind="app"):
    check_page(user, html)
    add(user, html, kind)


# --------------------------------------------------------------- note apps
NOTE_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notes</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f1f5f9;color:#0f172a}
main{max-width:680px;margin:0 auto;padding:16px}
h1{font-size:1.5rem;margin:0 0 12px}
form,.note,.search{background:#fff;border-radius:10px;box-shadow:0 1px 4px #cbd5e1}
form{display:grid;gap:8px;padding:12px}
input,textarea,button{font:inherit;padding:9px;border:1px solid #cbd5e1;border-radius:8px}
textarea{min-height:64px}
button{background:#2563eb;color:#fff;border:0;cursor:pointer}
.search{margin:12px 0;padding:8px}
.search input{width:100%;border:0}
#list{display:grid;gap:10px}
.note{padding:12px}
.note h2{font-size:1.05rem;margin:0 0 6px}
.note p{margin:0 0 8px;white-space:pre-wrap;overflow-wrap:anywhere}
.actions{display:flex;gap:8px}
.actions button{flex:1}
.edit{background:#475569}
.del{background:#dc2626}
.empty{color:#64748b;text-align:center}
@media(max-width:480px){main{padding:10px}}
</style>
</head>
<body>
<main>
<h1>Notes</h1>
<form id="form">
<input id="title" placeholder="Title" required maxlength="80">
<textarea id="text" placeholder="Note" required></textarea>
<button type="submit" id="save">Add note</button>
</form>
<div class="search"><input id="q" placeholder="Search notes" aria-label="Search notes"></div>
<section id="list" aria-live="polite"></section>
</main>
<script>
const $ = id => document.getElementById(id);
let notes = JSON.parse(localStorage.getItem("notes") || "[]");
let editing = null;
const save = () => localStorage.setItem("notes", JSON.stringify(notes));
function render() {
  const q = $("q").value.trim().toLowerCase();
  const shown = notes.filter(n => (n.title + " " + n.text).toLowerCase().includes(q));
  $("list").innerHTML = "";
  if (!shown.length) {
    $("list").innerHTML = '<p class="empty">' + (notes.length ? "No matching notes" : "No notes yet") + "</p>";
    return;
  }
  shown.forEach(n => {
    const card = document.createElement("article");
    card.className = "note";
    const h = document.createElement("h2");
    h.textContent = n.title;
    const p = document.createElement("p");
    p.textContent = n.text;
    const actions = document.createElement("div");
    actions.className = "actions";
    const edit = document.createElement("button");
    edit.className = "edit";
    edit.textContent = "Edit";
    edit.onclick = () => {
      editing = n.id;
      $("title").value = n.title;
      $("text").value = n.text;
      $("save").textContent = "Update note";
      $("title").focus();
    };
    const del = document.createElement("button");
    del.className = "del";
    del.textContent = "Delete";
    del.onclick = () => { notes = notes.filter(x => x.id !== n.id); save(); render(); };
    actions.append(edit, del);
    card.append(h, p, actions);
    $("list").appendChild(card);
  });
}
$("form").onsubmit = e => {
  e.preventDefault();
  const title = $("title").value.trim();
  const text = $("text").value.trim();
  if (!title || !text) return;
  if (editing) notes = notes.map(n => n.id === editing ? { ...n, title, text } : n);
  else notes.unshift({ id: Date.now(), title, text });
  editing = null;
  $("save").textContent = "Add note";
  save(); e.target.reset(); render(); $("title").focus();
};
$("q").oninput = render;
render();
</script>
</body>
</html>"""

for prompt in [
    "Build a complete note-taking app in one HTML file with CSS and JavaScript.",
    "Create a responsive notes app with add, edit, delete, search and localStorage.",
    "Write a clean single-file HTML/CSS/JS note app that saves notes in the browser.",
    "Build a working Note-taking application. Include semantic HTML, responsive CSS and JavaScript logic.",
    "Generate a simple notes web app with a form, search box and saved notes list.",
]:
    page(prompt, NOTE_APP, "app")

# -------------------------------------------------------------------- todo
TODO_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Todo</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f8fafc;color:#0f172a}
main{max-width:560px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:0 0 12px}
form{display:flex;gap:8px;margin-bottom:12px}
input,button{font:inherit;padding:10px;border:1px solid #cbd5e1;border-radius:8px}
input{flex:1;min-width:0}
button{background:#0f766e;color:#fff;border:0;cursor:pointer}
.todo{display:flex;align-items:center;gap:10px;padding:10px;background:#fff;border-radius:8px;margin-bottom:8px;box-shadow:0 1px 3px #cbd5e1}
.todo span{flex:1;overflow-wrap:anywhere}
.done span{text-decoration:line-through;color:#64748b}
.todo button{background:#dc2626;padding:6px 9px}
.empty{color:#64748b}
@media(max-width:420px){form{flex-direction:column}}
</style>
</head>
<body>
<main>
<h1>Todo list</h1>
<form id="form">
<input id="item" placeholder="New task" required maxlength="100">
<button type="submit">Add</button>
</form>
<section id="list" aria-live="polite"></section>
</main>
<script>
const form = document.getElementById("form");
const item = document.getElementById("item");
const list = document.getElementById("list");
let todos = JSON.parse(localStorage.getItem("ilyan-todos") || "[]");
const save = () => localStorage.setItem("ilyan-todos", JSON.stringify(todos));
function render() {
  list.innerHTML = "";
  if (!todos.length) {
    list.innerHTML = '<p class="empty">No tasks yet.</p>';
    return;
  }
  todos.forEach(t => {
    const row = document.createElement("div");
    row.className = "todo" + (t.done ? " done" : "");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = t.done;
    box.setAttribute("aria-label", "Toggle task");
    box.onchange = () => { t.done = box.checked; save(); render(); };
    const text = document.createElement("span");
    text.textContent = t.text;
    const del = document.createElement("button");
    del.textContent = "Delete";
    del.onclick = () => { todos = todos.filter(x => x.id !== t.id); save(); render(); };
    row.append(box, text, del);
    list.appendChild(row);
  });
}
form.onsubmit = e => {
  e.preventDefault();
  const text = item.value.trim();
  if (!text) return;
  todos.unshift({ id: Date.now(), text, done: false });
  save(); form.reset(); render(); item.focus();
};
render();
</script>
</body>
</html>"""
for prompt in [
    "Build a complete todo list app with HTML, CSS and JavaScript.",
    "Create a responsive todo app with add, complete and delete that uses localStorage.",
]:
    page(prompt, TODO_APP, "app")

# -------------------------------------------------------------- calculator
CALC_APP = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Calculator</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#e2e8f0;color:#0f172a;display:grid;place-items:center;min-height:100vh;padding:16px}
.calc{width:min(100%,320px);background:#fff;border-radius:14px;padding:12px;box-shadow:0 4px 16px #94a3b8}
.display{width:100%;font-size:1.6rem;text-align:right;padding:12px;margin-bottom:10px;border:1px solid #cbd5e1;border-radius:8px}
.keys{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.keys button{font:inherit;font-size:1.05rem;padding:12px 4px;border:0;border-radius:8px;background:#f1f5f9;cursor:pointer}
.keys button:hover{background:#e2e8f0}
.op{background:#2563eb;color:#fff}
.equals{background:#0f766e;color:#fff}
.clear{background:#dc2626;color:#fff}
@media(max-width:360px){.keys{gap:6px}.keys button{padding:10px 2px}}
</style>
</head>
<body>
<main class="calc">
<input id="display" class="display" value="0" readonly aria-label="Calculator display">
<div class="keys" id="keys">
<button class="clear" data-key="C">C</button>
<button data-key="(">(</button>
<button data-key=")">)</button>
<button data-key="Back">←</button>
<button data-key="7">7</button>
<button data-key="8">8</button>
<button data-key="9">9</button>
<button class="op" data-key="/">÷</button>
<button data-key="4">4</button>
<button data-key="5">5</button>
<button data-key="6">6</button>
<button class="op" data-key="*">×</button>
<button data-key="1">1</button>
<button data-key="2">2</button>
<button data-key="3">3</button>
<button class="op" data-key="-">-</button>
<button data-key="0">0</button>
<button data-key=".">.</button>
<button class="equals" data-key="=">=</button>
<button class="op" data-key="+">+</button>
</div>
</main>
<script>
const display = document.getElementById("display");
let expression = "";
function show(value) { display.value = value || "0"; }
function calculate() {
  if (!expression || !/^[0-9+\-*/.() ]+$/.test(expression)) return;
  try {
    const result = Function("return (" + expression + ")")();
    if (Number.isFinite(result)) {
      expression = String(Math.round(result * 1e10) / 1e10);
      show(expression);
    }
  } catch (error) {
    show("Error");
    expression = "";
  }
}
document.getElementById("keys").addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  const key = button.dataset.key;
  if (key === "C") { expression = ""; show(""); return; }
  if (key === "Back") { expression = expression.slice(0, -1); show(expression); return; }
  if (key === "=") { calculate(); return; }
  if (/[+*/-]$/.test(expression) && /[+*/]/.test(key)) {
    expression = expression.slice(0, -1) + key;
  } else {
    expression += key;
  }
  show(expression);
});
</script>
</body>
</html>"""
page("Build a working calculator with HTML buttons, CSS grid and JavaScript.", CALC_APP, "app")

# -------------------------------------------------------------------- quiz
QUIZ_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quiz</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f5f3ff;color:#1e1b4b}
main{max-width:600px;margin:0 auto;padding:16px}
.card{background:#fff;padding:16px;border-radius:12px;box-shadow:0 2px 8px #c4b5fd}
h1{font-size:1.4rem;margin:0 0 10px}
.option{display:block;width:100%;text-align:left;font:inherit;padding:10px;margin:8px 0;border:1px solid #c4b5fd;border-radius:8px;background:#fff;cursor:pointer}
.option:hover{background:#ede9fe}
.feedback{min-height:24px;font-weight:600;margin:8px 0}
.next{font:inherit;padding:10px 16px;border:0;border-radius:8px;background:#6d28d9;color:#fff;cursor:pointer}
.next:disabled{opacity:.5;cursor:default}
.progress{color:#5b21b6;margin:0 0 8px}
@media(max-width:480px){main{padding:10px}.card{padding:12px}}
</style>
</head>
<body>
<main>
<div class="card">
<h1>Quick quiz</h1>
<p class="progress" id="progress"></p>
<h2 id="question"></h2>
<div id="options"></div>
<p class="feedback" id="feedback"></p>
<button class="next" id="next" disabled>Next</button>
</div>
</main>
<script>
const questions = [
  { q: "What is the capital of Kerala?", options: ["Kochi", "Thiruvananthapuram", "Thrissur"], answer: 1 },
  { q: "What is 7 x 8?", options: ["54", "56", "64"], answer: 1 },
  { q: "Which tag creates a hyperlink?", options: ["<a>", "<link>", "<href>"], answer: 0 }
];
let index = 0;
let score = 0;
let answered = false;
let finished = false;
const progress = document.getElementById("progress");
const question = document.getElementById("question");
const options = document.getElementById("options");
const feedback = document.getElementById("feedback");
const next = document.getElementById("next");
function render() {
  answered = false;
  finished = false;
  feedback.textContent = "";
  next.disabled = true;
  next.textContent = index === questions.length - 1 ? "Finish" : "Next";
  const current = questions[index];
  progress.textContent = "Question " + (index + 1) + " of " + questions.length + " • Score " + score;
  question.textContent = current.q;
  options.innerHTML = "";
  current.options.forEach((label, i) => {
    const button = document.createElement("button");
    button.className = "option";
    button.textContent = label;
    button.onclick = () => {
      if (answered) return;
      answered = true;
      if (i === current.answer) { score++; feedback.textContent = "Correct!"; }
      else feedback.textContent = "Not quite. Correct answer: " + current.options[current.answer];
      next.disabled = false;
    };
    options.appendChild(button);
  });
}
function showResult() {
  finished = true;
  question.textContent = "You scored " + score + " / " + questions.length;
  progress.textContent = "Quiz complete";
  options.innerHTML = "";
  feedback.textContent = "";
  next.disabled = false;
  next.textContent = "Restart";
}
next.onclick = () => {
  if (finished) { index = 0; score = 0; render(); return; }
  if (index < questions.length - 1) { index++; render(); }
  else showResult();
};
render();
</script>
</body>
</html>"""
page("Build a multiple-choice quiz app with score tracking in one HTML file.", QUIZ_APP, "app")

# --------------------------------------------------------- expense tracker
EXPENSE_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Expenses</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f0fdf4;color:#14532d}
main{max-width:620px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:0 0 10px}
form{display:grid;grid-template-columns:1fr 120px auto;gap:8px;margin-bottom:12px}
input,button{font:inherit;padding:10px;border:1px solid #86efac;border-radius:8px}
button{background:#15803d;color:#fff;border:0;cursor:pointer}
.total{font-weight:700;margin:8px 0 12px}
.item{display:flex;justify-content:space-between;align-items:center;gap:10px;background:#fff;padding:10px;border-radius:8px;margin-bottom:8px;box-shadow:0 1px 3px #bbf7d0}
.item button{background:#dc2626;padding:6px 9px}
.empty{color:#4d7c0f}
@media(max-width:480px){form{grid-template-columns:1fr}}
</style>
</head>
<body>
<main>
<h1>Expense tracker</h1>
<form id="form">
<input id="name" placeholder="Item" required maxlength="80">
<input id="amount" type="number" min="0.01" step="0.01" placeholder="Amount" required>
<button type="submit">Add</button>
</form>
<p class="total" id="total"></p>
<section id="list" aria-live="polite"></section>
</main>
<script>
const form = document.getElementById("form");
const nameInput = document.getElementById("name");
const amountInput = document.getElementById("amount");
const list = document.getElementById("list");
const totalEl = document.getElementById("total");
let expenses = JSON.parse(localStorage.getItem("ilyan-expenses") || "[]");
const save = () => localStorage.setItem("ilyan-expenses", JSON.stringify(expenses));
function render() {
  list.innerHTML = "";
  const total = expenses.reduce((sum, e) => sum + e.amount, 0);
  totalEl.textContent = "Total: " + total.toFixed(2);
  if (!expenses.length) {
    list.innerHTML = '<p class="empty">No expenses yet.</p>';
    return;
  }
  expenses.forEach(e => {
    const row = document.createElement("div");
    row.className = "item";
    const label = document.createElement("span");
    label.textContent = e.name + " — " + e.amount.toFixed(2);
    const del = document.createElement("button");
    del.textContent = "Delete";
    del.setAttribute("aria-label", "Delete " + e.name);
    del.onclick = () => { expenses = expenses.filter(x => x.id !== e.id); save(); render(); };
    row.append(label, del);
    list.appendChild(row);
  });
}
form.onsubmit = event => {
  event.preventDefault();
  const name = nameInput.value.trim();
  const amount = Number(amountInput.value);
  if (!name || !Number.isFinite(amount) || amount <= 0) return;
  expenses.unshift({ id: Date.now(), name, amount });
  save(); form.reset(); render(); nameInput.focus();
};
render();
</script>
</body>
</html>"""
page("Build an expense tracker app with total calculation and localStorage.", EXPENSE_APP, "app")

# ------------------------------------------------------------ contact book
CONTACT_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Contacts</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#fff7ed;color:#431407}
main{max-width:620px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:0 0 10px}
form{display:grid;grid-template-columns:1fr 1fr auto;gap:8px;margin-bottom:10px}
input,button{font:inherit;padding:10px;border:1px solid #fdba74;border-radius:8px}
button{background:#c2410c;color:#fff;border:0;cursor:pointer}
.search{margin-bottom:12px}
.search input{width:100%}
.card{background:#fff;padding:10px;border-radius:8px;margin-bottom:8px;box-shadow:0 1px 3px #fed7aa;display:flex;justify-content:space-between;gap:10px;align-items:center}
.card strong{display:block}
.card button{background:#dc2626;padding:6px 9px}
.empty{color:#9a3412}
@media(max-width:480px){form{grid-template-columns:1fr}.card{flex-direction:column;align-items:flex-start}}
</style>
</head>
<body>
<main>
<h1>Contacts</h1>
<form id="form">
<input id="name" placeholder="Name" required maxlength="80">
<input id="phone" placeholder="Phone" required maxlength="30">
<button type="submit">Add</button>
</form>
<div class="search"><input id="q" placeholder="Search contacts" aria-label="Search contacts"></div>
<section id="list" aria-live="polite"></section>
</main>
<script>
const form = document.getElementById("form");
const nameInput = document.getElementById("name");
const phoneInput = document.getElementById("phone");
const query = document.getElementById("q");
const list = document.getElementById("list");
let contacts = JSON.parse(localStorage.getItem("ilyan-contacts") || "[]");
const save = () => localStorage.setItem("ilyan-contacts", JSON.stringify(contacts));
function render() {
  const q = query.value.trim().toLowerCase();
  const shown = contacts.filter(c => (c.name + " " + c.phone).toLowerCase().includes(q));
  list.innerHTML = "";
  if (!shown.length) {
    list.innerHTML = '<p class="empty">No contacts found.</p>';
    return;
  }
  shown.forEach(c => {
    const card = document.createElement("div");
    card.className = "card";
    const info = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = c.name;
    const span = document.createElement("span");
    span.textContent = c.phone;
    info.append(strong, span);
    const del = document.createElement("button");
    del.textContent = "Delete";
    del.onclick = () => { contacts = contacts.filter(x => x.id !== c.id); save(); render(); };
    card.append(info, del);
    list.appendChild(card);
  });
}
form.onsubmit = event => {
  event.preventDefault();
  const name = nameInput.value.trim();
  const phone = phoneInput.value.trim();
  if (!name || !phone) return;
  contacts.unshift({ id: Date.now(), name, phone });
  save(); form.reset(); render(); nameInput.focus();
};
query.oninput = render;
render();
</script>
</body>
</html>"""
page("Build a contact book web app with search, delete and localStorage.", CONTACT_APP, "app")

# ----------------------------------------------------------- habit tracker
HABIT_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Habits</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#fdf4ff;color:#581c87}
main{max-width:560px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:0 0 10px}
form{display:flex;gap:8px;margin-bottom:12px}
input,button{font:inherit;padding:10px;border:1px solid #e9d5ff;border-radius:8px}
input{flex:1;min-width:0}
button{background:#7e22ce;color:#fff;border:0;cursor:pointer}
.habit{display:flex;align-items:center;gap:10px;background:#fff;padding:10px;border-radius:8px;margin-bottom:8px;box-shadow:0 1px 3px #e9d5ff}
.habit span{flex:1}
.habit button{background:#dc2626;padding:6px 9px}
.checked span{text-decoration:line-through;color:#7e22ce}
.count{color:#6b21a8;margin:0 0 10px}
.empty{color:#7e22ce}
@media(max-width:420px){form{flex-direction:column}}
</style>
</head>
<body>
<main>
<h1>Habit tracker</h1>
<form id="form">
<input id="habit" placeholder="New habit" required maxlength="80">
<button type="submit">Add</button>
</form>
<p class="count" id="count"></p>
<section id="list" aria-live="polite"></section>
</main>
<script>
const form = document.getElementById("form");
const input = document.getElementById("habit");
const list = document.getElementById("list");
const count = document.getElementById("count");
let habits = JSON.parse(localStorage.getItem("ilyan-habits") || "[]");
const save = () => localStorage.setItem("ilyan-habits", JSON.stringify(habits));
function render() {
  const done = habits.filter(h => h.done).length;
  count.textContent = done + " of " + habits.length + " completed";
  list.innerHTML = "";
  if (!habits.length) {
    list.innerHTML = '<p class="empty">Add a habit to begin.</p>';
    return;
  }
  habits.forEach(h => {
    const row = document.createElement("div");
    row.className = "habit" + (h.done ? " checked" : "");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = h.done;
    box.setAttribute("aria-label", "Mark " + h.name + " done");
    box.onchange = () => { h.done = box.checked; save(); render(); };
    const text = document.createElement("span");
    text.textContent = h.name;
    const del = document.createElement("button");
    del.textContent = "Delete";
    del.onclick = () => { habits = habits.filter(x => x.id !== h.id); save(); render(); };
    row.append(box, text, del);
    list.appendChild(row);
  });
}
form.onsubmit = event => {
  event.preventDefault();
  const name = input.value.trim();
  if (!name) return;
  habits.push({ id: Date.now(), name, done: false });
  save(); form.reset(); render(); input.focus();
};
render();
</script>
</body>
</html>"""
page("Build a habit tracker with checkboxes, progress count and localStorage.", HABIT_APP, "app")

# ---------------------------------------------------------------- pomodoro
POMODORO_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pomodoro</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#0f172a;color:#f8fafc;display:grid;place-items:center;min-height:100vh;padding:16px}
.card{width:min(100%,360px);background:#1e293b;padding:24px;border-radius:16px;text-align:center;box-shadow:0 8px 24px #020617}
h1{font-size:1.3rem;margin:0 0 8px}
.time{font-size:4rem;font-weight:700;margin:12px 0;font-variant-numeric:tabular-nums}
.row{display:flex;gap:10px;justify-content:center}
button{font:inherit;padding:10px 16px;border:0;border-radius:8px;background:#38bdf8;color:#0f172a;cursor:pointer;font-weight:600}
button:disabled{opacity:.4;cursor:default}
.reset{background:#f472b6}
@media(max-width:420px){.time{font-size:3rem}.card{padding:16px}}
</style>
</head>
<body>
<main class="card">
<h1>Pomodoro timer</h1>
<div class="time" id="time" role="timer" aria-live="polite">25:00</div>
<div class="row">
<button id="start">Start</button>
<button id="reset" class="reset">Reset</button>
</div>
</main>
<script>
const timeEl = document.getElementById("time");
const startBtn = document.getElementById("start");
const resetBtn = document.getElementById("reset");
const totalSeconds = 25 * 60;
let remaining = totalSeconds;
let timer = null;
function show() {
  const minutes = String(Math.floor(remaining / 60)).padStart(2, "0");
  const seconds = String(remaining % 60).padStart(2, "0");
  timeEl.textContent = minutes + ":" + seconds;
  document.title = timeEl.textContent + " - Pomodoro";
}
function stop() {
  clearInterval(timer);
  timer = null;
  startBtn.textContent = "Start";
}
startBtn.onclick = () => {
  if (timer) { stop(); return; }
  if (remaining === 0) remaining = totalSeconds;
  startBtn.textContent = "Pause";
  timer = setInterval(() => {
    remaining -= 1;
    if (remaining <= 0) { remaining = 0; stop(); }
    show();
  }, 1000);
};
resetBtn.onclick = () => { stop(); remaining = totalSeconds; show(); };
show();
</script>
</body>
</html>"""
page("Build a Pomodoro timer with start, pause and reset using vanilla JavaScript.", POMODORO_APP, "app")

# ---------------------------------------------------------- unit converter
CONVERT_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Converter</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#ecfeff;color:#164e63}
main{max-width:480px;margin:0 auto;padding:16px}
.card{background:#fff;padding:16px;border-radius:12px;box-shadow:0 2px 8px #a5f3fc;display:grid;gap:10px}
h1{font-size:1.4rem;margin:0}
select,input,button{font:inherit;padding:10px;border:1px solid #a5f3fc;border-radius:8px;width:100%}
button{background:#0e7490;color:#fff;border:0;cursor:pointer}
.result{font-size:1.3rem;font-weight:700;min-height:32px;overflow-wrap:anywhere}
.hint{color:#64748b;font-size:.9rem;margin:0}
@media(max-width:400px){main{padding:10px}}
</style>
</head>
<body>
<main>
<h1>Unit converter</h1>
<div class="card">
<select id="category" aria-label="Category">
<option value="length">Length</option>
<option value="weight">Weight</option>
<option value="temperature">Temperature</option>
</select>
<input id="value" type="number" value="1" step="any" aria-label="Value">
<div><select id="from" aria-label="From unit"></select></div>
<div><select id="to" aria-label="To unit"></select></div>
<button id="convert">Convert</button>
<p class="result" id="result"></p>
<p class="hint">Length uses metres, weight uses kilograms, temperature uses Celsius.</p>
</div>
</main>
<script>
const units = {
  length: { m: 1, km: 1000, cm: 0.01, ft: 0.3048 },
  weight: { kg: 1, g: 0.001, lb: 0.45359237 },
  temperature: { C: "C", F: "F", K: "K" }
};
const category = document.getElementById("category");
const fromSel = document.getElementById("from");
const toSel = document.getElementById("to");
const valueInput = document.getElementById("value");
const result = document.getElementById("result");
function fillUnits() {
  const list = Object.keys(units[category.value]);
  fromSel.innerHTML = "";
  toSel.innerHTML = "";
  list.forEach(name => {
    fromSel.add(new Option(name, name));
    toSel.add(new Option(name, name));
  });
  toSel.selectedIndex = Math.min(1, list.length - 1);
  convert();
}
function convert() {
  const amount = Number(valueInput.value);
  if (!Number.isFinite(amount)) { result.textContent = "Enter a number"; return; }
  const type = category.value;
  const from = fromSel.value;
  const to = toSel.value;
  let output;
  if (type === "temperature") {
    let celsius = amount;
    if (from === "F") celsius = (amount - 32) * 5 / 9;
    if (from === "K") celsius = amount - 273.15;
    output = celsius;
    if (to === "F") output = celsius * 9 / 5 + 32;
    if (to === "K") output = celsius + 273.15;
  } else {
    output = amount * units[type][from] / units[type][to];
  }
  result.textContent = amount + " " + from + " = " + Number(output.toFixed(6)) + " " + to;
}
category.onchange = fillUnits;
document.getElementById("convert").onclick = convert;
[valueInput, fromSel, toSel].forEach(el => el.addEventListener("input", convert));
fillUnits();
</script>
</body>
</html>"""
page("Build a unit converter for length, weight and temperature with JavaScript.", CONVERT_APP, "app")

# -------------------------------------------------------------- flashcards
FLASH_APP = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Flashcards</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#fefce8;color:#713f12}
main{max-width:560px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:0 0 10px}
.card{background:#fff;border-radius:12px;padding:20px;min-height:180px;display:grid;place-items:center;text-align:center;box-shadow:0 2px 8px #fde68a;cursor:pointer}
.card p{font-size:1.15rem;margin:0;overflow-wrap:anywhere}
.hint{text-align:center;color:#a16207;font-size:.9rem;margin:8px 0 12px}
.row{display:flex;gap:8px}
button{flex:1;font:inherit;padding:10px;border:0;border-radius:8px;background:#ca8a04;color:#fff;cursor:pointer}
.secondary{background:#64748b}
@media(max-width:420px){main{padding:10px}.row{flex-direction:column}}
</style>
</head>
<body>
<main>
<h1>Flashcards</h1>
<div class="card" id="card" role="button" tabindex="0" aria-label="Flip card">
<p id="face"></p>
</div>
<p class="hint">Click the card to flip it.</p>
<div class="row">
<button id="prev" class="secondary">Previous</button>
<button id="next">Next</button>
</div>
</main>
<script>
const cards = [
  { front: "What is the capital of Kerala?", back: "Thiruvananthapuram" },
  { front: "What is 7 x 8?", back: "56" },
  { front: "What does HTML stand for?", back: "HyperText Markup Language" }
];
let index = 0;
let showingFront = true;
const face = document.getElementById("face");
const card = document.getElementById("card");
function render() {
  const current = cards[index];
  face.textContent = showingFront ? current.front : current.back;
}
function flip() { showingFront = !showingFront; render(); }
card.onclick = flip;
card.onkeydown = event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); flip(); } };
document.getElementById("prev").onclick = () => {
  index = (index - 1 + cards.length) % cards.length;
  showingFront = true;
  render();
};
document.getElementById("next").onclick = () => {
  index = (index + 1) % cards.length;
  showingFront = true;
  render();
};
render();
</script>
</body>
</html>"""
page("Build a flashcard app that flips cards and moves between questions.", FLASH_APP, "app")

# ----------------------------------------------------------- product cards
PRODUCT_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Products</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f8fafc;color:#0f172a}
header{background:#0f172a;color:#fff;padding:14px 16px}
header h1{margin:0;font-size:1.25rem}
main{max-width:960px;margin:0 auto;padding:16px}
.tools{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
input,select{font:inherit;padding:10px;border:1px solid #cbd5e1;border-radius:8px;flex:1;min-width:160px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.card{background:#fff;border-radius:10px;padding:14px;box-shadow:0 1px 4px #cbd5e1}
.card h2{font-size:1.05rem;margin:0 0 6px}
.price{font-weight:700;color:#2563eb;margin:0 0 6px}
.card p{margin:0 0 8px;color:#475569}
.empty{color:#64748b}
@media(max-width:480px){main{padding:10px}}
</style>
</head>
<body>
<header><h1>Product catalog</h1></header>
<main>
<div class="tools">
<input id="q" placeholder="Search products" aria-label="Search products">
<select id="sort" aria-label="Sort products">
<option value="name">Sort by name</option>
<option value="low">Price: low to high</option>
<option value="high">Price: high to low</option>
</select>
</div>
<section class="grid" id="grid" aria-live="polite"></section>
</main>
<script>
const products = [
  { name: "Notebook", price: 60, desc: "100 pages, ruled paper" },
  { name: "Pen", price: 10, desc: "Blue ballpoint pen" },
  { name: "Backpack", price: 899, desc: "Water-resistant daypack" },
  { name: "Water bottle", price: 350, desc: "1 litre stainless steel" }
];
const grid = document.getElementById("grid");
const query = document.getElementById("q");
const sort = document.getElementById("sort");
function render() {
  const q = query.value.trim().toLowerCase();
  let shown = products.filter(p => (p.name + " " + p.desc).toLowerCase().includes(q));
  if (sort.value === "low") shown = shown.slice().sort((a, b) => a.price - b.price);
  if (sort.value === "high") shown = shown.slice().sort((a, b) => b.price - a.price);
  if (sort.value === "name") shown = shown.slice().sort((a, b) => a.name.localeCompare(b.name));
  grid.innerHTML = "";
  if (!shown.length) {
    grid.innerHTML = '<p class="empty">No products match your search.</p>';
    return;
  }
  shown.forEach(p => {
    const card = document.createElement("article");
    card.className = "card";
    const h = document.createElement("h2");
    h.textContent = p.name;
    const price = document.createElement("p");
    price.className = "price";
    price.textContent = "Rs " + p.price;
    const desc = document.createElement("p");
    desc.textContent = p.desc;
    card.append(h, price, desc);
    grid.appendChild(card);
  });
}
query.oninput = render;
sort.onchange = render;
render();
</script>
</body>
</html>"""
page("Build a responsive product catalog page with clean cards, search and sorting.", PRODUCT_PAGE, "app")

# ---------------------------------------------- small focused web lessons
add("What makes a generated HTML page valid and reliable?",
    "A reliable page has: 1) a single <!DOCTYPE html>, <html>, <head> and <body>; 2) balanced start and end tags in the right order; 3) a <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> tag; 4) unique element IDs; 5) every CSS class used in HTML defined in CSS, and no invented framework utility classes; 6) working JavaScript placed after the elements it uses (or with defer); and 7) real content and controls that match the user's request.")
add("How do I fix a broken HTML page with unmatched div and section tags?",
    "Count nesting for each tag with an HTML validator or a stack. Every <div> needs one </div>, and every <section> needs one </section> in the right order. Remove duplicate blocks instead of adding more tags. Example correct structure:\n\n<section class=\"hero\">\n  <div class=\"wrap\">\n    <h1>My Notes</h1>\n    <p>Write and save notes in your browser.</p>\n  </div>\n</section>")
add("Why do my HTML classes do nothing?",
    "The class usually has no CSS rule. For example class=\"flex w-full justify-between\" only works if the page loads Tailwind or defines those classes. Without a framework, define your own classes in <style>:\n\n.row { display: flex; justify-content: space-between; gap: 8px; }\n.full { width: 100%; }\n\nThen use <div class=\"row full\">. Never invent class names such as border-right-offset-0 or lg:px-12 unless a stylesheet defines them.")
add("How do I write responsive CSS without a framework?",
    "Use a mobile-first layout, percentages or max-width, flexbox/grid wrapping, and one or two media queries:\n\n* { box-sizing: border-box; }\nmain { max-width: 960px; margin: 0 auto; padding: 16px; }\n.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }\n@media (max-width: 480px) { main { padding: 10px; } }\n\nTest narrow and wide screens and avoid fixed pixel widths on containers.")
add("Why does my JavaScript button click do nothing?",
    "Check four things: 1) the script runs after the HTML element exists (put <script> before </body>); 2) the ID in getElementById matches the HTML id exactly; 3) the event handler is attached and calls preventDefault() on form submit; 4) the browser console shows no errors. Quick check:\n\n<button id=\"saveBtn\">Save</button>\n<script>\nconst btn = document.getElementById(\"saveBtn\");\nbtn.addEventListener(\"click\", () => console.log(\"clicked\"));\n</script>")
add("How do I save app data in browser localStorage?",
    "Use JSON.stringify when saving and JSON.parse when loading, with a fallback for first visit:\n\nlet notes = JSON.parse(localStorage.getItem(\"my-notes\") || \"[]\");\nfunction saveNotes() {\n  localStorage.setItem(\"my-notes\", JSON.stringify(notes));\n}\nnotes.push({ id: Date.now(), text: \"Buy milk\" });\nsaveNotes();\n\nCall saveNotes() after every add, edit or delete so changes survive reload.")
add("How do I safely render user text in JavaScript without XSS?",
    "Use textContent instead of innerHTML for user input:\n\nconst h = document.createElement(\"h2\");\nh.textContent = note.title;\nconst p = document.createElement(\"p\");\np.textContent = note.text;\ncard.append(h, p);\n\nIf you must build HTML strings, escape &, < and > first. Never inject note text directly into innerHTML.")
add("How do I add a search box to a notes app?",
    "Keep an input and filter the array on every input event before rendering:\n\nconst search = document.getElementById(\"q\");\nsearch.addEventListener(\"input\", render);\nfunction render() {\n  const q = search.value.trim().toLowerCase();\n  const shown = notes.filter(n => (n.title + \" \" + n.text).toLowerCase().includes(q));\n  // render only the shown notes\n}\n\nUse trim() and toLowerCase() so search works with capital letters and extra spaces.")
add("How do I debug a broken script that starts with etElementById?",
    "The word document is missing or the start of the line was cut off. Replace the fragment with document.getElementById(\"list\"). Also check for duplicated <script> blocks and stray text such as 's'; left between statements. A clean script starts with valid JavaScript, for example:\n\nconst list = document.getElementById(\"list\");\nlist.textContent = \"Ready\";")
add("Why is my generated page missing its JavaScript behavior?",
    "Often the model outputs only HTML and CSS, or the <script> never appears. A complete app needs all three: HTML for structure and controls, CSS for layout and responsive styles, and JavaScript for state, events and saving. After writing the code, trace the main action: click Add, check the new note appears, reload the page, and confirm the note is still there.")
add("How do I check a web page before saying it is finished?",
    "Run this checklist: 1) one doctype, html, head and body; 2) all tags balanced; 3) viewport meta tag present; 4) all classes defined in CSS; 5) no missing getElementById targets; 6) the main feature works (add, edit, delete, search); 7) data survives reload with localStorage; 8) layout still works at 360 px width; 9) no console errors. If any item fails, fix the code and test again.")
add("How do I write a semantic HTML layout for an app?",
    "Use <header> for the top bar, <main> for the app content, <form> for input controls, <section> for lists or panels, <article> for each item card, and <button> for actions. Add labels or aria-label attributes for inputs and buttons. Example:\n\n<header><h1>Notes</h1></header>\n<main>\n  <form id=\"form\">...</form>\n  <input id=\"q\" aria-label=\"Search notes\">\n  <section id=\"list\"></section>\n</main>")
add("How do I fix duplicated cards in generated HTML?",
    "Duplicated cards usually come from copying the same block twice or rendering the JavaScript list into HTML that already contains hard-coded cards. Keep one empty container, for example <div id=\"list\"></div>, and let render() create each card once. Delete extra markup and remove duplicate render calls or duplicate event listeners.")
add("How do I fix a broken product card like <div class=\"-price\">Price</div>?",
    "Fix the malformed attribute and define the class in CSS:\n\n<div class=\"product-card\">\n  <h3>Notebook</h3>\n  <p class=\"price\">Rs 60</p>\n</div>\n\n.product-card { background: #fff; padding: 12px; border-radius: 8px; }\n.price { font-weight: 700; color: #2563eb; }\n\nAlso remove duplicate product cards and make sure every opening tag is closed.")
add("How do I clean duplicate <script> blocks and stray code?",
    "Keep exactly one <script> block before </body>. Remove repeated blocks, broken fragments such as 's'; and code that does not belong to any function. If two blocks attach the same listener, clicking once runs the action twice. Rebuild only the needed functions and test one action at a time.")

# -------------------------------------------- fix a broken note app
add("What is wrong with this broken note-app output? It uses undefined classes like flex w-full justify-between border-right-offset-0 px-2 py-2 rounded-md lg:px-12, repeats sections and 'See all' links, has unmatched </section> tags, wrong text like 'Time is of the mind' and no JavaScript.",
    "Problems: 1) undefined utility classes with no CSS rules; 2) duplicated cards and 'See all' links; 3) unbalanced <div>/<section> tags; 4) placeholder landing-page text instead of notes; 5) no JavaScript for add, edit, delete, search or localStorage.\n\nFix: use only classes defined in <style>, keep one empty <section id=\"list\">, balance every tag, show real note controls and write JavaScript for CRUD, search and saving. Test each action after writing the page.",
    "fix")
add("Fix this broken note-app output. It has undefined classes, duplicated 'See all' links and cards, unmatched </section> tags, wrong text like 'Time is of the mind' and no JavaScript. Give the complete corrected app.",
    NOTE_APP,
    "fix")

add("My notes app shows 'No notes yet' even after I add a note. Why?",
    "Common causes: the form submits and reloads the page, the submit handler does not call event.preventDefault(), the new note is not pushed into the notes array, render() is not called after saving, or the input ID in JavaScript does not match the HTML. Fix the submit handler and re-render:\n\nform.onsubmit = e => {\n  e.preventDefault();\n  notes.unshift({ id: Date.now(), title: title.value, text: text.value });\n  localStorage.setItem(\"notes\", JSON.stringify(notes));\n  render();\n  form.reset();\n};")
add("Why do notes disappear after refreshing my page?",
    "The notes live only in memory. Save them to localStorage after every change and load them on startup:\n\nlet notes = JSON.parse(localStorage.getItem(\"notes\") || \"[]\");\nfunction save() { localStorage.setItem(\"notes\", JSON.stringify(notes)); }\n\nCall save() after add, edit and delete, then reload the page to confirm persistence.")
add("How do I edit an existing note in a JavaScript notes app?",
    "Track an editingId. When Edit is clicked, copy the note into the form and set editingId. On submit, update the matching note instead of adding a new one:\n\nlet editingId = null;\nfunction onEdit(note) {\n  editingId = note.id;\n  title.value = note.title;\n  text.value = note.text;\n}\n// in submit:\nif (editingId) notes = notes.map(n => n.id === editingId ? { ...n, title, text } : n);\nelse notes.unshift({ id: Date.now(), title, text });\neditingId = null;\nsave(); render();")
add("How do I delete a note safely in JavaScript?",
    "Give every note a unique id, filter it out, save and re-render:\n\nfunction deleteNote(id) {\n  notes = notes.filter(n => n.id !== id);\n  localStorage.setItem(\"notes\", JSON.stringify(notes));\n  render();\n}\n\nBuild the Delete button with textContent and onclick = () => deleteNote(n.id). Do not remove nodes directly from HTML without updating the array.")
add("How do I use event delegation for dynamic note buttons?",
    "Listen on the container and check the clicked button's data attribute:\n\nlist.addEventListener(\"click\", event => {\n  const button = event.target.closest(\"button[data-action]\");\n  if (!button) return;\n  const id = Number(button.dataset.id);\n  if (button.dataset.action === \"delete\") deleteNote(id);\n});\n\nEach rendered button uses data-action=\"delete\" data-id=\"<id>\". This keeps working for notes added later.")
add("What is the difference between innerHTML and textContent?",
    "innerHTML parses the string as HTML, so user text containing < or > can inject tags or scripts (XSS). textContent uses the string as plain text, which is slower to type but safer. Use textContent for titles, note bodies, names and messages; use innerHTML only for trusted static markup.")

# ------------------------------------------------ HTML/CSS/JS coding lessons
add("How do I center a div with CSS flexbox?",
    "Make the parent a flex container and center both axes:\n\n```css\n.stage {\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  min-height: 100vh;\n}\n```\n\n`align-items` centers vertically (cross axis), `justify-content` horizontally (main axis). Add `min-height: 100vh` so the stage fills the screen. This is the modern one-block centering recipe.")
add("How do I make a responsive card grid with CSS grid?",
    "```css\n.grid {\n  display: grid;\n  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n  gap: 16px;\n}\n```\n\n`auto-fit` + `minmax(220px, 1fr)` creates as many columns as fit: cards are at least 220px wide and stretch equally. No media queries needed for this pattern - it adapts by itself.")
add("How do CSS variables work for a light/dark theme?",
    "```css\n:root {\n  --bg: #ffffff;\n  --text: #111111;\n}\n[data-theme=\"dark\"] {\n  --bg: #111111;\n  --text: #f5f5f5;\n}\nbody { background: var(--bg); color: var(--text); }\n```\n\nDefine variables once, override them under `[data-theme=\"dark\"]`, and toggle the attribute from JavaScript: `document.documentElement.dataset.theme = \"dark\"`. Every property using `var(--bg)` updates instantly.")
add("How do CSS keyframe animations work?",
    "```css\n@keyframes fadeSlide {\n  from { opacity: 0; transform: translateY(12px); }\n  to { opacity: 1; transform: translateY(0); }\n}\n.card { animation: fadeSlide 0.5s ease both; }\n.card:hover { transform: scale(1.03); }\n```\n\n`@keyframes` names the motion stages (`from`/`to` or percentages). The shorthand sets duration, easing and fill mode. Hover transforms add micro-interactions; pair with `transition: transform 0.2s` for smoothness.")
add("How do media queries make a page responsive?",
    "```css\n/* desktop default */\n.layout { display: flex; gap: 20px; }\n\n/* phones: stack vertically */\n@media (max-width: 640px) {\n  .layout { flex-direction: column; }\n  h1 { font-size: 1.5rem; }\n}\n```\n\nRules inside `@media (max-width: 640px)` apply only at or below 640px viewport width. Design mobile-first when possible: base styles for phones, `@media (min-width: ...)` to enhance for tablets/desktops.")
add("What are semantic HTML tags and why use them?",
    "Semantic tags describe meaning: `header`, `nav`, `main`, `section`, `article`, `footer`, `figure`, `time`.\n\n```html\n<header><h1>Site</h1><nav>...</nav></header>\n<main>\n  <section>...</section>\n  <article>...</article>\n</main>\n<footer>...</footer>\n```\n\nBenefits: accessibility (screen readers navigate by landmarks), SEO, and clearer code than a soup of generic `div`s. Use `div` only when no semantic tag fits.")
add("How do I add built-in form validation in HTML?",
    "```html\n<form>\n  <label>Email <input type=\"email\" required></label>\n  <label>Password\n    <input type=\"password\" minlength=\"8\" required>\n  </label>\n  <label>Age <input type=\"number\" min=\"1\" max=\"120\"></label>\n  <button>Send</button>\n</form>\n```\n\n`type`, `required`, `minlength`, `min`/`max` and `pattern` trigger native browser validation with helpful messages - free, accessible, and zero JavaScript. Always *also* validate on the server; browser checks are UX, not security.")
add("Write JavaScript code for a counter button.",
    "```html\n<button id=\"minus\">-</button>\n<span id=\"count\">0</span>\n<button id=\"plus\">+</button>\n```\n\n```js\nlet count = 0;\nconst out = document.getElementById(\"count\");\ndocument.getElementById(\"plus\").onclick = () => out.textContent = ++count;\ndocument.getElementById(\"minus\").onclick = () => out.textContent = --count;\n```\n\nKeep state in one variable, render with `textContent` (safe), and attach handlers after the elements exist (script at end of body).")
add("Explain JavaScript map, filter and reduce with an example.",
    "```js\nconst prices = [100, 250, 40, 320, 75];\n\nconst big = prices.filter(p => p >= 100);      // [100, 250, 320]\nconst withTax = big.map(p => p * 1.1);          // [110, 275, 352]\nconst total = withTax.reduce((sum, p) => sum + p, 0);\n\nconsole.log(big, withTax, total);  // total = 737\n```\n\n`filter` keeps matching items, `map` transforms each item, `reduce` folds the list into one value (start at initial `0`). Chaining them is the idiomatic functional pipeline - clearer than manual loops for most data work.")
add("How do I fetch data with async/await in JavaScript?",
    "```js\nasync function loadUser(id) {\n  try {\n    const res = await fetch(`https://api.example.com/users/${id}`);\n    if (!res.ok) throw new Error(`HTTP ${res.status}`);\n    const user = await res.json();\n    return user;\n  } catch (error) {\n    console.error(\"load failed\", error);\n    return null;\n  }\n}\n```\n\n`await` pauses until the promise settles; `try/catch` handles network and HTTP errors. Check `res.ok` - `fetch` only rejects on network failure, not on 404/500. Note: file:// pages may hit CORS limits; serve over http.")
add("How do I save data in the browser with localStorage?",
    "```js\n// save\nlocalStorage.setItem(\"theme\", \"dark\");\nlocalStorage.setItem(\"todos\", JSON.stringify([{ text: \"Learn JS\", done: false }]));\n\n// load\nconst theme = localStorage.getItem(\"theme\") || \"light\";\nconst todos = JSON.parse(localStorage.getItem(\"todos\") || \"[]\");\nconsole.log(theme, todos);\n```\n\nlocalStorage stores strings only, so objects go through `JSON.stringify`/`parse`. It persists per origin across reloads. Never store secrets there - it is readable by any script on the page.")
add("Write a JavaScript class with inheritance.",
    "```js\nclass Animal {\n  constructor(name) { this.name = name; }\n  speak() { return `${this.name} makes a sound`; }\n}\n\nclass Dog extends Animal {\n  speak() { return `${this.name} says woof`; }\n}\n\nconst d = new Dog(\"Bruno\");\nconsole.log(d.speak());  // Bruno says woof\n```\n\n`extends` inherits fields and methods; overriding `speak()` replaces the parent version. Modern JS classes are sugar over prototypes, but read like classic OOP - same mental model as Java/Python classes.")
add("How do destructuring, spread and default parameters work in JavaScript?",
    "```js\nconst user = { name: \"Asha\", age: 25, city: \"Kochi\" };\nconst { name, age } = user;                 // destructure\nconst copy = { ...user, age: 26 };          // spread + override\nconst [first, ...rest] = [1, 2, 3, 4];      // first=1, rest=[2,3,4]\n\nfunction greet(person, greeting = \"Hello\") {\n  return `${greeting}, ${person.name}`;\n}\nconsole.log(greet(copy));  // Hello, Asha\n```\n\nThese three features show up everywhere in modern JS/React code. Spread is shallow: nested objects are still shared references.")
add("How do I debounce a search input in JavaScript?",
    "```js\nlet timer;\ninput.addEventListener(\"input\", event => {\n  clearTimeout(timer);\n  timer = setTimeout(() => search(event.target.value), 300);\n});\n```\n\nTyping fires many `input` events; debounce waits until typing pauses for 300ms, then runs once. This cuts API calls and re-renders dramatically. Clear the pending timer on every keystroke (`clearTimeout`).")
add("How do I validate a form with JavaScript before submit?",
    "```js\nform.addEventListener(\"submit\", event => {\n  const email = emailInput.value.trim();\n  if (!email.includes(\"@\")) {\n    event.preventDefault();  // stop the reload/submit\n    errorBox.textContent = \"Enter a valid email\";\n    emailInput.focus();\n    return;\n  }\n  // valid: let the form submit normally\n});\n```\n\n`preventDefault()` stops submission when checks fail. Combine with native HTML validation (`required`, `type=email`) and always re-validate on the server - client checks are only for instant user feedback.")

# ------------------------------------------------------ mastery apps (shop/chat)
page("Build a small shop app in HTML with products, add to cart and a total.", """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ShopHub</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f7f7f5;color:#111}
.top{display:flex;justify-content:space-between;align-items:center;padding:14px 20px;background:#111;color:#fff;position:sticky;top:0}
.top h1{font-size:20px;margin:0}
.cartinfo{font-weight:700}
main{max-width:900px;margin:0 auto;padding:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
.card{background:#fff;border:1px solid #ddd;border-radius:14px;padding:16px}
.card h3{margin:0 0 6px;font-size:16px}
.price{color:#555;font-weight:700;margin:0 0 12px}
.btn{background:#111;color:#fff;border:0;border-radius:10px;padding:9px 14px;cursor:pointer;font-weight:600}
.cartbox{background:#fff;border:1px solid #ddd;border-radius:14px;padding:16px;margin-top:18px}
.cartbox h2{margin:0 0 10px;font-size:17px}
.cartbox ul{margin:0 0 12px;padding-left:18px}
.crow{margin:4px 0;color:#333}
</style>
</head>
<body>
<header class="top"><h1>ShopHub</h1><div class="cartinfo">Cart: <span id="cartCount">0</span> items · ₹<span id="cartTotal">0</span></div></header>
<main>
<div id="grid" class="grid"></div>
<section class="cartbox"><h2>Your cart</h2><ul id="cartList"></ul><button id="clearBtn" class="btn">Clear cart</button></section>
</main>
<script>
const products=[
 {name:"Notebook",price:120},{name:"Pen set",price:250},
 {name:"Water bottle",price:499},{name:"Backpack",price:1499}
];
const cart={};
const grid=document.getElementById("grid");
products.forEach((p,i)=>{
 const card=document.createElement("div");card.className="card";
 const h=document.createElement("h3");h.textContent=p.name;
 const pr=document.createElement("p");pr.className="price";pr.textContent="₹"+p.price;
 const btn=document.createElement("button");btn.className="btn";btn.textContent="Add to cart";
 btn.onclick=()=>{cart[i]=(cart[i]||0)+1;renderCart();};
 card.append(h,pr,btn);grid.appendChild(card);
});
function renderCart(){
 let count=0,total=0;const list=document.getElementById("cartList");list.innerHTML="";
 Object.keys(cart).forEach(i=>{
  const p=products[i],q=cart[i];count+=q;total+=p.price*q;
  const li=document.createElement("li");li.className="crow";
  li.textContent=p.name+" x"+q+" = ₹"+(p.price*q);list.appendChild(li);
 });
 document.getElementById("cartCount").textContent=count;
 document.getElementById("cartTotal").textContent=total;
}
document.getElementById("clearBtn").onclick=()=>{
 for(const k in cart)delete cart[k];renderCart();
};
renderCart();
</script>
</body>
</html>""")

page("Build a chat app UI in HTML with sending messages and an auto reply.", """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chat</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f4f4f2;color:#111;display:flex;flex-direction:column;height:100vh}
.top{background:#111;color:#fff;padding:14px 18px;font-weight:700;font-size:17px}
.msgs{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.bubble{max-width:75%;padding:10px 14px;border-radius:16px;line-height:1.4}
.bot{background:#fff;border:1px solid #ddd;align-self:flex-start;border-bottom-left-radius:4px}
.mine{background:#111;color:#fff;align-self:flex-end;border-bottom-right-radius:4px}
.row{display:flex;gap:8px;padding:12px;background:#fff;border-top:1px solid #ddd}
.field{flex:1;border:1px solid #ccc;border-radius:12px;padding:11px 14px;font-size:15px}
.btn{background:#111;color:#fff;border:0;border-radius:12px;padding:11px 18px;font-weight:700;cursor:pointer}
</style>
</head>
<body>
<header class="top">Ilyan Chat</header>
<div id="msgs" class="msgs"></div>
<form id="form" class="row"><input id="text" class="field" placeholder="Type a message" autocomplete="off"><button class="btn">Send</button></form>
<script>
const msgs=document.getElementById("msgs");
const form=document.getElementById("form");
const input=document.getElementById("text");
const replies=["Got it! Tell me more.","Interesting - what else?","I can help with that.","Nice! Anything else?"];
let nextReply=0;
function addMsg(text,mine){
 const d=document.createElement("div");
 d.className=mine?"bubble mine":"bubble bot";
 d.textContent=text;msgs.appendChild(d);
 msgs.scrollTop=msgs.scrollHeight;
}
addMsg("Hi! Send me a message.",false);
form.onsubmit=e=>{
 e.preventDefault();
 const text=input.value.trim();if(!text)return;
 addMsg(text,true);input.value="";
 setTimeout(()=>addMsg(replies[nextReply++%replies.length],false),700);
};
</script>
</body>
</html>""")

page("Build a kanban board in HTML with three columns and move buttons.", """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kanban</title>
<style>
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,sans-serif;background:#f4f4f2;color:#111}
.top{background:#111;color:#fff;padding:14px 18px;font-weight:700;font-size:17px}
.controls{display:flex;gap:8px;padding:14px 18px;max-width:1000px;margin:0 auto}
.field{flex:1;border:1px solid #ccc;border-radius:10px;padding:10px 12px;font-size:15px}
.btn{background:#111;color:#fff;border:0;border-radius:10px;padding:10px 16px;font-weight:700;cursor:pointer}
.board{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:0 18px 18px;max-width:1000px;margin:0 auto}
.col{background:#eceae6;border-radius:14px;padding:12px;min-height:200px}
.col h2{font-size:15px;margin:2px 0 12px}
.card{background:#fff;border:1px solid #ddd;border-radius:10px;padding:10px 12px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;gap:8px}
.move{border:1px solid #ccc;background:#fff;border-radius:8px;width:28px;height:28px;cursor:pointer;font-weight:700}
@media (max-width:640px){.board{grid-template-columns:1fr}}
</style>
</head>
<body>
<header class="top">Kanban Board</header>
<div class="controls"><input id="newTitle" class="field" placeholder="New card title"><button id="addBtn" class="btn">Add card</button></div>
<main id="board" class="board"></main>
<script>
const names=["To do","Doing","Done"];
const columns=[["Plan the trip"],["Write the code"],["Ship the app"]];
const board=document.getElementById("board");
function render(){
 board.innerHTML="";
 columns.forEach((cards,col)=>{
  const sec=document.createElement("section");sec.className="col";
  const h=document.createElement("h2");h.textContent=names[col];sec.appendChild(h);
  cards.forEach((title,idx)=>{
   const card=document.createElement("div");card.className="card";
   const label=document.createElement("span");label.textContent=title;card.appendChild(label);
   [-1,1].forEach(dir=>{
    const target=col+dir;if(target<0||target>2)return;
    const b=document.createElement("button");b.className="move";
    b.textContent=dir<0?"‹":"›";b.dataset.col=col;b.dataset.idx=idx;b.dataset.dir=dir;
    card.appendChild(b);
   });
   sec.appendChild(card);
  });
  board.appendChild(sec);
 });
}
board.addEventListener("click",e=>{
 const b=e.target.closest("button.move");if(!b)return;
 const col=+b.dataset.col,idx=+b.dataset.idx,dir=+b.dataset.dir;
 const card=columns[col].splice(idx,1)[0];
 columns[col+dir].push(card);render();
});
document.getElementById("addBtn").onclick=()=>{
 const input=document.getElementById("newTitle");
 const text=input.value.trim();if(!text)return;
 columns[0].push(text);input.value="";render();
};
render();
</script>
</body>
</html>""")

# ------------------------------------------------- web mastery short lessons
add("How does the CSS box model work?",
    "Every element is four nested boxes: **content** (text/image), **padding** (space inside, around content), **border**, then **margin** (space outside).\n\n```css\n.card {\n  width: 200px;          /* content width */\n  padding: 16px;         /* inside the border */\n  border: 2px solid #333;\n  margin: 12px;          /* outside the border */\n  box-sizing: border-box; /* width INCLUDES padding+border = 200px total */\n}\n```\n\n`box-sizing: border-box` is essential: without it, `width: 200px` plus padding overflows the intended size. Set it globally with `* { box-sizing: border-box; }` on most projects. Margins of siblings can collapse; padding never does.")
add("How does CSS specificity decide which style wins?",
    "When rules conflict, the browser compares **specificity** (a vector, compared left to right): inline style > IDs > classes/attributes/pseudo-classes > elements > universal `*`.\n\n```css\np { color: black; }        /* 0-0-1 */\n.note { color: blue; }      /* 0-1-0 beats element */\n#main .note { color: red; } /* 1-1-0 beats class */\n```\n\n`!important` beats everything but is a smell - fix specificity instead. Later rules win ties at equal specificity. Keep selectors short (`.card`, `#saveBtn`) so styles stay predictable; deep chains like `nav ul li a.active` are brittle.")
add("How do position sticky and z-index work for a navbar/ad?",
    "```css\n.nav { position: sticky; top: 0; z-index: 100; }\n.modal-backdrop { position: fixed; inset: 0; z-index: 200; }\n.modal { position: relative; z-index: 210; }\n```\n\n`sticky` sticks when scrolling reaches `top: 0` but still occupies layout space. `z-index` only works on positioned elements (`relative`/`absolute`/`fixed`/`sticky`) and orders overlap within the same stacking context. Higher = closer. Modals need a higher index than navs; tooltips higher still.")
add("How do I make fluid typography with clamp()?",
    "```css\nh1 { font-size: clamp(1.5rem, 4vw + 1rem, 3rem); }\np { font-size: clamp(1rem, 1vw + 0.8rem, 1.25rem); }\n```\n\n`clamp(min, preferred, max)` grows smoothly between the limits: on phones it stays near `min`, on desktops it caps at `max`, and in between it scales with viewport width (`vw`). This replaces bursts of media queries with one fluid rule - the modern responsive type technique.")
add("How do CSS transitions differ from animations?",
    "A **transition** animates *between two states on demand* (hover, focus, class change). A **keyframe animation** runs a named multi-stage timeline automatically.\n\n```css\n.btn { transition: transform .2s ease, background .2s; }\n.btn:hover { transform: scale(1.05); }\n\n@keyframes pulse { 0%,100% {opacity:1} 50% {opacity:.5} }\n.dot { animation: pulse 2s infinite; }\n```\n\nRule: reacting to events -> transition; looping/entrance effects -> animation. Both should respect `prefers-reduced-motion` for accessibility.")
add("How do I support dark mode automatically with prefers-color-scheme?",
    "```css\n:root { --bg:#fff; --text:#111; }\n@media (prefers-color-scheme: dark) {\n  :root { --bg:#111; --text:#f2f2f2; }\n}\nbody { background: var(--bg); color: var(--text); }\n```\n\nThe media query mirrors the *operating system* setting - zero JavaScript needed. For a manual toggle, combine variables with a `data-theme` attribute override (separate lesson). Also set `<meta name=\"theme-color\">` so mobile browser chrome matches.")
add("How do skeleton loading screens work in CSS?",
    "```css\n.skel {\n  height: 18px; border-radius: 6px;\n  background: linear-gradient(90deg, #e5e5e5 25%, #f3f3f3 50%, #e5e5e5 75%);\n  background-size: 200% 100%;\n  animation: shimmer 1.2s infinite;\n}\n@keyframes shimmer { to { background-position: -200% 0; } }\n```\n\nWhile data loads, show grey placeholder blocks shaped like the real content, with a moving shine gradient. It feels faster than a spinner because the layout is already visible - no layout jump when results arrive.")
add("How do I make a website accessible with ARIA and semantics?",
    "Start with native HTML (`button`, `a`, `label` for inputs) - they are accessible for free. Add ARIA only for gaps:\n\n```html\n<button aria-label=\"Close dialog\">×</button>\n<nav aria-label=\"Main\">...</nav>\n<input aria-describedby=\"hint\" >\n<p id=\"hint\">At least 8 characters</p>\n```\n\n`aria-label` names icon-only controls for screen readers; `aria-describedby` links help text to fields. Also ensure visible focus styles, sufficient contrast, and full keyboard operation. Semantics first, ARIA second - never ARIA instead of a real button.")
add("Explain JavaScript closures with a counter factory.",
    "```js\nfunction makeCounter(start = 0) {\n  let count = start;          // private state\n  return {\n    inc() { return ++count; },\n    get() { return count; }\n  };\n}\n\nconst a = makeCounter(10);\nconst b = makeCounter();\nconsole.log(a.inc(), a.get(), b.get());  // 11 11 0\n```\n\nA closure is a function that remembers variables from where it was *created*, even after that scope returns. Each `makeCounter` call creates a fresh `count` - independent private state, no classes needed. Modules, hooks and event handlers all rely on closures.")
add("What is the difference between promises and async/await?",
    "They are the same machinery: `async/await` is readable syntax *over* promises.\n\n```js\n// Promise chains\nfetch(url).then(r => r.json()).then(data => render(data))\n  .catch(err => showError(err));\n\n// async/await (usually clearer for multi-step logic)\nasync function load() {\n  try {\n    const data = await (await fetch(url)).json();\n    render(data);\n  } catch (err) { showError(err); }\n}\n```\n\n`await` pauses an async function until the promise settles. Sequential steps read top-to-bottom; for parallel work use `Promise.all([...])`. Errors: `.catch` vs `try/catch` - pick one style per function.")
add("How does event delegation work in JavaScript?",
    "Instead of a listener per button, put ONE listener on the parent and check what was clicked:\n\n```js\nlist.addEventListener(\"click\", e => {\n  const btn = e.target.closest(\"button[data-action]\");\n  if (!btn) return;\n  const id = btn.dataset.id;\n  if (btn.dataset.action === \"delete\") deleteItem(id);\n});\n```\n\nWorks for dynamically added elements, uses one handler, and scales to long lists. `closest()` climbs from the clicked node to the matching button (clicks often land on inner spans). Essential for tables, feeds and kanban boards.")
add("How do I draw a bar chart with the Canvas API?",
    "```js\nconst ctx = document.getElementById(\"chart\").getContext(\"2d\");\nconst data = [120, 250, 90, 320];\nconst max = Math.max(...data);\nconst barW = 60, gap = 20;\nctx.font = \"13px sans-serif\";\ndata.forEach((v, i) => {\n  const h = (v / max) * 180;\n  const x = 20 + i * (barW + gap), y = 200 - h;\n  ctx.fillStyle = \"#111\";\n  ctx.fillRect(x, y, barW, h);\n  ctx.fillText(v, x, y - 6);\n});\n```\n\nCanvas is immediate-mode: you draw pixels, the browser does not track shapes. Scale values to pixels, then `fillRect` bars and `fillText` labels. For serious charts use a library (Chart.js) - hand canvas is for simple visuals.")
add("How do I reveal elements on scroll with IntersectionObserver?",
    "```js\nconst items = document.querySelectorAll(\".reveal\");\nconst io = new IntersectionObserver(entries => {\n  entries.forEach(en => {\n    if (en.isIntersecting) {\n      en.target.classList.add(\"shown\");\n      io.unobserve(en.target);\n    }\n  });\n}, { threshold: 0.2 });\nitems.forEach(el => io.observe(el));\n```\n\n```css\n.reveal { opacity: 0; transform: translateY(16px); transition: .5s; }\n.reveal.shown { opacity: 1; transform: none; }\n```\n\nThe observer watches viewport intersection efficiently (no scroll listeners). Add the class once, then unobserve to save work.")
add("How do I format money and dates for users with Intl?",
    "```js\nconst money = new Intl.NumberFormat(\"en-IN\", {\n  style: \"currency\", currency: \"INR\"\n});\nconsole.log(money.format(123456));  // ₹1,23,456\n\nconst day = new Intl.DateTimeFormat(\"en-IN\", {\n  day: \"numeric\", month: \"short\", year: \"numeric\"\n});\nconsole.log(day.format(new Date()));  // e.g. 24 Dec 2026\n```\n\n`Intl` handles locale grouping (Indian lakh system!), currency symbols and date styles correctly for the user's region. Never hand-format money/dates - locale rules are subtle and `Intl` already knows them.")
add("How do I throttle a scroll or resize listener in JavaScript?",
    "```js\nlet ticking = false;\nwindow.addEventListener(\"scroll\", () => {\n  if (ticking) return;          // already scheduled\n  ticking = true;\n  requestAnimationFrame(() => {\n    onScroll();                  // do the work once per frame\n    ticking = false;\n  });\n});\n```\n\nScroll fires far more often than frames render. Throttling with `requestAnimationFrame` caps work at ~60fps and aligns it with painting, keeping scrolling smooth. Debounce (wait for pause) fits search inputs; throttle (max rate) fits scroll/resize.")
add("How do ES modules work with import and export?",
    "```js\n// math.js\nexport function add(a, b) { return a + b; }\nexport const PI = 3.14159;\n\n// main.js\nimport { add, PI } from \"./math.js\";\nconsole.log(add(2, PI));\n```\n\n`export` exposes names; `import { name }` brings them in (named imports must match exactly). A default export (`export default ...`) is imported without braces. Modules are deferred by default and have their own scope - no global pollution. Load with `<script type=\"module\" src=\"main.js\">`.")
add("How do I handle keyboard shortcuts in JavaScript?",
    "```js\ndocument.addEventListener(\"keydown\", e => {\n  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === \"k\") {\n    e.preventDefault();          // stop browser default\n    searchInput.focus();\n  }\n  if (e.key === \"Escape\") closeDialog();\n});\n```\n\nCheck modifiers (`ctrlKey`/`metaKey` for Ctrl vs Cmd on Mac), normalize `e.key` case, and always `preventDefault` when hijacking browser shortcuts. Ignore shortcuts while typing in inputs unless they are global by design.")
add("How do I POST JSON to an API with fetch?",
    "```js\nasync function sendTodo(title) {\n  const res = await fetch(\"/api/todos\", {\n    method: \"POST\",\n    headers: { \"Content-Type\": \"application/json\" },\n    body: JSON.stringify({ title, done: false })\n  });\n  if (!res.ok) throw new Error(`HTTP ${res.status}`);\n  return res.json();\n}\n```\n\nPOST sends data in the body as a JSON string with the matching `Content-Type`. Check `res.ok` before trusting the response, and handle errors with `try/catch`. GET is for reading; POST creates - APIs expect the method to match the intent.")

# make sure every app has at least one debugging/checklist lesson; report summary
with open("web_lessons.jsonl", "w", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"wrote web_lessons.jsonl: {len(rows)} rows")
print("kinds:", {k: sum(1 for r in rows if r['kind'] == k) for k in sorted({r['kind'] for r in rows})})
print("chars:", min(len(r['assistant']) for r in rows), "to", max(len(r['assistant']) for r in rows))

#!/usr/bin/env python3
"""Build slides/index.html from slides/slides.md. Markdown is the source of truth."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MD_PATH = ROOT / "slides.md"
HTML_PATH = ROOT / "index.html"

FENCE_RE = re.compile(r"^```([a-zA-Z0-9_-]*)\s*$")
META_RE = re.compile(r"^(class|skip):\s*(.*)$")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
EM_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
CODE_RE = re.compile(r"`([^`]+)`")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def split_slides(src: str) -> list[str]:
    slides: list[str] = []
    buf: list[str] = []
    in_code = False
    for line in src.splitlines():
        if FENCE_RE.match(line.strip()):
            in_code = not in_code
            buf.append(line)
            continue
        if not in_code and line.strip() == "---":
            slides.append("\n".join(buf).strip("\n"))
            buf = []
            continue
        buf.append(line)
    tail = "\n".join(buf).strip("\n")
    if tail.strip():
        slides.append(tail)
    return [s for s in slides if s.strip()]


def parse_slide(raw: str) -> dict:
    lines = raw.splitlines()
    meta: dict[str, str] = {}
    i = 0
    while i < len(lines):
        m = META_RE.match(lines[i].strip())
        if m:
            meta[m.group(1)] = m.group(2).strip()
            i += 1
            continue
        if lines[i].strip() == "":
            i += 1
            continue
        break
    rest = "\n".join(lines[i:])
    notes = ""
    notes_match = re.search(r"(?m)^Notes:\s*$", rest)
    if notes_match:
        notes = rest[notes_match.end() :].strip()
        rest = rest[: notes_match.start()].rstrip()
    return {"meta": meta, "body": rest, "notes": notes}


def inline(text: str) -> str:
    text = text.replace("<br>", "\x00BR\x00")
    parts: list[str] = []
    last = 0
    for m in CODE_RE.finditer(text):
        parts.append(_inline_no_code(text[last : m.start()]))
        parts.append(f"<code>{html.escape(m.group(1))}</code>")
        last = m.end()
    parts.append(_inline_no_code(text[last:]))
    return "".join(parts).replace("\x00BR\x00", "<br>")


def _inline_no_code(text: str) -> str:
    text = html.escape(text)
    text = LINK_RE.sub(r'<a href="\2">\1</a>', text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = EM_RE.sub(r"<em>\1</em>", text)
    return text


def is_table_sep(line: str) -> bool:
    s = line.strip()
    return bool(s) and set(s) <= set("|-: ") and "|" in s and "-" in s


def parse_table(lines: list[str], start: int) -> tuple[str, int]:
    rows = []
    i = start
    while i < len(lines) and "|" in lines[i]:
        if is_table_sep(lines[i]):
            i += 1
            continue
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        rows.append(cells)
        i += 1
    if not rows:
        return "", start
    head, body = rows[0], rows[1:]
    out = ["<table>", "<thead><tr>"]
    out.extend(f"<th>{inline(c)}</th>" for c in head)
    out.append("</tr></thead><tbody>")
    for row in body:
        out.append("<tr>")
        out.extend(f"<td>{inline(c)}</td>" for c in row)
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out), i


def render_md(src: str) -> str:
    lines = src.replace("\r\n", "\n").splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith(":::") and len(line.strip()) > 3:
            name = line.strip()[3:].strip()
            i += 1
            inner: list[str] = []
            while i < len(lines) and lines[i].strip() != ":::":
                inner.append(lines[i])
                i += 1
            if i < len(lines) and lines[i].strip() == ":::":
                i += 1
            body = "\n".join(inner).strip("\n")
            if name == "layer":
                html_inner = "<br>\n".join(inline(ln) for ln in body.splitlines())
                out.append(f'<p class="layer">{html_inner}</p>')
            elif name == "boxes":
                raw_boxes = body.split("::box")
                parts = ['<div class="boxes">']
                first = True
                for box in raw_boxes:
                    box = box.strip()
                    if not box:
                        continue
                    if not first:
                        parts.append('<div class="arrow">→</div>')
                    first = False
                    parts.append(f'<div class="box">{render_md(box)}</div>')
                parts.append("</div>")
                out.append("".join(parts))
            elif name in {"subtitle", "big", "muted"}:
                text = "<br>\n".join(body.splitlines())
                out.append(f'<p class="{name}">{inline_keep_br(text)}</p>')
            elif name == "ask":
                if any(
                    ln.lstrip().startswith(("- ", "* ")) or re.match(r"^\d+\.\s+", ln)
                    for ln in body.splitlines()
                    if ln.strip()
                ):
                    out.append(f'<div class="ask">{render_md(body)}</div>')
                else:
                    chunks = []
                    for para in body.split("\n\n"):
                        para = para.strip()
                        if not para:
                            continue
                        html_p = "<br>\n".join(inline(ln) for ln in para.splitlines())
                        chunks.append(f"<p>{html_p}</p>")
                    out.append(f'<div class="ask">{"".join(chunks)}</div>')
            else:
                out.append(f'<div class="{name}">{render_md(body)}</div>')
            continue
        if FENCE_RE.match(line.strip()):
            lang = FENCE_RE.match(line.strip()).group(1) or "text"
            i += 1
            code: list[str] = []
            while i < len(lines) and not FENCE_RE.match(lines[i].strip()):
                code.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            out.append(
                f'<pre><code class="language-{html.escape(lang)}" data-trim>'
                f"{html.escape(chr(10).join(code))}\n</code></pre>"
            )
            continue
        start = i
        while i < len(lines) and not lines[i].startswith(":::") and not FENCE_RE.match(lines[i].strip()):
            i += 1
        block = "\n".join(lines[start:i])
        if block.strip():
            out.append(render_block(block))
    return "\n".join(c for c in out if c)


def inline_keep_br(text: str) -> str:
    return "<br>\n".join(inline(part) for part in text.split("<br>\n"))


def render_block(block: str) -> str:
    lines = block.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and is_table_sep(lines[i + 1]):
            table, i = parse_table(lines, i)
            out.append(table)
            continue
        hm = re.match(r"^(#{1,3})\s+(.*)$", line)
        if hm:
            level = len(hm.group(1))
            text = hm.group(2).replace(" \\n ", "<br>").replace("\\n", "<br>")
            out.append(f"<h{level}>{inline_keep_br(text)}</h{level}>")
            i += 1
            continue
        if re.match(r"^\d+\.\s+", line) or line.lstrip().startswith(("- ", "* ")):
            items = []
            ordered = bool(re.match(r"^\d+\.\s+", line))
            tag = "ol" if ordered else "ul"
            while i < len(lines):
                ln = lines[i]
                if re.match(r"^\d+\.\s+", ln):
                    items.append(re.sub(r"^\d+\.\s+", "", ln))
                    ordered = True
                    tag = "ol"
                    i += 1
                elif ln.lstrip().startswith(("- ", "* ")):
                    items.append(re.sub(r"^\s*[-*]\s+", "", ln))
                    i += 1
                elif ln.strip() == "":
                    i += 1
                    if i < len(lines) and (
                        re.match(r"^\d+\.\s+", lines[i]) or lines[i].lstrip().startswith(("- ", "* "))
                    ):
                        continue
                    break
                else:
                    break
            lis = "".join(f"<li>{inline(item)}</li>" for item in items)
            out.append(f"<{tag}>{lis}</{tag}>")
            continue
        para = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,3})\s+", lines[i]) and not lines[i].startswith("|") and not lines[i].lstrip().startswith(("- ", "* ")) and not re.match(r"^\d+\.\s+", lines[i]):
            para.append(lines[i])
            i += 1
        text = " ".join(para)
        out.append(f"<p>{inline(text)}</p>")
    return "\n".join(out)


def slide_html(parsed: dict) -> str:
    cls = parsed["meta"].get("class", "").strip()
    skip = parsed["meta"].get("skip", "").strip()
    classes = f' class="{html.escape(cls)}"' if cls else ""
    parts = [f"      <section{classes}>"]
    if skip:
        parts.append(f'        <p class="skip">{html.escape(skip)}</p>')
    body = render_md(parsed["body"]).strip()
    if body:
        indented = "\n".join(
            ("        " + line if line else line) for line in body.splitlines()
        )
        parts.append(indented)
    if parsed["notes"]:
        notes = html.escape(parsed["notes"])
        parts.append(f'        <aside class="notes">\n{notes}\n        </aside>')
    parts.append("      </section>")
    return "\n".join(parts)


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>How Computers Remember — Aman Mangal</title>
  <!-- Generated from slides.md by build.py. Edit slides.md, then run: python3 build.py -->
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/dist/reveal.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/dist/theme/white.css">
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/plugin/highlight/monokai.css">
  <style>
    :root {{
      --r-background-color: #f7f5f0;
      --r-main-font: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
      --r-heading-font: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
      --r-main-font-size: 36px;
      --r-heading-color: #1c1917;
      --r-main-color: #292524;
      --r-link-color: #1d4ed8;
      --r-selection-background-color: #fde68a;
    }}
    .reveal {{ font-weight: 430; }}
    .reveal h1, .reveal h2, .reveal h3 {{
      font-weight: 650;
      text-transform: none;
      letter-spacing: -0.02em;
    }}
    .reveal h1 {{ font-size: 2.4em; }}
    .reveal h2 {{ font-size: 1.55em; }}
    .reveal .subtitle {{ color: #57534e; font-size: 0.7em; margin-top: 1.2em; }}
    .reveal .ask {{
      margin-top: 1.2em;
      padding: 0.7em 0.9em;
      background: #fff;
      border-left: 4px solid #1d4ed8;
      font-size: 0.72em;
      text-align: left;
    }}
    .reveal .ask strong {{ color: #1d4ed8; }}
    .reveal ul {{ display: block; }}
    .reveal pre {{ width: 100%; font-size: 0.48em; box-shadow: none; }}
    .reveal pre code {{ padding: 1em 1.1em; }}
    .reveal table {{ font-size: 0.62em; }}
    .reveal .tight-table table {{ font-size: 0.5em; }}
    .reveal table th {{ background: #1c1917; color: #fafaf9; }}
    .reveal table th, .reveal table td {{ padding: 0.45em 0.7em; border: 1px solid #d6d3d1; }}
    .reveal .boxes {{ display: flex; gap: 1.4em; align-items: stretch; justify-content: center; margin-top: 1.2em; }}
    .reveal .box {{
      background: #fff;
      border: 2px solid #1c1917;
      padding: 0.8em 1em;
      min-width: 280px;
      text-align: left;
      font-size: 0.62em;
    }}
    .reveal .box h3 {{ font-size: 1.15em; margin: 0 0 0.4em; }}
    .reveal .arrow {{ align-self: center; font-size: 1.4em; font-weight: 700; }}
    .reveal .muted {{ color: #57534e; font-size: 0.62em; }}
    .reveal .big {{ font-size: 1.35em; font-weight: 650; line-height: 1.35; }}
    .reveal .layer {{ font-family: ui-monospace, "IBM Plex Mono", monospace; font-size: 0.55em; line-height: 1.7; }}
    .reveal section {{ text-align: left; }}
    .reveal .center-slide {{ text-align: center; }}
    .reveal .check-slide h2 {{ color: #1d4ed8; }}
    .reveal .check-slide .ask {{ font-size: 0.82em; border-left-width: 6px; }}
    .reveal .progress {{ color: #1d4ed8; }}
    .skip {{ font-size: 0.45em; color: #a8a29e; letter-spacing: 0.04em; text-transform: uppercase; }}
  </style>
</head>
<body>
  <div class="reveal">
    <div class="slides">

{slides}

    </div>
  </div>
  <script src="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/dist/reveal.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/plugin/notes/notes.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/reveal.js@5.1.0/plugin/highlight/highlight.js"></script>
  <script>
    Reveal.initialize({{
      hash: true,
      slideNumber: true,
      progress: true,
      controls: true,
      width: 1280,
      height: 720,
      margin: 0.08,
      transition: "none",
      plugins: [RevealHighlight, RevealNotes]
    }});

    // Open index.html?live while editing to auto-refresh on every rebuild.
    // Plain index.html never polls, so nothing reloads during the talk.
    if (location.search.indexOf("live") !== -1) {{
      var stamp = null;
      setInterval(function () {{
        fetch(location.pathname, {{ method: "HEAD", cache: "no-store" }})
          .then(function (r) {{
            var m = r.headers.get("last-modified");
            if (stamp && m && m !== stamp) {{ location.reload(); }}
            if (m) {{ stamp = m; }}
          }})
          .catch(function () {{}});
      }}, 1000);
    }}
  </script>
</body>
</html>
"""


def build() -> None:
    src = MD_PATH.read_text(encoding="utf-8")
    idx = src.find("\n---\n")
    if idx != -1:
        src = src[idx + 5 :]
    slides = [slide_html(parse_slide(s)) for s in split_slides(src)]
    HTML_PATH.write_text(TEMPLATE.format(slides="\n\n".join(slides)), encoding="utf-8")
    print(f"Wrote {HTML_PATH.name} ({len(slides)} slides) from {MD_PATH.name}")


def watch() -> None:
    """Rebuild whenever slides.md or build.py changes. Ctrl+C to stop."""
    import time

    watched = [MD_PATH, Path(__file__).resolve()]
    stamps: dict[Path, float] = {}
    print("Watching slides.md — edit and save, HTML rebuilds. Ctrl+C to stop.")
    while True:
        changed = False
        for path in watched:
            try:
                mtime = path.stat().st_mtime
            except OSError:
                continue
            if stamps.get(path) != mtime:
                stamps[path] = mtime
                changed = True
        if changed:
            try:
                build()
            except Exception as exc:  # keep watching after a bad edit
                print(f"build failed: {exc}")
        time.sleep(0.5)


if __name__ == "__main__":
    if "--watch" in sys.argv[1:]:
        try:
            watch()
        except KeyboardInterrupt:
            print("\nstopped watching")
    else:
        build()

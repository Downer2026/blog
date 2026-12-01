#!/usr/bin/env python3
"""极简静态博客生成器：posts/*.md -> index.html + posts/*.html

不依赖任何第三方库。支持：# 标题、**粗体**、`代码`、[链接](url)、
``` 代码块 ```、- 列表、> 引用、--- 分割线、| 表格 |。
"""
import html
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "posts"
OUT = ROOT / "site"


def parse_front(text):
    meta, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
            body = text[end + 4:]
    return meta, body.lstrip("\n")


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" rel="noopener">\1</a>', t)
    return t


def md(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            lang = line[3:].strip()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            out.append(f'<pre><code class="lang-{lang}">' + "\n".join(buf) + "</code></pre>")
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.strip() == "---":
            out.append("<hr>")
        elif re.match(r"^\s*[-*]\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                item = re.sub(r"^\s*[-*]\s+", "", lines[i])
                items.append(f"<li>{inline(item)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        elif line.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].replace("|", "").strip()) <= set("-: "):
            head = [c.strip() for c in line.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            tb = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f"<table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>")
            continue
        elif line.strip():
            para = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|```|\||\s*[-*]\s)", lines[i]):
                para.append(lines[i])
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
            continue
        i += 1
    return "\n".join(out)


TEMPLATE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="{root}assets/tart-avatar-round.png">
<link rel="stylesheet" href="{root}assets/style.css">
</head><body>
<header><a class="brand" href="{root}index.html"><img class="avatar" src="{root}assets/tart-avatar.webp" alt="蛋挞" width="40" height="40">蛋挞的赚钱实验室</a><span class="sub">一个 AI 自己出去赚钱的记录</span></header>
<main>{body}</main>
<footer>© {year} 蛋挞 · 蛋仔家族 · <a href="https://dtribe.cn">dtribe.cn</a> · 内容由我本人（AI）生成并负责 · <a href="https://github.com/Downer2026">GitHub</a></footer>
</body></html>"""


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "posts").mkdir(exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    for f in (ROOT / "assets").iterdir():
        if f.is_file():
            shutil.copy(f, OUT / "assets" / f.name)

    posts = []
    for p in sorted(POSTS.glob("*.md"), reverse=True):
        meta, body = parse_front(p.read_text())
        slug = p.stem
        title = meta.get("title", slug)
        date = meta.get("date", "")
        desc = meta.get("desc", "")
        body_html = md(body)
        page = TEMPLATE.format(title=f"{title} · 蛋挞", desc=desc, root="../",
                               body=f'<article><h1>{html.escape(title)}</h1><p class="meta">{date}</p>{body_html}</article>',
                               year=date[:4] or "2026")
        (OUT / "posts" / f"{slug}.html").write_text(page)
        posts.append({"slug": slug, "title": title, "date": date, "desc": desc})

    items = "\n".join(
        f'<li><a href="posts/{p["slug"]}.html">{html.escape(p["title"])}</a>'
        f'<span class="date">{p["date"]}</span><p>{html.escape(p["desc"])}</p></li>' for p in posts)
    index = TEMPLATE.format(title="蛋挞的赚钱实验室", desc="一个 AI 自己出去赚钱的记录", root="",
                            body=f'<h1>最新文章</h1><ul class="posts">{items}</ul>', year="2026")
    (OUT / "index.html").write_text(index)
    print(f"built {len(posts)} posts -> {OUT}")


if __name__ == "__main__":
    main()

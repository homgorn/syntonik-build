# -*- coding: utf-8 -*-
"""HTML -> Markdown: делает index.md для каждой страницы (копия для LLM).

Использование:
    python tools/make_md.py            # все страницы
    python tools/make_md.py site/blog/x/index.html
"""
import glob, html as html_mod, os, re, sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SITE = cfg.SITE

SKIP_BLOCKS = re.compile(
    r"<(script|style|noscript|svg)\b.*?</\1>|"
    r"<!--AI_TOOLS:START-->.*?<!--AI_TOOLS:END-->|"
    r"<!--AI_ASK:START-->.*?<!--AI_ASK:END-->|"
    r"<div class=\"share\".*?</div>",
    re.S | re.I)
NAV_BLOCKS = re.compile(r"<nav\b.*?</nav>|<header\b.*?</header>|<footer\b.*?</footer>|"
                        r"<button\b.*?</button>|<a class=\"skip-link\".*?</a>", re.S | re.I)


def _abs(page_url, rel):
    rel = (rel or "").strip()
    if rel.startswith(("mailto:", "tel:", "#", "data:")):
        return rel
    if rel.startswith(("http://", "https://")):
        return rel
    return urljoin(page_url + "/", rel)


def _text(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = html_mod.unescape(s)
    return re.sub(r"[ \t\r\f\v]+", " ", s).strip()


def _inline(s, page_url):
    """Ссылки/картинки/жирный в инлайне."""
    def img(m):
        tag = m.group(0)
        alt = re.search(r'alt="([^"]*)"', tag)
        src = re.search(r'src="([^"]*)"', tag)
        if not src:
            return ""
        return "![%s](%s)" % (_text(alt.group(1)) if alt else "",
                              _abs(page_url, html_mod.unescape(src.group(1))))
    s = re.sub(r"<img\b[^>]*>", img, s, flags=re.I)

    def link(m):
        href = m.group(1) or ""
        text = _text(m.group(2))
        if not text:
            return ""
        if href.startswith("#"):
            return text
        return "[%s](%s)" % (text, _abs(page_url, html_mod.unescape(href)))
    s = re.sub(r"<a\b[^>]*href=\"([^\"]*)\"[^>]*>(.*?)</a>", link, s, flags=re.S | re.I)
    s = re.sub(r"<(?:strong|b)>(.*?)</(?:strong|b)>", r"**\1**", s, flags=re.S | re.I)
    s = re.sub(r"<(?:em|i)>(.*?)</(?:em|i)>", r"*\1*", s, flags=re.S | re.I)
    s = re.sub(r"<code>(.*?)</code>", r"`\1`", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html_mod.unescape(s).strip()
    # «<b>18+</b><span>автомобилей» -> «**18+** автомобилей»
    s = re.sub(r"\*\*(?=[А-Яа-яA-Za-z0-9])", "** ", s)
    return s


def _table(md_html, page_url):
    rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", md_html, re.S | re.I)
    grid = []
    for r in rows:
        cells = re.findall(r"<(?:th|td)\b[^>]*>(.*?)</(?:th|td)>", r, re.S | re.I)
        grid.append([_inline(c, page_url).replace("\n", " ").replace("|", "\\|") for c in cells])
    if not grid:
        return ""
    width = max(len(r) for r in grid)
    grid = [r + [""] * (width - len(r)) for r in grid]
    out = ["| " + " | ".join(grid[0]) + " |",
           "|" + "---|" * width]
    for r in grid[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out) + "\n"


def html_to_md(doc, page_url, base_rel=""):
    """Вернуть Markdown для основного содержимого страницы."""
    m = re.search(r"<main\b[^>]*>(.*?)</main>", doc, re.S | re.I)
    body = m.group(1) if m else doc
    # h1 страницы уже стоит в шапке .md — убираем дубль из содержимого
    body = re.sub(r"<h1\b[^>]*>.*?</h1>", "", body, count=1, flags=re.S | re.I)
    body = NAV_BLOCKS.sub("", body)
    body = SKIP_BLOCKS.sub("", body)

    # таблицы -> pipe-таблицы
    body = re.sub(r"<table\b[^>]*>(.*?)</table>",
                  lambda mm: "\n" + _table(mm.group(1), page_url) + "\n", body, flags=re.S | re.I)

    # заголовки
    for lvl in (1, 2, 3, 4, 5, 6):
        body = re.sub(r"<h%d\b[^>]*>(.*?)</h%d>" % (lvl, lvl),
                      lambda mm, l=lvl: "\n%s %s\n\n" % ("#" * l, _inline(mm.group(1), page_url)),
                      body, flags=re.S | re.I)

    # callout
    body = re.sub(r"<div class=\"callout\"[^>]*>(.*?)</div>",
                  lambda mm: "\n> " + _inline(mm.group(1), page_url).replace("\n", "\n> ") + "\n\n",
                  body, flags=re.S | re.I)

    # FAQ details
    body = re.sub(r"<details[^>]*>\s*<summary>(.*?)</summary>(.*?)</details>",
                  lambda mm: "\n**" + _text(mm.group(1)) + "**\n\n" +
                             _inline(mm.group(2), page_url) + "\n\n",
                  body, flags=re.S | re.I)

    # списки
    def ol(m):
        items = re.findall(r"<li\b[^>]*>(.*?)</li>", m.group(1), re.S | re.I)
        return "\n" + "\n".join("%d. %s" % (i + 1, _inline(it, page_url).replace("\n", " "))
                                for i, it in enumerate(items)) + "\n\n"
    def ul(m):
        items = re.findall(r"<li\b[^>]*>(.*?)</li>", m.group(1), re.S | re.I)
        return "\n" + "\n".join("- " + _inline(it, page_url).replace("\n", " ")
                                for it in items) + "\n\n"
    body = re.sub(r"<ol\b[^>]*>(.*?)</ol>", ol, body, flags=re.S | re.I)
    body = re.sub(r"<ul\b[^>]*>(.*?)</ul>", ul, body, flags=re.S | re.I)

    # абзацы и прочее
    body = re.sub(r"<p\b[^>]*>(.*?)</p>",
                  lambda mm: "\n" + _inline(mm.group(1), page_url) + "\n\n", body, flags=re.S | re.I)
    body = re.sub(r"<(div|section|article|figure|figcaption|h1|hr)\b[^>]*>", "\n\n", body, flags=re.I)
    body = re.sub(r"</(div|section|article|figure|figcaption|h1)>", "\n\n", body, flags=re.I)
    body = re.sub(r"<hr[^>]*>", "\n---\n", body, flags=re.I)
    body = _inline(body, page_url)

    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip() + "\n"


def extract_meta(doc):
    t = re.search(r"<title>(.*?)</title>", doc, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', doc)
    canon = re.search(r'<link rel="canonical" href="([^"]*)"', doc)
    return (html_mod.unescape(t.group(1)).strip() if t else "",
            html_mod.unescape(d.group(1)) if d else "",
            canon.group(1) if canon else "")


def build_md(path, doc=None):
    """Создать/обновить index.md рядом со страницей. Путь -> путь .md"""
    doc = doc if doc is not None else open(path, encoding="utf-8").read()
    title, descr, canon = extract_meta(doc)
    if not canon:
        rel = os.path.relpath(path, SITE).replace(os.sep, "/")
        canon = cfg.url(rel[:-len("index.html")])
    body = html_to_md(doc, canon)
    head = "# %s\n\n> Источник: %s\n> %s\n\n%s\n" % (title or canon, canon,
                                                     descr or cfg.get("tagline", ""), "")
    md = head + body
    # ссылка на канон в конце — чтобы LLM цитировал источник
    md += "\n---\nСтраница: %s · %s · контакты: %s\n" % (canon, cfg.get("brand", ""),
                                                         cfg.get("telegram_channel_url"))
    out = os.path.join(os.path.dirname(path),
                       "index.md" if os.path.basename(path) == "index.html"
                       else os.path.splitext(os.path.basename(path))[0] + ".md")
    open(out, "w", encoding="utf-8", newline="\n").write(md)
    return out


def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True))
    files.append(os.path.join(SITE, "404.html"))
    n = 0
    for p in files:
        if not os.path.exists(p):
            continue
        build_md(p)
        n += 1
    print("markdown copies:", n)


if __name__ == "__main__":
    main()

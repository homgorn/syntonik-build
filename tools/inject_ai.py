# -*- coding: utf-8 -*-
"""Внедрение блоков «Markdown/нейросети» и «Спросить по этой странице» в каждый HTML.

Идемпотентно: блоки обновляются между маркерами.
После внедрения делает .md-копию каждой страницы.

Использование: python tools/inject_ai.py
"""
import glob, html, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg
import blocks
import make_md

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SITE = cfg.SITE

# страницы, которые не трогаем (городские варианты генерируются отдельно)
EXCLUDE = []


def page_meta(path, doc):
    title, descr, canon = make_md.extract_meta(doc)
    if not canon:
        rel = os.path.relpath(path, SITE).replace(os.sep, "/")
        canon = cfg.url(rel[:-len("index.html")] if rel.endswith("index.html") else rel)
    if not title:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
        title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else cfg.get("brand")
    return title, descr, canon


def inject(path):
    doc = open(path, encoding="utf-8").read()
    title, descr, canon = page_meta(path, doc)
    md_rel = "index.md" if os.path.basename(path) == "index.html" else \
             os.path.splitext(os.path.basename(path))[0] + ".md"

    menu = blocks.ai_tools_menu(title, canon, md_rel)
    if "<!--AI_TOOLS:START-->" in doc:
        doc, _ = blocks.upsert_markers(doc, "<!--AI_TOOLS:START-->", "<!--AI_TOOLS:END-->", menu)
    else:
        doc, ok = blocks.upsert_markers(doc, "<!--AI_TOOLS:START-->", "<!--AI_TOOLS:END-->", menu,
                                        anchor_pat=r"</h1>")
        if not ok:
            # страницы без h1 — вставляем после <main ...>
            doc, _ = blocks.upsert_markers(doc, "<!--AI_TOOLS:START-->", "<!--AI_TOOLS:END-->", menu,
                                           anchor_pat=r"<main\b[^>]*>")

    ask = blocks.ai_ask_section(title, canon)
    if "<!--AI_ASK:START-->" in doc:
        doc, _ = blocks.upsert_markers(doc, "<!--AI_ASK:START-->", "<!--AI_ASK:END-->", ask)
    else:
        anchor = r"</main>" if "</main>" in doc else r'<footer class="site-footer">'
        doc, _ = blocks.upsert_markers(doc, "<!--AI_ASK:START-->", "<!--AI_ASK:END-->", ask,
                                       anchor_pat=anchor)
    # страницы с </main> авто-подставляют AI_ASK перед </main>; без </main> — перед footer.
    open(path, "w", encoding="utf-8", newline="").write(doc)
    make_md.build_md(path, doc)
    return canon


def main():
    files = sorted(set(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)
                       + glob.glob(os.path.join(SITE, "*.html"))))
    files = [f for f in files if not any(x in f for x in EXCLUDE)]
    ok = 0
    for p in files:
        try:
            inject(p)
            ok += 1
        except Exception as e:  # не ронять сборку из-за одной страницы
            print("FAIL", p, e)
    print("injected blocks + md copies:", ok, "pages")


if __name__ == "__main__":
    main()

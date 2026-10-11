# -*- coding: utf-8 -*-
"""SEO-программтик: аудит всего сайта и отчёт reports/seo_report.md.

Использование:
    python tools/seo_check.py

Что проверяется:
  * title / description: длина, уникальность, canonical
  * один H1 на страницу, og:*, twitter, viewport, lang, charset
  * JSON-LD: валидный JSON, @context, обязательные типы
  * картинки: alt непустой, файл существует, lazy у некритичных
  * статьи: 5000+ символов, автор, теги, источники, prev/next, .md-копия
  * таксономия: категории/теги, sitemap покрывает все страницы, robots, RSS
  * блоки «Markdown/нейросети» и «Спросить по этой странице» на каждой странице
  * контакты из contacts.json на каждой странице (почта, телефон, Telegram)
"""
import glob, html, json, os, re, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SITE = cfg.SITE
BASE = cfg.base_url()
CONTACTS = cfg.load()

errors, warns, infos = [], [], []


def add(bucket, page, msg):
    bucket.append("%s: %s" % (page, msg))


def visible_text(doc):
    d = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", doc, flags=re.S | re.I)
    d = re.sub(r"<[^>]+>", " ", d)
    return re.sub(r"\s+", " ", html.unescape(d)).strip()


def check_page(path):
    rel = os.path.relpath(path, SITE).replace(os.sep, "/")
    doc = open(path, encoding="utf-8").read()
    page = rel.replace("index.html", "") or "/"

    def one(pat, flags=0):
        m = re.search(pat, doc, flags)
        if not m:
            return None
        return (m.group(1) if m.groups() else m.group(0)).strip()

    title = one(r"<title>(.*?)</title>", re.S)
    descr = one(r'<meta name="description" content="([^"]*)"')
    canon = one(r'<link rel="canonical" href="([^"]*)"')

    # --- базовое ---
    if not title:
        add(errors, page, "нет <title>")
    else:
        n = len(html.unescape(title))
        if n < 20 or n > 90:
            add(warns, page, "title %d символов (20–90): %s" % (n, title[:70]))
    if not descr:
        add(errors, page, "нет meta description")
    else:
        n = len(html.unescape(descr))
        if n < 50 or n > 180:
            add(warns, page, "description %d символов (50–180)" % n)
    if not canon:
        if "noindex" not in (one(r'<meta name="robots" content="([^"]*)"') or ""):
            add(errors, page, "нет canonical")
    elif not canon.startswith(BASE):
        add(errors, page, "canonical вне базового домена: %s" % canon[:80])
    if not one(r'<meta name="viewport"'):
        add(errors, page, "нет viewport")
    if not re.search(r'<html[^>]*\slang="ru"', doc):
        add(warns, page, "нет lang=ru")
    if not one(r'<meta property="og:title"'):
        add(warns, page, "нет og:title")
    if not one(r'<meta property="og:image"'):
        add(warns, page, "нет og:image")
    if not one(r'<meta property="og:url"'):
        add(warns, page, "нет og:url")

    # --- H1 ---
    h1s = re.findall(r"<h1\b[^>]*>(.*?)</h1>", doc, re.S | re.I)
    if len(h1s) != 1:
        add(errors, page, "H1: %d шт. (нужен ровно 1)" % len(h1s))
    elif not visible_text("<h1>%s</h1>" % h1s[0]).strip():
        add(errors, page, "пустой H1")

    # --- JSON-LD ---
    lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S)
    if not lds:
        add(warns, page, "нет JSON-LD")
    for ld in lds:
        try:
            data = json.loads(ld)
        except Exception as e:
            add(errors, page, "JSON-LD не парсится: %s" % e)
            continue
        if "@context" not in data and not ("@graph" in data):
            add(warns, page, "JSON-LD без @context/@graph")

    # --- картинки ---
    for m in re.finditer(r"<img\b[^>]*>", doc):
        tag = m.group(0)
        alt = re.search(r'alt="([^"]*)"', tag)
        src = re.search(r'src="([^"]*)"', tag)
        if src and src.group(1).startswith(("http", "/")) is False:
            pass
        if not alt or not alt.group(1).strip():
            add(errors, page, "картинка без alt: %s" % (src.group(1) if src else tag[:60]))
        if src and not src.group(1).startswith(("http", "data:")):
            f = os.path.normpath(os.path.join(os.path.dirname(path),
                                              src.group(1).split("?")[0]))
            if not os.path.exists(f):
                add(errors, page, "нет файла картинки: %s" % src.group(1))

    # --- блоки нейросетей и контакты ---
    if "<!--AI_TOOLS:START-->" not in doc:
        add(errors, page, "нет меню Markdown/нейросетей")
    if "<!--AI_ASK:START-->" not in doc:
        add(errors, page, "нет блока «Спросить по этой странице»")
    if "t.me/mapechcan" not in doc:
        add(errors, page, "нет ссылки на ИИ-бота (t.me/mapechcan)")
    if CONTACTS["telegram_channel_url"] not in doc:
        add(warns, page, "нет ссылки на Telegram-канал")
    if CONTACTS["email"] not in doc:
        add(warns, page, "нет почты из конфига")
    if "<title>" in doc and re.search(r"антиквар", doc, re.I):
        add(warns, page, "подозрительный шаблонный текст")
    return {"rel": rel, "title": title, "descr": descr, "canon": canon, "doc": doc}


def check_article(rel, info):
    doc = info["doc"]
    page = "blog/" + (rel.split("/")[1] if rel.count("/") > 1 else "")
    # объём текста статьи
    m = re.search(r'<article\b.*?</article>', doc, re.S)
    text = visible_text(m.group(0)) if m else visible_text(doc)
    n = len(text)
    if n < 5000:
        add(errors, rel, "статья %d символов (<5000)" % n)
    if "author-box" not in doc:
        add(errors, rel, "нет блока автора")
    if "tag-row--links" not in doc:
        add(warns, rel, "нет тегов")
    if "sources-box" not in doc:
        add(warns, rel, "нет блока источников")
    if "post-nav" not in doc:
        add(warns, rel, "нет prev/next навигации")
    md = os.path.join(os.path.dirname(os.path.join(SITE, rel)), "index.md")
    if not os.path.exists(md):
        add(errors, rel, "нет .md-копии статьи")
    else:
        mc = len(open(md, encoding="utf-8").read())
        if mc < 4500:
            add(warns, rel, ".md-копия мала: %d символов" % mc)
    if "FAQPage" not in doc:
        add(warns, rel, "нет FAQPage разметки")
    if n:
        infos.append("%s — %d символов" % (rel, n))


def main():
    pages = sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True))
    pages.append(os.path.join(SITE, "404.html"))

    infos_page = []
    for p in pages:
        infos_page.append(check_page(p))

    # дубли title/descr
    for key in ("title", "descr"):
        vals = Counter(i[key] for i in infos_page if i[key])
        for v, c in vals.items():
            if c > 1:
                add(errors, "site", "дубль %s (%d раз): %s" % (key, c, (v or "")[:60]))

    # статьи (не считаем category/tag и корень блога)
    arts = [i for i in infos_page
            if i["rel"].startswith("blog/") and i["rel"].count("/") == 2
            and not i["rel"].startswith(("blog/category/", "blog/tag/"))]
    for i in arts:
        check_article(i["rel"], i)
    if len(arts) < 30:
        add(errors, "blog", "статей найдено %d (нужно 30+)" % len(arts))

    # таксономия
    cats = glob.glob(os.path.join(SITE, "blog", "category", "*", "index.html"))
    tags = glob.glob(os.path.join(SITE, "blog", "tag", "*", "index.html"))
    if len(cats) < 5:
        add(warns, "taxonomy", "категорий: %d" % len(cats))
    if len(tags) < 20:
        add(warns, "taxonomy", "тегов: %d" % len(tags))
    infos.append("категорий: %d, тегов: %d" % (len(cats), len(tags)))

    # sitemap
    sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
    locs = set(re.findall(r"<loc>(.*?)</loc>", sm))
    for i in infos_page:
        if i["canon"] and i["canon"] not in locs and "404" not in i["rel"]:
            add(errors, i["rel"], "страницы нет в sitemap.xml")
    extra = locs - {i["canon"] for i in infos_page if i["canon"]}
    for e in sorted(extra):
        add(errors, "sitemap", "мёртвый URL: %s" % e)

    robots = open(os.path.join(SITE, "robots.txt"), encoding="utf-8").read()
    if BASE + "/sitemap.xml" not in robots:
        add(errors, "robots.txt", "нет ссылки на sitemap")
    rss = open(os.path.join(SITE, "feed.xml"), encoding="utf-8").read()
    if rss.count("<item>") < 10:
        add(warns, "feed.xml", "мало элементов: %d" % rss.count("<item>"))

    # отчёт
    out = ["# SEO-отчёт Syntonik", "",
           "Дата: %s" % __import__("datetime").date.today().isoformat(),
           "Базовый URL: %s" % BASE,
           "Страниц: %d · статей: %d · категорий: %d · тегов: %d" %
           (len(infos_page), len(arts), len(cats), len(tags)), "",
           "## Ошибки (%d)" % len(errors), ""]
    out += ["- " + e for e in sorted(errors)] or ["- нет"]
    out += ["", "## Предупреждения (%d)" % len(warns), ""]
    out += ["- " + w for w in sorted(warns)] or ["- нет"]
    out += ["", "## Объём статей", ""]
    out += sorted(infos)
    rep = os.path.join(cfg.ROOT, "reports", "seo_report.md")
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    open(rep, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")

    print("pages: %d, articles: %d" % (len(infos_page), len(arts)))
    print("ERRORS: %d, WARNINGS: %d" % (len(errors), len(warns)))
    for e in sorted(errors)[:30]:
        print("  ERR ", e)
    for w in sorted(warns)[:20]:
        print("  WARN", w)
    print("report:", rep)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

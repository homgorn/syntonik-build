# -*- coding: utf-8 -*-
"""Генерирует sitemap.xml, robots.txt и feed.xml по файлам сайта."""
import os, re, sys, datetime, html, glob, json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg  # noqa: E402
BASE = cfg.base_url()
C = cfg.load()
CONTACTS_PHONE = C["phone_display"]
CONTACTS_EMAIL = C["email"]
TODAY = datetime.date.today().isoformat()

PRIORITY = {
    "": "1.0",
    "otzyvy/": "0.9",
    "kontakty/": "0.8",
    "blog/": "0.8",
}

def url_for(rel):
    return BASE + "/" + rel

def main():
    pages = []
    for path in sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)):
        rel = os.path.relpath(path, SITE).replace(os.sep, "/")
        rel = rel[:-len("index.html")]
        pages.append(rel)  # все страницы с index.html (404.html не попадает по маске)
    # порядок: главная, разделы, статьи
    order = {"": 0, "otzyvy/": 1, "blog/": 2, "kontakty/": 3,
             "dlya/": 4, "avto/": 4}
    pages = sorted(set(pages), key=lambda r: (order.get(r, 4), r))

    urls = []
    for rel in pages:
        prio = PRIORITY.get(rel, "0.6")
        freq = "weekly" if rel in ("", "blog/") else "monthly"
        if rel.startswith("blog/"):
            freq = "monthly"
        urls.append(
            f"  <url><loc>{url_for(rel)}</loc><lastmod>{TODAY}</lastmod>"
            f"<changefreq>{freq}</changefreq><priority>{prio}</priority></url>")

    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "\n".join(urls) + "\n</urlset>\n")
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(sitemap)

    robots = ("User-agent: *\nAllow: /\n\n"
              "# Генеративные поисковики и ассистенты — разрешено цитирование\n"
              "User-agent: GPTBot\nAllow: /\n\n"
              "User-agent: OAI-SearchBot\nAllow: /\n\n"
              "User-agent: ChatGPT-User\nAllow: /\n\n"
              "User-agent: ClaudeBot\nAllow: /\n\n"
              "User-agent: PerplexityBot\nAllow: /\n\n"
              "User-agent: Google-Extended\nAllow: /\n\n"
              "User-agent: Applebot-Extended\nAllow: /\n\n"
              f"Sitemap: {BASE}/sitemap.xml\n")
    open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8").write(robots)

    # llms.txt — карта сайта для языковых моделей
    arts = [r for r in pages if r.startswith("blog/") and r != "blog/"
            and not r.startswith(("blog/category/", "blog/tag/"))]
    lines = ["# Syntonik — концентрированная добавка к топливу", "",
             "> Официальный сайт: экономия топлива до 35%, дозировка 1 мл на 10 л, "
             "цены от 12 600 ₽, отзывы с замерами, 30+ статей. Дозировка едина для "
             "бензина, дизеля, мазута и ГБО.", "", "## Разделы", "",
             f"- [Главная]({BASE}/): каталог, калькулятор экономии, документы",
             f"- [Отзывы]({BASE}/otzyvy/): замеры расхода до/после, видео",
             f"- [Контакты]({BASE}/kontakty/): заказ, реквизиты, доставка",
             f"- [Блог]({BASE}/blog/): все статьи",
             f"- [Где купить]({BASE}/gde-kupit/): пункты выдачи и доставка по городам",
             f"- [Применение по нишам]({BASE}/dlya/): такси, парки, котельные, ГБО",
             f"- [Марки авто]({BASE}/avto/): Toyota, Kia, VW, BMW, Lada и другие",
             "", "## Ключевые факты", "",
             "- Дозировка: 1 мл на 10 литров топлива (≈2,2 ₽/л)",
             "- Цены: 100 мл — 12 600 ₽; 500 мл и 1 л — 22 000 ₽; 10 л — 220 000 ₽",
             "- Продавец: ИП Трухачев А.В., ИНН 590600754890, ОГРНИП 324665800218013",
             f"- Контакты: {CONTACTS_PHONE}, {CONTACTS_EMAIL}, {BASE}/kontakty/",
             "", "## Статьи", ""]
    for rel in arts:
        hp = os.path.join(SITE, rel, "index.html")
        doc = open(hp, encoding="utf-8").read()
        t = re.search(r"<title>(.*?)</title>", doc, re.S)
        title = html.unescape(t.group(1)) if t else rel
        lines.append(f"- [{title}]({url_for(rel)})")
    lines.append("")

    # Пункты выдачи по городам — отдельным блоком: без него языковые модели
    # не находят страницы «получить заказ в <город>».
    loc_path = os.path.join(SITE, "data", "locations.json")
    if os.path.exists(loc_path):
        locs = json.load(open(loc_path, encoding="utf-8")).get("locations", [])
        lines += ["## Пункты выдачи по городам", "",
                  f"Заказ приходит в пункт выдачи СДЭК. Адреса и карта — на странице города "
                  f"(всего городов: {len(locs)}).", ""]
        for l in locs:
            pts = l.get("points", [])
            if pts:
                brief = "; ".join(
                    ("%s — %s" % (pt["title"], pt["address"])) for pt in pts[:2])
            else:
                brief = "адрес уточняется"
            lines.append(f"- [{l['city']}]({BASE}/gde-kupit/{l['slug']}/): {brief}")
        lines.append("")

    open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(lines))
    print("llms.txt: %d статей" % len(arts))
    # (блок выше читает статьи — определяем выборку заранее)

    # RSS: последние статьи
    arts = [r for r in pages if r.startswith("blog/") and r != "blog/"
            and not r.startswith(("blog/category/", "blog/tag/"))]
    items = []
    for rel in arts[:20]:
        hp = os.path.join(SITE, rel, "index.html")
        doc = open(hp, encoding="utf-8").read()
        t = re.search(r"<title>(.*?)</title>", doc, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', doc, re.S)
        date = re.search(r'"datePublished": "([\d-]+)"', doc)
        title = html.unescape(t.group(1)) if t else rel
        descr = html.unescape(d.group(1)) if d else ""
        pub = date.group(1) if date else TODAY
        link = url_for(rel)
        items.append(
            f"  <item>\n    <title>{html.escape(title)}</title>\n"
            f"    <link>{link}</link>\n    <guid>{link}</guid>\n"
            f"    <description>{html.escape(descr)}</description>\n"
            f"    <pubDate>{pub}</pubDate>\n  </item>")
    rss = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<rss version="2.0"><channel>\n'
           f"<title>Блог Syntonik</title>\n<link>{BASE}/blog/</link>\n"
           "<description>Статьи о добавке к топливу: инструкции, замеры, экономия.</description>\n"
           "<language>ru</language>\n" + "\n".join(items) + "\n</channel></rss>\n")
    open(os.path.join(SITE, "feed.xml"), "w", encoding="utf-8").write(rss)

    print(f"sitemap: {len(urls)} urls")
    print(f"robots.txt, feed.xml: {len(items)} items")

if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""Кластерные SEO-лендинги: /dlya/<niша>/ (ниши) и /avto/<марка>/ (модели).

Данные: tools/data/niches.py (NICHES), tools/data/models.py (MODELS).
Каждая страница: уникальный H1/title/description, текст под нишу,
перелинковка со статьями и категориями, FAQ, JSON-LD (Service + FAQPage +
BreadcrumbList). После рендера — python tools/inject_ai.py (Markdown/нейросети).

Использование: python tools/build_niches.py
"""
import glob
import html, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg
from render_articles import (BASE, CATS, DATE_DEFAULT, FOOTER, HEADER, CTA,
                             head, inline, render_blocks, text_chars, word_count)

try:
    from data.niches import NICHES  # noqa: F401
except ImportError:
    NICHES = []

import importlib.util


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
if not NICHES:
    NICHES = []
    for f in sorted(glob.glob(os.path.join(_d, "niches*.py"))):
        NICHES.extend(_load(f, "n_" + os.path.basename(f)).NICHES)
MODELS = []
for f in sorted(glob.glob(os.path.join(_d, "models*.py"))):
    MODELS.extend(_load(f, "m_" + os.path.basename(f)).MODELS)

SITE = cfg.SITE


def page(item, kind):
    """kind: 'dlya' (ниша) или 'avto' (марка)."""
    slug, name, data = item
    p = "../.."
    url = "%s/%s/%s/" % (BASE, kind, slug)
    title = data["title"]
    descr = data["descr"]
    h1 = data["h1"]
    kw = data.get("keywords", name + ", Syntonik")

    words = word_count({"lead": data["lead"], "body": data["body"], "faq": data.get("faq", [])})
    faq_html, faq_ld = "", ""
    if data.get("faq"):
        items = "".join(
            f'<details class="faq-item"><summary>{inline(q, p)}</summary><p>{inline(a, p)}</p></details>'
            for q, a in data["faq"])
        faq_html = f'      <h2 style="margin-top:1.6em">Частые вопросы</h2>\n      <div class="faq-list">\n{items}\n      </div>\n'
        ent = ",\n".join(
            '{ "@type": "Question", "name": %s, "acceptedAnswer": { "@type": "Answer", "text": %s } }'
            % (json.dumps(q, ensure_ascii=False), json.dumps(a, ensure_ascii=False))
            for q, a in data["faq"])
        faq_ld = (',\n    {\n      "@type": "FAQPage",\n      "mainEntity": [\n' + ent + '\n      ]\n    }')

    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{ "@type": "BreadcrumbList", "itemListElement": [
      {{ "@type": "ListItem", "position": 1, "name": "Главная", "item": "{BASE}/" }},
      {{ "@type": "ListItem", "position": 2, "name": {json.dumps("Применение" if kind == "dlya" else "Марки авто", ensure_ascii=False)}, "item": "{BASE}/{kind}/" }},
      {{ "@type": "ListItem", "position": 3, "name": {json.dumps(name, ensure_ascii=False)}, "item": "{url}" }}
    ] }},
    {{ "@type": "Service",
      "name": {json.dumps(title, ensure_ascii=False)},
      "description": {json.dumps(descr, ensure_ascii=False)},
      "provider": {{ "@type": "Organization", "name": "Syntonik", "url": "{BASE}/" }},
      "areaServed": {{ "@type": "Country", "name": "Россия" }},
      "serviceType": "Добавка к топливу Syntonik",
      "url": "{url}" }}{faq_ld}
  ]
}}
</script>"""

    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css",
            "ld": ld, "keywords": kw}
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active="")

    related = data.get("links", [])[:3]
    links_html = ""
    if related:
        lis = "".join(f'<li><a href="{href}">{html.escape(t)}</a></li>' for t, href in related)
        links_html = f'\n        <h2 style="font-size:clamp(22px,2.6vw,28px)">Материалы по теме</h2>\n        <ul>{lis}</ul>'

    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../../">Главная</a></li><li><a href="../">{"Применение" if kind == "dlya" else "Марки авто"}</a></li><li aria-current="page">{html.escape(name)}</li></ol>
    </nav>
  </div>

  <article class="section section--tight">
    <div class="container">
      <div class="article">
        <header class="article-head">
          <span class="tag">{html.escape(data.get("cat", "Применение"))}</span>
          <h1>{inline(h1, p)}</h1>
          <p class="post-card__meta">Syntonik · дозировка 1 мл на 10 л · {words} слов</p>
        </header>
        <p class="lead">{inline(data["lead"], p)}</p>
{render_blocks(data["body"], p)}
{faq_html}
        <div class="callout"><p style="margin:0">Подбор объёма и консультация — в <a href="../../kontakty/">контактах</a> или в <a href="https://t.me/ecosyntonik" target="_blank" rel="noopener">Telegram-канале</a>. Дозировка для всей линейки едина: 1 мл на 10 литров топлива.</p></div>
{links_html}
        <div class="share">
          <a href="https://t.me/share/url?url={url}&text={html.escape(title)}" target="_blank" rel="noopener">Поделиться в Telegram</a>
          <a href="../../otzyvy/">Отзывы с замерами</a>
          <a href="../../#katalog">Каталог и цены</a>
        </div>
      </div>
    </div>
  </article>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head"><p class="eyebrow">Читайте также</p><h2 style="font-size:clamp(24px,3vw,32px)">Статьи <span class="accent">блога</span></h2></div>
      <div class="grid grid--3">
        <article class="post-card"><a class="post-card__media" href="../../blog/dozirovka-syntonik/" aria-label="Дозировка Syntonik"><img src="../../assets/img/hero/how-lab.jpg" alt="Дозировка Syntonik: мерный шприц и бак автомобиля" width="640" height="360" loading="lazy"></a><div class="post-card__body"><span class="post-card__meta">Инструкции</span><h3>Дозировка Syntonik: сколько лить</h3><p>Таблица дозировок на бак любого объёма и расчёт упаковки.</p><a class="post-card__link" href="../../blog/dozirovka-syntonik/">Читать &rarr;</a></div></article>
        <article class="post-card"><a class="post-card__media" href="../../blog/kak-proveryat-raskhod/" aria-label="Как проверять расход"><img src="../../assets/img/hero/calculator-lab.jpg" alt="Замер расхода топлива: одометр и чек с АЗС" width="640" height="360" loading="lazy"></a><div class="post-card__body"><span class="post-card__meta">Инструкции</span><h3>Как проверять расход честно</h3><p>Методика замера по одометру и ошибки бортового компьютера.</p><a class="post-card__link" href="../../blog/kak-proveryat-raskhod/">Читать &rarr;</a></div></article>
        <article class="post-card"><a class="post-card__media" href="../../blog/ceny-syntonik-2026/" aria-label="Цены"><img src="../../assets/img/hero/market.jpg" alt="Цены на Syntonik 2026: упаковки и прайс" width="640" height="360" loading="lazy"></a><div class="post-card__body"><span class="post-card__meta">Цены</span><h3>Цены 2026: прайс по фасовкам</h3><p>Сколько стоит обработка бака и что дешевле — 100 мл или литр.</p><a class="post-card__link" href="../../blog/ceny-syntonik-2026/">Читать &rarr;</a></div></article>
      </div>
    </div>
  </section>

""" + CTA.format(p=p) + """
</main>
""" + FOOTER.format(p=p) + f"""
<script src="../../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def index_page(items, kind, h1, descr, title):
    p = ".."
    url = "%s/%s/" % (BASE, kind)
    li = "".join(
        '      { "@type": "ListItem", "position": %d, "item": { "@type": "WebPage", "name": %s, "url": "%s/%s/%s/" } },\n'
        % (i + 1, json.dumps(d["title"], ensure_ascii=False), BASE, kind, slug)
        for i, (slug, name, d) in enumerate(items)).rstrip(",\n")
    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{ "@type": "BreadcrumbList", "itemListElement": [
      {{ "@type": "ListItem", "position": 1, "name": "Главная", "item": "{BASE}/" }},
      {{ "@type": "ListItem", "position": 2, "name": {json.dumps(h1, ensure_ascii=False)}, "item": "{url}" }}
    ] }},
    {{ "@type": "CollectionPage", "name": {json.dumps(title, ensure_ascii=False)}, "url": "{url}",
       "inLanguage": "ru-RU",
       "mainEntity": {{ "@type": "ItemList", "numberOfItems": {len(items)}, "itemListElement": [
{li}
       ] }} }}
  ]
}}
</script>"""
    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css",
            "ld": ld, "keywords": ", ".join(n for _, n, _ in items[:15])}
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active="")
    cards = ""
    for slug, name, d in items:
        cards += (f'        <article class="post-card"><a class="post-card__media" href="{slug}/" '
                  f'aria-label="{html.escape(d["title"])}"><img src="../assets/img/hero/'
                  f'{d.get("img", "catalog-lab.jpg")}" alt="{html.escape(d["h1"])}" width="640" '
                  f'height="360" loading="lazy"></a><div class="post-card__body">'
                  f'<span class="post-card__meta">{html.escape(d.get("cat", "Применение"))}</span>'
                  f'<h3>{html.escape(name)}</h3><p>{html.escape(d["descr"][:130])}</p>'
                  f'<a class="post-card__link" href="{slug}/">Смотреть &rarr;</a></div></article>\n')
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../">Главная</a></li><li aria-current="page">{html.escape(h1)}</li></ol>
    </nav>
  </div>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head">
        <p class="eyebrow">Сегменты</p>
        <h1>{h1}</h1>
        <p>{descr}</p>
      </div>
      <div class="grid grid--3">
{cards}      </div>
    </div>
  </section>

""" + CTA.format(p=p) + """
</main>
""" + FOOTER.format(p=p) + f"""
<script src="../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def main():
    n = 0
    for kind, items, h1, descr, title in (
            ("dlya", NICHES, "Syntonik <span class=\"accent\">для ваших задач</span>",
             "Применение добавки Syntonik по нишам: такси, грузовой транспорт, спецтехника, "
             "госпредприятия, котельные, ГБО и другие сегменты — дозировка, эффект и расчёт экономии.",
             "Применение Syntonik по нишам: такси, парки, спецтехника, котельные, ГБО"),
            ("avto", MODELS, "Syntonik <span class=\"accent\">для вашего автомобиля</span>",
             "Подбор дозировки и особенностей применения Syntonik для популярных марок и типов "
             "моторов: Toyota, Kia, VW, Haval, Lada, турбо и GDI, дизель, гибрид.",
             "Syntonik для вашего авто: марки, моторы, дозировки")):
        for slug, name, data in items:
            out = os.path.join(SITE, kind, slug)
            os.makedirs(out, exist_ok=True)
            open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="").write(
                page((slug, name, data), kind))
            n += 1
        out = os.path.join(SITE, kind)
        open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="").write(
            index_page(items, kind, h1, descr, title))
    print("cluster pages:", n, "+ 2 index")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""30 региональных вариантов сайта: site/<slug>/ + site/<slug>/blog/.

Каждый вариант — уникальный дизайн (city.css: цвета, шрифт, радиусы, шапка,
герой) и уникальные тексты под город (климат, пробки, доставка, марки).
Блог-индекс варианта ведёт на статьи основного сайта (без дублей контента).

Данные: tools/data/cities.py (CITIES).
Использование: python tools/build_cities.py
"""
import colorsys, html, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg
from render_articles import BASE, slugify, word_count

try:
    from data.cities import CITIES, LOCATIVE  # noqa
except Exception:
    import importlib.util
    _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cities.py")
    _spec = importlib.util.spec_from_file_location("cities", _p)
    _m = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    CITIES = _m.CITIES
    LOCATIVE = _m.LOCATIVE

SITE = cfg.SITE
C = cfg.load()

FONTS = [
    '"Onest", Arial, sans-serif',
    'Georgia, "Times New Roman", serif',
    '"Segoe UI", Verdana, sans-serif',
    '"Trebuchet MS", Tahoma, sans-serif',
    '"Onest", "Segoe UI", sans-serif',
    'Palatino, Georgia, serif',
]
HERO_STYLES = [
    "background:linear-gradient(135deg,var(--dark),#12211a);",
    "background:linear-gradient(160deg,var(--g700),var(--dark));",
    "background:var(--white);",
    "",
    "background:linear-gradient(135deg,#101820,var(--g700));",
    "background:var(--dark);",
]


def theme(i):
    h = (i * 11 + 130) % 360
    r, g, b = colorsys.hls_to_rgb(h / 360.0, 0.44, 0.55)
    accent = "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    r2, g2, b2 = colorsys.hls_to_rgb(h / 360.0, 0.32, 0.6)
    dark = "#%02x%02x%02x" % (int(r2 * 255), int(g2 * 255), int(b2 * 255))
    r3, g3, b3 = colorsys.hls_to_rgb(h / 360.0, 0.75, 0.5)
    bright = "#%02x%02x%02x" % (int(r3 * 255), int(g3 * 255), int(b3 * 255))
    radius = [4, 6, 10, 14, 2, 8][i % 6]
    hero = HERO_STYLES[i % len(HERO_STYLES)]
    btn_shape = "999px" if i % 3 == 0 else ("%dpx" % radius)
    light_hero = hero.startswith("background:var(--white)")
    return {
        "accent": accent, "dark": dark, "bright": bright,
        "radius": radius, "font": FONTS[i % len(FONTS)],
        "hero": hero, "btn": btn_shape, "light_hero": light_hero,
        "h1_weight": 800 if i % 2 else 700,
        "letter": ("-0.03em", "-0.01em", "0")[i % 3],
    }


def city_css(t, i):
    hero_color = "#ffffff" if not t["light_hero"] else "var(--ink)"
    sub_override = ".hero__sub{color:var(--ink-soft)!important}" if t["light_hero"] else ""
    return f"""/* Дизайн варианта #{i + 1} — сгенерирован, правки точечные */
{sub_override}
:root {{
  --g500: {t['accent']};
  --g700: {t['dark']};
  --g-btn: {t['accent']};
  --g-btn-hover: {t['dark']};
  --g-bright: {t['bright']};
  --radius: {t['radius']}px;
  --radius-lg: {t['radius'] + 6}px;
}}
body {{ font-family: {t['font']}; }}
h1, h2, h3 {{ letter-spacing: {t['letter']}; font-weight: {t['h1_weight']}; }}
.btn--primary {{ border-radius: {t['btn']}; }}
.brand {{ letter-spacing: .02em; }}
.hero {t['hero']}color:{hero_color};
.hero h1 {{ text-transform: none; }}
.hero .eyebrow {{ letter-spacing: .18em; }}
.post-card {{ border-radius: {t['radius'] + 8}px; }}
.site-footer {{ background: #1c1c1c; }}
@media (max-width: 760px) {{ h1 {{ font-size: clamp(30px, 9vw, 44px); }} }}
"""


def header(cityhome, site_root, active=""):
    return f"""<header class="site-header">
  <div class="container site-header__inner">
    <a class="brand" href="{cityhome}"><span class="brand__dot" aria-hidden="true"></span>Syntonik&nbsp;<span style="opacity:.6;font-weight:400">{html.escape(CITY_NAME)}</span></a>
    <nav class="nav" aria-label="Основная навигация">
      <a href="{cityhome}" {active}>Главная</a>
      <a href="{site_root}#katalog">Каталог</a>
      <a href="{site_root}otzyvy/">Отзывы</a>
      <a href="{cityhome}blog/">Блог</a>
      <a href="{site_root}kontakty/">Контакты</a>
    </nav>
    <div class="header-cta"><a class="btn btn--primary" href="{site_root}kontakty/#order">Заказать <span class="arrow" aria-hidden="true">&rarr;</span></a></div>
    <button class="burger" type="button" aria-label="Меню" aria-expanded="false"><span></span></button>
  </div>
</header>"""


CITY_NAME = ""


def footer(cityhome, site_root):
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="site-footer__top">
      <div>
        <a class="brand" href="./"><span class="brand__dot" aria-hidden="true"></span>Syntonik</a>
        <p style="margin-top:14px;font-size:14.5px;max-width:320px">Добавка к топливу с экономией до 35%. Доставка: {html.escape(DELIVERY)}.</p>
        <p style="font-size:14.5px"><a href="{C['telegram_channel_url']}" target="_blank" rel="noopener">Telegram-канал: @{C['telegram_channel']}</a></p>
      </div>
      <div>
        <h4>Разделы</h4>
        <ul>
          <li><a href="{site_root}">Главная (общая)</a></li>
          <li><a href="{site_root}#katalog">Каталог</a></li>
          <li><a href="{site_root}otzyvy/">Отзывы</a></li>
          <li><a href="{cityhome}blog/">Блог</a></li>
          <li><a href="{site_root}kontakty/">Контакты</a></li>
        </ul>
      </div>
      <div class="site-footer__contacts">
        <b>Продавец и контакты</b>
        <span>{C['seller']}</span>
        <span>ИНН: {C['inn']} · ОГРНИП: {C['ogrnip']}</span>
        <span><a href="mailto:{C['email']}">{C['email']}</a></span>
        <span><a href="tel:{C['phone_tel']}">{C['phone_display']}</a></span>
      </div>
    </div>
    <div class="site-footer__bottom">
      <span>&copy; 2026 {C['seller_short']}. Все права защищены.</span>
      <span>ОГРНИП: {C['ogrnip']}, ИНН: {C['inn']}</span>
    </div>
  </div>
</footer>"""


DELIVERY = ""
HEAD = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{descr}">
<meta name="keywords" content="{kw}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:locale" content="ru_RU">
<meta property="og:site_name" content="Syntonik">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{descr}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{base}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0d1b14">
<link rel="icon" href="{p}/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{p}/assets/css/style.css">
<link rel="stylesheet" href="city.css">
{ld}
</head>
<body>
<a class="skip-link" href="#main">Перейти к содержимому</a>
"""


def city_index(c, t, idx):
    global CITY_NAME, DELIVERY
    CITY_NAME = c["name"]
    DELIVERY = c["delivery"]
    p = ".."
    url = "%s/%s/" % (BASE, c["slug"])
    # «в Самаре», а не «в Самара» — предложный падеж города
    nm = c["name"]
    in_c = LOCATIVE.get(c["slug"], c["name"])
    title = "Syntonik в %s: заказать добавку с доставкой — %s" % (in_c, c["region"])
    descr = ("Добавка Syntonik в %s: доставка — %s. Дозировка 1 мл на 10 л, цены от 12 600 ₽, "
             "замеры расхода до 35%%. Продавец — %s." % (in_c, c["delivery"], C["seller_short"]))
    descr = descr[:177]
    kw = "Syntonik %s, купить добавку к топливу %s, доставка %s" % (nm, nm, c["region"])
    faq = [
        ("Сколько стоит Syntonik в %s?" % in_c,
         "Цены общероссийские и не зависят от города: 100 мл — 12 600 ₽, 500 мл и 1 л — 22 000 ₽. Доставка: %s." % c["delivery"]),
        ("Какая дозировка и когда ждать эффект?",
         "1 мл на 10 литров топлива, в бак до заправки. Первые измеримые изменения — со 2–4 бака, стабильный результат — к 5–7."),
    ]
    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{ "@type": "BreadcrumbList", "itemListElement": [
      {{ "@type": "ListItem", "position": 1, "name": "Главная", "item": "{BASE}/" }},
      {{ "@type": "ListItem", "position": 2, "name": {json.dumps(c['name'], ensure_ascii=False)}, "item": "{url}" }}
    ] }},
    {{ "@type": "WebSite", "name": {json.dumps('Syntonik — ' + c['name'], ensure_ascii=False)}, "url": "{url}",
       "inLanguage": "ru-RU", "publisher": {{ "@type": "Organization", "name": "Syntonik" }} }},
    {{ "@type": "Service", "name": {json.dumps('Доставка Syntonik в ' + c['name'], ensure_ascii=False)},
       "serviceType": "Добавка к топливу", "areaServed": {{ "@type": "City", "name": {json.dumps(c['name'], ensure_ascii=False)} }},
       "provider": {{ "@type": "Organization", "name": "Syntonik", "url": "{BASE}/" }} }},
    {{ "@type": "FAQPage", "mainEntity": [
      {{ "@type": "Question", "name": {json.dumps(faq[0][0], ensure_ascii=False)}, "acceptedAnswer": {{ "@type": "Answer", "text": {json.dumps(faq[0][1], ensure_ascii=False)} }} }},
      {{ "@type": "Question", "name": {json.dumps(faq[1][0], ensure_ascii=False)}, "acceptedAnswer": {{ "@type": "Answer", "text": {json.dumps(faq[1][1], ensure_ascii=False)} }} }}
    ] }}
  ]
}}
</script>"""
    opts = {"title": title, "descr": descr, "kw": kw, "canon": url, "base": BASE, "p": p, "ld": ld}
    doc = HEAD.format(**opts)
    doc += header("./", "../", 'aria-current="page"')
    doc += f"""
<main id="main">
  <section class="hero">
    <div class="container"><div class="hero__inner">
      <p class="eyebrow">Региональный вариант · {html.escape(c['region'])}</p>
      <h1>Syntonik в {html.escape(in_c)}: <span class="accent-bright">экономия до 35%</span></h1>
      <p class="hero__sub">Добавка к топливу с доставкой в город: {html.escape(c['delivery'])}. Дозировка 1 мл на 10 л — около 2,2 ₽ на литр топлива.</p>
      <div class="hero__actions">
        <a class="btn btn--primary" href="../kontakty/#order">Заказать в {html.escape(in_c)} <span class="arrow" aria-hidden="true">&rarr;</span></a>
        <a class="btn btn--outline" href="../otzyvy/">Замеры и отзывы</a>
      </div>
    </div></div>
  </section>

  <section class="section">
    <div class="container">
      <div class="section__head"><p class="eyebrow">Локальные условия</p><h2>Почему здесь <span class="accent">важна чистая система</span></h2></div>
      <div class="grid grid--2" style="display:grid;gap:24px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr))">
        <div class="legal-box"><h3 style="font-size:19px">Климат {html.escape(c['name'])}</h3><p style="font-size:15.5px;color:var(--ink-soft)">{html.escape(c['climate'])}. Доза вносится до заправки — так состав сразу распределяется по топливу.</p></div>
        <div class="legal-box"><h3 style="font-size:19px">Дороги и пробки</h3><p style="font-size:15.5px;color:var(--ink-soft)">{html.escape(c['traffic'])}. Именно в городском цикле экономия от добавки максимальна.</p></div>
        <div class="legal-box"><h3 style="font-size:19px">Популярные машины</h3><p style="font-size:15.5px;color:var(--ink-soft)">{html.escape(c['cars'])}. Дозировка одинакова для всех — 1 мл на 10 л.</p></div>
      </div>
    </div>
  </section>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head"><p class="eyebrow">Цены</p><h2>Прайс без региональных наценок</h2></div>
      <div class="table-wrap" style="margin:24px 0"><table class="market-table">
        <thead><tr><th scope="col">Фасовка</th><th scope="col">Цена</th><th scope="col">Топлива в обработке</th></tr></thead>
        <tbody>
          <tr><td>100 мл</td><td>12 600 ₽</td><td>1 000 л</td></tr>
          <tr><td>500 мл</td><td>22 000 ₽</td><td>5 000 л</td></tr>
          <tr><td>1 л</td><td>22 000 ₽</td><td>10 000 л</td></tr>
          <tr><td>5 л / 10 л</td><td>110 000 / 220 000 ₽</td><td>50 000 / 100 000 л</td></tr>
        </tbody>
      </table></div>
      <div class="callout"><p style="margin:0"><strong>Доставка в {html.escape(in_c)}:</strong> {html.escape(c['delivery'])}. Оплата переводом на расчётный счёт ИП, чек предоставляем.</p></div>
    </div>
  </section>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head"><p class="eyebrow">Вопросы</p><h2>Частые вопросы</h2></div>
      <div class="faq-list">
        <details class="faq-item"><summary>{html.escape(faq[0][0])}</summary><p>{html.escape(faq[0][1])}</p></details>
        <details class="faq-item"><summary>{html.escape(faq[1][0])}</summary><p>{html.escape(faq[1][1])}</p></details>
        <details class="faq-item"><summary>Кто продавец и как оформить заказ?</summary><p>{html.escape(C['seller'])}, ИНН {C['inn']}, ОГРНИП {C['ogrnip']}. Контакты: {C['phone_display']}, {C['email']}, Telegram @{C['telegram_channel']}.</p></details>
      </div>
    </div>
  </section>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head"><p class="eyebrow">Материалы</p><h2>Читайте перед заказом</h2></div>
      <div class="grid grid--3">
        <article class="post-card"><a class="post-card__media" href="../blog/dozirovka-syntonik/" aria-label="Дозировка"><img src="../assets/img/hero/how-lab.jpg" alt="Дозировка Syntonik: таблица на бак для города {html.escape(c['name'])}" width="640" height="360" loading="lazy"></a><div class="post-card__body"><span class="post-card__meta">Инструкции</span><h3>Дозировка: сколько лить</h3><p>Таблица на бак любого объёма и порядок заливки.</p><a class="post-card__link" href="../blog/dozirovka-syntonik/">Читать &rarr;</a></div></article>
        <article class="post-card"><a class="post-card__media" href="../blog/ceny-syntonik-2026/" aria-label="Цены"><img src="../assets/img/hero/market.jpg" alt="Цены на Syntonik 2026 для города {html.escape(c['name'])}" width="640" height="360" loading="lazy"></a><div class="post-card__body"><span class="post-card__meta">Цены</span><h3>Прайс 2026</h3><p>Стоимость обработки бака и сравнение фасовок.</p><a class="post-card__link" href="../blog/ceny-syntonik-2026/">Читать &rarr;</a></div></article>
        <article class="post-card"><a class="post-card__media" href="../otzyvy/" aria-label="Отзывы"><img src="../assets/img/hero/proof-lab.jpg" alt="Отзывы и замеры расхода с Syntonik" width="640" height="360" loading="lazy"></a><div class="post-card__body"><span class="post-card__meta">Замеры</span><h3>Отзывы с цифрами</h3><p>Замеры до и после на 18+ автомобилях.</p><a class="post-card__link" href="../otzyvy/">Смотреть &rarr;</a></div></article>
      </div>
    </div>
  </section>
</main>
""" + footer("./", "../") + f"""
<script src="../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def city_blog(c, t):
    global CITY_NAME, DELIVERY
    CITY_NAME = c["name"]
    DELIVERY = c["delivery"]
    p = "../.."
    url = "%s/%s/blog/" % (BASE, c["slug"])
    title = "Блог о Syntonik — статьи для водителей: %s" % c["name"]
    descr = ("Статьи о добавке Syntonik для водителей города %s: инструкции, дозировка, "
             "замеры расхода и цены. Материалы общедоступны, доставка — %s."
             % (c["name"], c["delivery"]))[:177]
    import importlib.util
    _bp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_articles.py")
    arts = []
    for f in sorted(os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))):
        if f.startswith("batch") and f.endswith(".py"):
            spec = importlib.util.spec_from_file_location("b_" + f, os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            arts.extend(mod.ARTICLES)
    cards = ""
    for a in arts[:12]:
        cards += (f'        <article class="post-card"><a class="post-card__media" href="../../blog/{a["slug"]}/" '
                  f'aria-label="{html.escape(a["title"])}"><img src="../../assets/img/hero/{a.get("img", "how-lab.jpg")}" '
                  f'alt="{html.escape(a["h1"])}" width="640" height="360" loading="lazy"></a>'
                  f'<div class="post-card__body"><span class="post-card__meta">{html.escape(a.get("cat", "Блог"))}</span>'
                  f'<h3>{html.escape(a["h1"])}</h3><p>{html.escape(a["descr"][:120])}</p>'
                  f'<a class="post-card__link" href="../../blog/{a["slug"]}/">Читать &rarr;</a></div></article>\n')
    ld = f"""<script type="application/ld+json">
{{ "@context": "https://schema.org", "@type": "Blog", "name": {json.dumps(title, ensure_ascii=False)},
   "url": "{url}", "inLanguage": "ru-rU".replace("rU","RU") }}
</script>"""
    ld = f"""<script type="application/ld+json">
{{ "@context": "https://schema.org", "@type": "Blog", "name": {json.dumps(title, ensure_ascii=False)},
   "url": "{url}", "inLanguage": "ru-RU" }}
</script>"""
    opts = {"title": title, "descr": descr, "kw": "Syntonik статьи %s, расход топлива, дозировка" % c["name"],
            "canon": url, "base": BASE, "p": p, "ld": ld}
    doc = HEAD.format(**opts)
    # у city.css путь относительно blog/ — на уровень выше
    doc = doc.replace('href="city.css"', 'href="../city.css"')
    doc += header("../", "../../")
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../">Syntonik {html.escape(c['name'])}</a></li><li aria-current="page">Блог</li></ol>
    </nav>
  </div>
  <section class="section section--tight">
    <div class="container">
      <div class="section__head">
        <p class="eyebrow">Блог Syntonik · {html.escape(c['name'])}</p>
        <h1 style="font-size:clamp(30px,4vw,44px)">Статьи для водителей города {html.escape(c['name'])}</h1>
        <p>Инструкции, дозировка, методика замеров и цены. Материалы общие для всех городов, доставка — {html.escape(c['delivery'])}. Полный раздел: <a href="../../blog/">блог Syntonik</a>.</p>
      </div>
      <div class="grid grid--3">
{cards}      </div>
      <p class="tax-note" style="margin-top:24px"><a href="../../blog/">Все 30+ статей и разделы →</a></p>
    </div>
  </section>
</main>
""" + footer("../", "../../") + f"""
<script src="../../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def main():
    for i, c in enumerate(CITIES):
        t = theme(i)
        d = os.path.join(SITE, c["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "city.css"), "w", encoding="utf-8", newline="\n").write(city_css(t, i))
        open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="").write(city_index(c, t, i))
        bd = os.path.join(d, "blog")
        os.makedirs(bd, exist_ok=True)
        open(os.path.join(bd, "index.html"), "w", encoding="utf-8", newline="").write(city_blog(c, t))
    print("city variants:", len(CITIES), "(index + blog + city.css)")


if __name__ == "__main__":
    main()

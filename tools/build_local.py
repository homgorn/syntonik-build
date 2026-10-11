# -*- coding: utf-8 -*-
"""Локальный SEO: генерирует /gde-kupit/ (индекс) и /gde-kupit/<город>/.

Данные: site/data/locations.json (собирается из research/pickup-points.json
скриптом tools/build_locations.py — адреса НЕ выдумываются, все проверяемы
по ссылке 'osm' на объект в OpenStreetMap).

Что делает страница города:
  * до 2 подтверждённых пунктов выдачи: адрес, район, почтовый индекс,
    карта OpenStreetMap (iframe, без API-ключей), ссылка на объект OSM;
  * честная оговорка, что сеть ПВЗ меняется и точку подтверждаем при заказе;
  * JSON-LD: BreadcrumbList + FAQPage (без приписывания чужого ПВЗ
    как нашей точки — это вводит в заблуждение);
  * перелинковка со статьями и разделами сайта.

Пересборка:  python tools/build_local.py
"""
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg
from render_articles import BASE, FOOTER, HEADER, CTA, head

try:
    from data.cities import loc as locative
except Exception:
    import importlib.util
    _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cities.py")
    _s = importlib.util.spec_from_file_location("cities", _p)
    _m = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(_m)
    locative = _m.loc

SITE = cfg.SITE
CONTACTS = cfg.load()
LOC_PATH = os.path.join(SITE, "data", "locations.json")

CARRIER_NOTE = {
    "СДЭК": "Пункт выдачи СДЭК — здесь забираете посылку с нашим заказом.",
    "КИТ": "Терминал ТК КИТ — отгрузка грузовыми терминалами, отправка по России и СНГ.",
}


def osm_embed(lat, lon, d=0.008):
    lat, lon = float(lat), float(lon)
    return ("https://www.openstreetmap.org/export/embed.html?bbox=%.4f,%.4f,%.4f,%.4f"
            "&layer=mapnik&marker=%s,%s" % (lon - d, lat - d, lon + d, lat + d, lat, lon))


def point_block(p, idx, city):
    """Карточка одного пункта выдачи."""
    e = html.escape
    num = "номер дома в открытых картах не указан — уточним при оформлении" \
        if p.get("house_missing") else ""
    postal = (" <span style=\"color:var(--n600)\">%s</span>" % e(p["postal"])) if p.get("postal") else ""
    return f"""
        <article class="pickup-card">
          <div class="pickup-card__head">
            <span class="pickup-card__num">{idx}</span>
            <div>
              <h3 style="font-size:19px;margin:0">{e(p['title'])}</h3>
              <p style="margin:4px 0 0;font-size:13.5px;color:var(--n600)">{e(CARRIER_NOTE.get(p['brand'], ''))}</p>
            </div>
          </div>
          <p class="pickup-card__addr"><b>{e(p['address'])}</b>, {e(city)}{postal}</p>
          {('<p class="pickup-card__note">' + e(num) + '</p>') if num else ''}
          <div class="pickup-card__map">
            <iframe src="{osm_embed(p['lat'], p['lon'])}" style="width:100%;height:240px;border:0;display:block"
                    loading="lazy" title="{e(p['title'])} — {e(city)}, {e(p['address'])}"></iframe>
          </div>
          <p class="pickup-card__foot">
            <a href="{e(p['osm'], quote=True)}" target="_blank" rel="noopener">Точка на OpenStreetMap</a>
            <span>координаты {p['lat']}, {p['lon']}</span>
          </p>
        </article>"""


def city_page(loc):
    p = "../.."
    url = "%s/gde-kupit/%s/" % (BASE, loc["slug"])
    city = loc["city"]
    points = loc.get("points", [])
    first = points[0] if points else None
    # «в Самаре» — правильный падеж вместо «в Самара»
    in_city = locative(loc["slug"])

    title = "Syntonik в %s: пункт выдачи СДЭК, адрес и доставка" % in_city
    addr_txt = first["address"] if first else "уточняется"
    descr = ("Купить Syntonik в %s: пункт выдачи СДЭК, %s. Доставка %s. "
             "Телефон %s, почта %s."
             % (in_city, addr_txt, loc.get("delivery", "1–3 дня"),
                CONTACTS["phone_display"], CONTACTS["email"]))
    descr = descr[:175]

    faq = [
        ("Где забрать заказ Syntonik в %s?" % in_city,
         ("%s — %s, %s." % (first["title"], first["address"], city)) if first
         else "Адрес пункта выдачи уточняется при оформлении заказа."),
        ("Как быстро доставляете в %s?" % in_city,
         loc.get("delivery", "1–3 дня") + ". Отправляем в день оплаты при подтверждении до 16:00."),
        ("Можно ли выбрать другой пункт выдачи?",
         "Да. Адреса ниже — ближайшие к центру. Точный пункт выбираем при оформлении "
         "и подтверждаем в сообщении, а также вы можете выбрать любой ПВЗ СДЭК в городе."),
        ("Сколько стоит доставка?",
         "Стоимость зависит от города и рассчитывается по тарифам СДЭК. Точную сумму "
         "называем при оформлении заказа в Telegram или по телефону."),
        ("Кто продавец Syntonik?",
         "%s, ИНН %s, тел. %s, %s" % (CONTACTS["seller"], CONTACTS["inn"],
                                      CONTACTS["phone_display"], CONTACTS["email"])),
    ]

    faq_ld = json.dumps(
        [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
         for q, a in faq], ensure_ascii=False, indent=6)

    ld = """<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    { "@type": "BreadcrumbList", "itemListElement": [
      { "@type": "ListItem", "position": 1, "name": "Главная", "item": "%(base)s/" },
      { "@type": "ListItem", "position": 2, "name": "Где купить", "item": "%(base)s/gde-kupit/" },
      { "@type": "ListItem", "position": 3, "name": %(city)s, "item": "%(url)s" }
    ] },
    { "@type": "WebPage",
      "name": %(title)s,
      "url": "%(url)s",
      "description": %(descr)s,
      "inLanguage": "ru-RU",
      "about": { "@type": "Product", "name": "Syntonik", "brand": { "@type": "Brand", "name": "Syntonik" } }
    },
    { "@type": "FAQPage", "mainEntity": %(faq)s },
    { "@type": "Organization",
      "name": %(seller)s,
      "url": "%(base)s/",
      "email": %(email)s,
      "telephone": %(phone)s,
      "taxID": %(inn)s,
      "areaServed": { "@type": "City", "name": %(city)s }
    }
  ]
}
</script>""" % {
        "base": BASE, "url": url, "city": json.dumps(city, ensure_ascii=False),
        "title": json.dumps(title, ensure_ascii=False),
        "descr": json.dumps(descr, ensure_ascii=False),
        "faq": faq_ld,
        "seller": json.dumps(CONTACTS["seller"], ensure_ascii=False),
        "email": json.dumps(CONTACTS["email"], ensure_ascii=False),
        "phone": json.dumps(CONTACTS["phone_display"], ensure_ascii=False),
        "inn": json.dumps(CONTACTS["inn"], ensure_ascii=False),
    }

    points_html = "\n".join(point_block(pt, i + 1, city) for i, pt in enumerate(points))
    if not points:
        points_html = ('<div class="callout"><p style="margin:0">В этом городе мы пока не нашли '
                       'подтверждённый пункт выдачи. Напишите нам — подберём ближайший вариант '
                       'или отправим курьером.</p></div>')

    faq_html = "\n".join(
        '        <details class="faq-item"><summary>%s</summary><p>%s</p></details>'
        % (html.escape(q), html.escape(a)) for q, a in faq)

    carriers = ", ".join(html.escape(c) for c in loc.get("carriers", []))
    kw = ("Syntonik %s, пункт выдачи СДЭК %s, купить добавку %s, доставка %s, адрес СДЭК"
          % (city, city, city, city))
    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css",
            "ld": ld, "keywords": kw}
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active="")
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../../">Главная</a></li><li><a href="../">Где купить</a></li><li aria-current="page">{html.escape(city)}</li></ol>
    </nav>
  </div>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head">
        <p class="eyebrow">Пункт выдачи · {html.escape(loc.get('region', ''))}</p>
        <h1 style="font-size:clamp(30px,4.4vw,48px)">Syntonik в {html.escape(in_city)}: <span class="accent">пункт выдачи и доставка</span></h1>
        <p>Заказываете добавку в {html.escape(in_city)}? Заказ приходит в пункт выдачи СДЭК — забираете в удобное время и получаете инструкцию по дозировке. Точку выбираем ближайшей к центру и подтверждаем при оформлении.</p>
      </div>

      <div class="pickup-list">
{points_html}
      </div>

      <div class="callout" style="margin-top:28px">
        <p style="margin:0"><b>Как получить заказ:</b> напишите в Telegram или на почту — подберём объём под ваш пробег, выставим счёт на ИП, отправим в выбранный пункт выдачи и пришлём трек-номер. Оплата переводом на расчётный счёт ИП, чек предоставляем.</p>
      </div>

      <p style="font-size:13.5px;color:var(--n600);margin:18px 0 0">
        Сеть пунктов выдачи меняется: СДЭК открывает и закрывает точки. Адреса на странице — актуальные на {html.escape(loc.get('_verified', '2026-10-10'))};
        проверить свой пункт можно в <a href="https://www.cdek.ru/ru/offices/map/" target="_blank" rel="noopener">официальном списке ПВЗ СДЭК</a>.
        Доставка в этом городе: {html.escape(loc.get('delivery', '1–3 дня'))}. Перевозчики: {carriers}.
      </p>

      <h2 style="font-size:clamp(22px,2.6vw,28px);margin-top:34px">Как заказать в {html.escape(in_city)}</h2>
      <ol>
        <li>Напишите в Telegram или на почту — подберём объём под ваш пробег;</li>
        <li>Оплата переводом на расчётный счёт ИП, чек предоставляем;</li>
        <li>Отправляем в пункт выдачи, присылаем трек-номер, срок — {html.escape(loc.get('delivery', '1–3 дня'))};</li>
        <li>Забираете, получаете инструкцию: дозировка 1 мл на 10 литров топлива.</li>
      </ol>

      <h2 style="font-size:clamp(22px,2.6vw,28px)">Частые вопросы</h2>
      <div class="faq">
{faq_html}
      </div>

      <h2 style="font-size:clamp(22px,2.6vw,28px)">Материалы перед покупкой</h2>
      <ul>
        <li><a href="../../blog/ceny-syntonik-2026/">Цены 2026: прайс по фасовкам</a></li>
        <li><a href="../../blog/kak-vybrat-obem-syntonik/">Как выбрать объём упаковки</a></li>
        <li><a href="../../blog/dozirovka-syntonik/">Дозировка и таблица на бак</a></li>
        <li><a href="../../blog/kak-proveryat-raskhod/">Как проверять расход топлива</a></li>
        <li><a href="../../otzyvy/">Отзывы и замеры расхода</a></li>
      </ul>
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


def index_page(locs):
    p = ".."
    url = "%s/gde-kupit/" % BASE
    li = "".join(
        '      { "@type": "ListItem", "position": %d, "item": { "@type": "WebPage", "name": %s, "url": "%s" } },\n'
        % (i + 1, json.dumps("Пункт выдачи Syntonik — " + l["city"], ensure_ascii=False),
           "%s/gde-kupit/%s/" % (BASE, l["slug"]))
        for i, l in enumerate(locs)).rstrip(",\n")
    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{ "@type": "BreadcrumbList", "itemListElement": [
      {{ "@type": "ListItem", "position": 1, "name": "Главная", "item": "{BASE}/" }},
      {{ "@type": "ListItem", "position": 2, "name": "Где купить", "item": "{url}" }}
    ] }},
    {{ "@type": "CollectionPage",
      "name": "Пункты выдачи Syntonik: города, адреса СДЭК и доставка",
      "url": "{url}",
      "inLanguage": "ru-RU",
      "mainEntity": {{ "@type": "ItemList", "numberOfItems": {len(locs)}, "itemListElement": [
{li}
      ] }} }}
  ]
}}
</script>"""
    title = "Пункты выдачи Syntonik: адреса СДЭК в %d городах" % len(locs)
    descr = ("Купить Syntonik с доставкой: %d городов, адреса пунктов выдачи СДЭК, "
             "карта и сроки. Заказ и консультация: %s, %s."
             % (len(locs), CONTACTS["phone_display"], CONTACTS["email"]))
    descr = descr[:175]
    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css",
            "ld": ld, "keywords": "пункт выдачи Syntonik, адрес СДЭК, где купить Syntonik, доставка"}
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active="")
    cards = ""
    for l in locs:
        pts = l.get("points", [])
        if pts:
            first = pts[0]
            sub = "%s — %s" % (first["title"], first["address"])
        else:
            sub = "Адрес уточняется"
        n = len(pts)
        cards += f"""        <article class="post-card">
          <a class="post-card__media" href="{l['slug']}/" aria-label="Пункт выдачи Syntonik в {html.escape(l['city'])}"><img src="../assets/img/hero/market.jpg" alt="Пункт выдачи Syntonik в городе {html.escape(l['city'])}" width="640" height="360" loading="lazy"></a>
          <div class="post-card__body"><span class="post-card__meta">{html.escape(l.get('region', ''))}</span><h3>Syntonik в {html.escape(l['city'])}</h3><p>{html.escape(sub)} · {n} {html.escape(_plural(n, 'адрес', 'адреса', 'адресов'))} · {html.escape(l.get('delivery', ''))}</p><a class="post-card__link" href="{l['slug']}/">Адрес и карта &rarr;</a></div>
        </article>
"""
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../">Главная</a></li><li aria-current="page">Пункты выдачи</li></ol>
    </nav>
  </div>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head">
        <p class="eyebrow">Локальная выдача</p>
        <h1>Пункты выдачи <span class="accent">Syntonik</span></h1>
        <p>Заказ приходит в пункт выдачи СДЭК — забираете в удобное время. На странице города: адреса, карта OpenStreetMap, сроки доставки и контакты. Нужного города нет? Напишите — отправим в ближайший доступный город или курьером.</p>
      </div>
      <div class="grid grid--3">
{cards}      </div>
      <div class="callout" style="margin-top:30px"><p style="margin:0">Дополнительно отправляем транспортной компанией КИТ и Почтой России. Заказ и консультация: <a href="../kontakty/">контакты и реквизиты</a> · Telegram <a href="{CONTACTS['telegram_channel_url']}" target="_blank" rel="noopener">@{CONTACTS['telegram_channel']}</a> · тел. <a href="tel:{CONTACTS['phone_tel']}">{html.escape(CONTACTS['phone_display'])}</a></p></div>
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


def _plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def main():
    data = json.load(open(LOC_PATH, encoding="utf-8"))
    locs = data.get("locations", [])
    if not locs:
        print("нет точек в", LOC_PATH)
        return
    out = os.path.join(SITE, "gde-kupit")
    os.makedirs(out, exist_ok=True)
    for l in locs:
        d = os.path.join(out, l["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="").write(city_page(l))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="").write(index_page(locs))
    print("local pages:", len(locs), "+ index")


if __name__ == "__main__":
    main()
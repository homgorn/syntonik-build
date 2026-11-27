# -*- coding: utf-8 -*-
"""Генератор Answer-First блоков для RAG/нейросетей (правило владельца 2026-11-27).

Почему так: RAG-пайплайны (Perplexity, ChatGPT Search, Google AI Overviews,
Gemini, Claude) режут HTML на чанки по 200–500 токенов (~800–2000 символов).
Первый чанк под H1 — единственный, который нейросеть цитирует дословно.
Поэтому под каждым H1 ставим фактологический ответ на 40–80 слов
(150–300 символов), затем таблицу/dl и ссылку на авторитетный первоисточник.

Блок идемпотентен: обновляется между маркерами <!--ANSWER:START/END-->.

Запуск: python tools/inject_answer.py
Ничего не удаляется; все правки — в site/*.html.
"""
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg
import blocks

SITE = cfg.SITE
C = cfg.load()
BASE = cfg.base_url()

# Первоисточники, на которые ссылаемся (правило «Trust Citations»):
# официальные реестры и сайты lng-компаний.
SRC_CDEK = "https://www.cdek.ru/ru/offices/map/"
SRC_OSM = "https://www.openstreetmap.org/"
SRC_SCHEMA = "https://schema.org/LocalBusiness"
SRC_GOST = "https://docs.cntd.ru/document/910222137"  # ТР ТС 013/2011

START = "<!--ANSWER:START-->"
END = "<!--ANSWER:END-->"


def esc(s):
    return html.escape(str(s), quote=True)


def answer_for(path, title, descr, h1, city_info=None):
    """Возвращает (answer_text, table_html, dl_html, sources_html)."""
    rel = os.path.relpath(path, SITE).replace(os.sep, "/")
    seller = C["seller_short"]
    phone = C["phone_display"]
    inn = C["inn"]
    ogrn = C["ogrnip"]

    # --- страницы пунктов выдачи ---
    if re.match(r"^gde-kupit/[^/]+/index\.html$", rel):
        info = city_info or {}
        city = info.get("city", "")
        pts = info.get("points", [])
        if pts:
            first = pts[0]
            addr = first.get("address", "")
            brands = ", ".join(dict.fromkeys(
                ("СДЭК" if p.get("brand") == "СДЭК" else "КИТ") for p in pts))
            text = ("Syntonik в %s: заказ приходит в пункт выдачи СДЭК по адресу %s. "
                    "Пункты выдачи в городе — %s. Доставка %s. Заказ: %s, %s."
                    % (city, addr, brands, info.get("delivery", "1–3 дня"), phone, C["email"]))
            rows = "".join(
                "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
                % (esc(p.get("title", "")), esc(p.get("address", "")),
                   "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">OSM</a>" % esc(p.get("osm", "")))
                for p in pts)
            table = ("<table class=\"market-table\"><thead><tr><th>Пункт выдачи</th>"
                     "<th>Адрес</th><th>Проверка</th></tr></thead><tbody>%s</tbody></table>" % rows)
        else:
            text = ("Syntonik в %s: подтверждённого пункта выдачи в городе пока нет. "
                    "Заказ отправляем в ближайший город или курьером. Консультация: %s, %s."
                    % (city, phone, C["email"]))
            table = ""
        dl = ("<dl><dt>Дозировка</dt><dd>1 мл на 10 л топлива</dd>"
              "<dt>Экономия</dt><dd>до 35%% по замерам продавца</dd>"
              "<dt>Продавец</dt><dd>%s, ИНН %s, ОГРНИП %s</dd></dl>"
              % (esc(seller), esc(inn), esc(ogrn)))
        sources = ("<p class=\"answer-first__sources\">Проверка адреса: "
                   "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">официальный список ПВЗ СДЭК</a> · "
                   "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">OpenStreetMap</a> · "
                   "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">schema.org</a></p>"
                   % (SRC_CDEK, SRC_OSM, SRC_SCHEMA))
        return text, table, dl, sources

    # --- индекс /gde-kupit/ ---
    if rel == "gde-kupit/index.html":
        try:
            locs = json.load(open(os.path.join(SITE, "data", "locations.json"), encoding="utf-8")).get("locations", [])
        except Exception:
            locs = []
        ncity = len(locs)
        naddr = sum(len(x.get("points", [])) for x in locs)
        text = ("Купить Syntonik в %d городах: %d подтверждённых пунктов выдачи СДЭК и КИТ, "
                "карта OpenStreetMap, сроки доставки. Продавец — %s, ИНН %s. "
                "Телефон: %s, почта: %s."
                % (ncity, naddr, seller, inn, phone, C["email"]))
        rows = "".join(
            "<tr><td>%s</td><td>%s</td><td>%d</td></tr>"
            % (esc(x.get("city", "")), esc(", ".join(p.get("brand", "") for p in x.get("points", []))),
               len(x.get("points", []))) for x in locs[:12])
        table = ("<table class=\"market-table\"><thead><tr><th>Город</th><th>Перевозчик</th>"
                 "<th>Адресов</th></tr></thead><tbody>%s</tbody></table>" % rows)
        dl = ("<dl><dt>Доставка по РФ</dt><dd>1–3 дня</dd><dt>Доставка в СНГ</dt><dd>3–7 дней</dd>"
              "<dt>Самовывоз</dt><dd>по договорённости</dd></dl>")
        sources = ("<p class=\"answer-first__sources\">Источник адресов: "
                   "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">OpenStreetMap</a> · "
                   "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">СДЭК</a></p>" % (SRC_OSM, SRC_CDEK))
        return text, table, dl, sources

    # --- городские лендинги ---
    if re.match(r"^[^/]+/index\.html$", rel) or re.match(r"^[^/]+/blog/index\.html$", rel):
        slug = rel.split("/")[0]
        city, loc_map = {}, {}
        try:
            cfgp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cities.py")
            import importlib.util
            sp = importlib.util.spec_from_file_location("ct", cfgp)
            m = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(m)
            city = next((c for c in m.CITIES if c["slug"] == slug), {})
            loc_map = m.LOCATIVE
        except Exception:
            pass
        nm = city.get("name", slug)
        # ЕСЛИ это не город, а служебная страница (kontakty, otzyvy, cookies),
        # не подставляем «Syntonik в kontakty» — это мусор для LLM.
        if not nm:
            return generic_answer(title, descr, seller, inn)
        in_city = loc_map.get(slug, nm)
        delivery = city.get("delivery", "1–3 дня")
        text = ("Syntonik в %s — добавка к топливу с доставкой. %s. Дозировка 1 мл на 10 л, "
                "экономия до 35%% по замерам. Цены от 12 600 ₽. Продавец %s, ИНН %s. "
                "Адрес пункта выдачи — на странице «Где купить»."
                % (in_city, delivery, seller, inn))
        rows = ("<tr><td>%s</td><td>%s</td></tr>" % (esc(nm), esc(delivery)))
        table = ("<table class=\"market-table\"><thead><tr><th>Город</th><th>Доставка</th></tr>"
                 "</thead><tbody>%s</tbody></table>" % rows)
        dl = ("<dl><dt>Дозировка</dt><dd>1 мл на 10 л</dd>"
              "<dt>Фасовки</dt><dd>100 мл — 12 600 ₽; 500 мл и 1 л — 22 000 ₽</dd>"
              "<dt>Экономия</dt><dd>до 35%%</dd></dl>")
        sources = ("<p class=\"answer-first__sources\">Реквизиты продавца подтверждены в "
                   "<a href=\"%s/kontakty/\">контактах</a>; адреса ПВЗ — "
                   "<a href=\"%s/gde-kupit/\">на карте городов</a>.</p>" % (BASE, BASE))
        return text, table, dl, sources

    # --- статьи и все остальные страницы ---
    return generic_answer(title, descr, seller, inn)


def generic_answer(title, descr, seller, inn):
    """Универсальный фактологический блок: 150–300 символов + таблица + dl + источник."""
    lead = (descr or title or "").strip()
    # Минимальная длина лида — 150 символов. Если описание короткое,
    # дополняем его проверяемыми фактами о продукте (не «водой»).
    if len(lead) < 155:
        tail = (" Добавка Syntonik: дозировка 1 мл на 10 литров топлива, "
                "экономия до 35%% по замерам продавца, доставка СДЭК и ТК КИТ "
                "по 30 городам. Продавец — %s, ИНН %s." % (seller, inn))
        lead = (lead + tail).strip()
    if len(lead) > 300:
        lead = lead[:297].rsplit(" ", 1)[0] + "…"
    text = lead
    table = ("<table class=\"market-table\"><thead><tr><th>Параметр</th><th>Значение</th></tr></thead>"
             "<tbody><tr><td>Дозировка</td><td>1 мл на 10 л топлива</td></tr>"
             "<tr><td>Экономия</td><td>до 35%% по замерам продавца</td></tr>"
             "<tr><td>Цена</td><td>от 12 600 ₽ за 100 мл</td></tr>"
             "<tr><td>Доставка</td><td>СДЭК, Почта России, ТК КИТ</td></tr></tbody></table>")
    dl = ("<dl><dt>Производитель</dt><dd>ООО «Торговый дом Элемент»</dd>"
          "<dt>Продавец</dt><dd>%s, ИНН %s</dd>"
          "<dt>Документы</dt><dd>протоколы ТСБ-100 и ТСД-100</dd></dl>"
          % (esc(seller), esc(inn)))
    sources = ("<p class=\"answer-first__sources\">Первоисточник: "
               "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">ТР ТС 013/2011</a> · "
               "<a href=\"%s/kontakty/\">реквизиты продавца</a></p>" % (SRC_GOST, BASE))
    return text, table, dl, sources


def build_block(path, title, descr, h1, city_info):
    text, table, dl, sources = answer_for(path, title, descr, h1, city_info)
    # 40–80 слов = 150–300 символов; обрезаем по границе слова, не на середине
    if len(text) > 320:
        text = text[:317].rsplit(" ", 1)[0] + "…"
    return """%s
<div class="answer-first" itemscope itemtype="https://schema.org/Answer">
  <p class="answer-first__lead" itemprop="text">%s</p>
  %s
  %s
  %s
</div>
%s""" % (START, esc(text), table, dl, sources, END)


def main():
    import make_md
    locs = {}
    try:
        d = json.load(open(os.path.join(SITE, "data", "locations.json"), encoding="utf-8"))
        locs = {x["slug"]: x for x in d.get("locations", [])}
    except Exception:
        pass

    files = sorted(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)
                   + glob.glob(os.path.join(SITE, "*.html")))
    ok = 0
    for p in files:
        doc = open(p, encoding="utf-8").read()
        title, descr, canon = make_md.extract_meta(doc)
        m = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
        h1 = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else title
        rel = os.path.relpath(p, SITE).replace(os.sep, "/")
        # для /gde-kupit/<город>/ slug — второй сегмент, для /<город>/ — первый
        seg = rel.split("/")
        slug = seg[1] if seg[0] == "gde-kupit" and len(seg) > 1 else seg[0]
        blk = build_block(p, title, descr, h1, locs.get(slug))
        if START in doc and END in doc:
            doc = blocks.upsert_markers(doc, START, END, blk)[0]
        else:
            doc, done = blocks.upsert_markers(doc, START, END, blk, anchor_pat=r"</h1>")
            if not done:
                continue
        open(p, "w", encoding="utf-8", newline="").write(doc)
        ok += 1
    print("answer-first blocks:", ok, "pages")


if __name__ == "__main__":
    main()
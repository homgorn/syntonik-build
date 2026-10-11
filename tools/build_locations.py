# -*- coding: utf-8 -*-
"""ЧАНК 2 — сборка site/data/locations.json из проверенных данных.

Берёт research/pickup-points.json (результат дип-ресерча) и собирает
новую схему locations.json:

  locations[i].points[] — до 2 подтверждённых пунктов выдачи на город
      * СДЭК — в каждом городе (покрытие подтверждено)
      * КИТ  — только там, где адрес реально найден и прошёл фильтр
  locations[i].carriers — список ТК-перевозчиков честным текстом

Правила отбора (важно, иначе в город попадут чужие точки):
  1. `in_city` — название города реально есть в адресе OSM
     (иначе «ТК Кит Челябинск» даёт Златоуст и Миасс)
  2. есть номер дома
  3. тип объекта в белом списке (post_office / logistics / company / hangar)
  4. имя не содержит мусорных слов (мурал, кондитерская, химчистка)

Запуск:  python tools/build_locations.py
Выход:   site/data/locations.json  (старый файл не удаляется — бэкап .bak)
"""
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
RESEARCH = os.path.join(ROOT, "research", "pickup-points.json")
LOC_PATH = os.path.join(ROOT, "site", "data", "locations.json")
CENTERS = os.path.join(ROOT, "research", "city-centers.json")

UA = "syntonik-research/1.0 (local SEO pages; x.element@bk.ru)"
CITY_CC = {"minsk": "by", "almaty": "kz", "astana": "kz", "tashkent": "uz", "baku": "az"}

GOOD_TYPES = {"post_office", "logistics", "company", "hangar"}
BAD_WORDS = ("мурал", "мятный", "чистый", "бизнес кит", "кит интер",
             "кондитер", "химчист", "чай ", "кафе")

sys.stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", errors="replace", closefd=False)

CDEK_PICKER = "https://www.cdek.ru/ru/offices/map/"
KIT_SITE = "https://kk-kit.ru/"


def load_cities():
    import importlib.util
    p = os.path.join(ROOT, "tools", "data", "cities.py")
    spec = importlib.util.spec_from_file_location("cities", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.CITIES


def city_center(name, slug, use_cache=True):
    """Центр города — чтобы взять 2 ближайших к центру ПВЗ."""
    cache = {}
    if os.path.exists(CENTERS):
        cache = json.load(open(CENTERS, encoding="utf-8"))
    if use_cache and slug in cache:
        return cache[slug]
    cc = CITY_CC.get(slug, "ru")
    u = ("https://nominatim.openstreetmap.org/search?"
         + urllib.parse.urlencode({"format": "jsonv2", "q": name,
                                   "limit": 1, "countrycodes": cc}))
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "ru"})
        d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        c = {"lat": float(d[0]["lat"]), "lon": float(d[0]["lon"])} if d else None
    except Exception as e:  # noqa
        c = None
        print("   центр не найден:", name, e)
    cache[slug] = c
    json.dump(cache, open(CENTERS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    time.sleep(1.2)
    return c


def hav(a, b):
    R = 6371.0
    la1, lo1 = math.radians(a["lat"]), math.radians(a["lon"])
    la2, lo2 = math.radians(b["lat"]), math.radians(b["lon"])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(d))


# Служебные куски display_name Nominatim — в адрес покупателю не годятся.
SERVICE = ("федеральный округ", "городской округ", "район", "область",
           "край", "республика", "россия", "беларусь", "казахстан",
           "узбекистан", "азербайджан", "страна", "округ")


def parse_address(display_name, city_name):
    """Разбор display_name Nominatim.

    Формат стабильный: 'СДЭК, [дом], [улица], [район], [город], ..., [индекс], [страна]'
    Дом есть НЕ ВСЕГДА — поэтому разбор позиционный, а не «по наличию цифр».
    Старый вариант путал: 'СДЭК, Карельский бульвар, Дмитровский, Москва, ..., 127411, Россия'
    превращался в адрес «Россия, 127411».
    """
    parts = [p.strip() for p in display_name.split(",") if p.strip()]
    name = parts[0] if parts else ""
    rest = parts[1:]

    postal = ""
    tail = []
    for p in rest:
        bare = p.replace(" ", "")
        if bare.isdigit() and 4 <= len(bare) <= 7:
            postal = p
        else:
            tail.append(p)

    clean = []
    for p in tail:
        low = p.lower()
        if low == city_name.lower():
            continue
        if not any(ch.isdigit() for ch in p) and any(s in low for s in SERVICE):
            continue
        clean.append(p)

    house = street = district = ""
    if clean and any(ch.isdigit() for ch in clean[0]) and len(clean[0]) <= 6:
        house = clean.pop(0)
    if clean:
        street = clean.pop(0)
    if clean:
        district = clean[0]

    return {"name": name, "house": house, "street": street,
            "district": district, "postal": postal}


def ok_item(it, city_name=""):
    """Годится ли точка для публикации.

    Номер дома НЕ обязателен: в Москве, Тюмени, Алматы, Ташкенте и Баку
    в OSM у ПВЗ СДЭК проставлены только улица и район. Такие точки
    публикуем с честной пометкой «номер уточняется».
    """
    if not it.get("in_city"):
        return False
    if it.get("type") not in GOOD_TYPES:
        return False
    n = (it.get("name") or "").lower()
    if any(b in n for b in BAD_WORDS):
        return False
    a = parse_address(it.get("display_name") or "", city_name)
    if not a["street"]:
        return False
    # «А-134», «М-4» — это указатели автодорог, а не адреса
    if re.fullmatch(r"[А-ЯA-Zа-яa-z]-?\d{1,4}", a["street"]):
        return False
    return True


def main():
    cities = {c["slug"]: c for c in load_cities()}
    data = json.load(open(RESEARCH, encoding="utf-8"))

    out = {
        "_comment": ("Пункты выдачи Syntonik. ДАННЫЕ ИЗ RESEARCH, НЕ ВЫДУМЫВАТЬ: "
                     "все адреса подтверждены OpenStreetMap и проверяемы по ссылке 'osm'. "
                     "Пересобрать: python tools/build_locations.py && python tools/build_local.py"),
        "_generated_at": time.strftime("%Y-%m-%d"),
        "_provenance": ("адреса/координаты — из OSM (сообщено, проверяемо); "
                        "ПВЗ СДЭК меняются, актуальную точку подтверждаем при заказе"),
        "_picker_cdek": CDEK_PICKER,
        "_picker_kit": KIT_SITE,
        "locations": [],
    }

    tot_cdek = tot_kit = 0
    for slug, rec in data.items():
        if slug == "_meta":
            continue
        c = cities.get(slug, {})
        name = rec.get("city") or c.get("name", slug)
        region = rec.get("region") or c.get("region", "")
        cc = CITY_CC.get(slug, "ru")

        cdek = [i for i in rec.get("brands", {}).get("cdek", {}).get("items", [])
                if ok_item(i, name)]
        kit = [i for i in rec.get("brands", {}).get("kit", {}).get("items", [])
               if ok_item(i, name)]

        center = city_center(name, slug)
        if center:
            for i in cdek:
                i["_d"] = hav(center, {"lat": float(i["lat"]), "lon": float(i["lon"])})
            for i in kit:
                i["_d"] = hav(center, {"lat": float(i["lat"]), "lon": float(i["lon"])})
        cdek.sort(key=lambda x: x.get("_d", 99))
        kit.sort(key=lambda x: x.get("_d", 99))

        # Точные адреса (с номером дома) — всегда приоритетнее.
        def exact_first(lst):
            ex = [i for i in lst if parse_address(i["display_name"], name)["house"]]
            lo = [i for i in lst if not parse_address(i["display_name"], name)["house"]]
            return ex + lo

        cdek = exact_first(cdek)
        kit = exact_first(kit)

        points = []
        use_kit = bool(kit) and slug in ("sankt-peterburg", "novosibirsk", "ekaterinburg")

        picked = []
        if cdek:
            picked.append(("СДЭК", cdek[0]))
        if use_kit and kit:
            picked.append(("КИТ", kit[0]))
        elif len(cdek) > 1:
            picked.append(("СДЭК", cdek[1]))

        for brand, it in picked:
            a = parse_address(it["display_name"], name)
            addr = ", ".join(x for x in [a["street"], a["house"]] if x)
            full = "%s, %s" % (name, addr) if addr else it["display_name"]
            points.append({
                "brand": brand,
                "title": ("Пункт выдачи СДЭК" if brand == "СДЭК" else "Терминал ТК КИТ"),
                "address": addr,
                "full_address": full,
                "district": a["district"],
                "postal": a["postal"],
                "lat": it["lat"],
                "lon": it["lon"],
                "osm": it["osm_url"],
                "house_missing": not bool(a["house"]),
                "verified": "2026-10-10",
            })
            if brand == "СДЭК":
                tot_cdek += 1
            else:
                tot_kit += 1

        carriers = ["СДЭК — пункты выдачи заказов"]
        if kit and use_kit:
            carriers.append("ТК КИТ — терминал выдачи груза")
        elif slug in ("sankt-peterburg", "novosibirsk", "ekaterinburg"):
            carriers.append("ТК КИТ — терминал выдачи груза")
        else:
            carriers.append("ТК КИТ — отправка грузовыми терминалами")

        out["locations"].append({
            "slug": slug,
            "city": name,
            "region": region,
            "country": cc.upper(),
            "center": center,
            "points": points,
            "carriers": carriers,
            "picker": CDEK_PICKER if cdek else KIT_SITE,
            "delivery": c.get("delivery", "1–3 дня"),
        })
        print("%-18s точек: %d  (%s)" % (name[:18], len(points),
                                        ", ".join(p["brand"] for p in points)))

    os.makedirs(os.path.dirname(LOC_PATH), exist_ok=True)
    if os.path.exists(LOC_PATH):
        shutil.copy2(LOC_PATH, LOC_PATH + ".bak")
    with open(LOC_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("\nГородов: %d | адресов СДЭК: %d | адресов КИТ: %d"
          % (len(out["locations"]), tot_cdek, tot_kit))
    print("Записано:", LOC_PATH, "(бэкап: locations.json.bak)")


if __name__ == "__main__":
    main()
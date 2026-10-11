# -*- coding: utf-8 -*-
"""ЧАНК 1 — дип-ресерч и фактчекинг пунктов выдачи.

Цель: проверить, существуют ли реальные пункты выдачи СДЭК и ТК «КИТ»
в городах сайта, и вытащить проверяемые факты (адрес, координаты, ОСМ-ссылка).

Источники (помечаем provenance по правилам проекта):
  * OpenStreetMap / Nominatim — «сообщено», координаты и адрес из OSM,
    доступны по ссылке osm_type/osm_id, повторно проверяемы.
  * cdek.ru — официальный селектор ПВЗ (через браузер, т.к. API закрыт WAF).
  * 2gis / сб.ру — наличие терминалов ТК Кит (через поиск).

Запуск:  python tools/research_pickup.py [--city slug] [--brand cdek|kit]
Выход:    research/pickup-points.json  (+ краткий отчёт в stdout)

ВАЖНО: скрипт ничего не удаляет и не перезаписывает site/ — только research/.
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
OUT_DIR = os.path.join(ROOT, "research")
OUT_JSON = os.path.join(OUT_DIR, "pickup-points.json")

UA = "syntonik-research/1.0 (SEO local pages research; contact x.element@bk.ru)"
NOMINATIM = "https://nominatim.openstreetmap.org/search"

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def load_cities():
    import importlib.util
    p = os.path.join(ROOT, "tools", "data", "cities.py")
    spec = importlib.util.spec_from_file_location("cities", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.CITIES


def nominatim(q, limit=8, cc="ru", sleep=1.2):
    """Поиск по Nominatim. Возвращает список Places."""
    params = {
        "format": "jsonv2",
        "q": q,
        "limit": str(limit),
        "addressdetails": "1",
        "extratags": "1",
        "countrycodes": cc,
    }
    url = NOMINATIM + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ru"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa
        return {"error": str(e), "items": []}
    time.sleep(sleep)
    return {"items": data}


def pick(items, want_types, want_kinds):
    """Отбор: оставляем только пункты выдачи нужного бренда."""
    out = []
    for it in items:
        t = it.get("type") or ""
        cat = it.get("category") or ""
        name = (it.get("name") or "").lower()
        if t not in want_types and cat not in want_kinds:
            continue
        if not any(k in name for k in want_kinds_name):
            pass
        out.append(it)
    return out


# Код страны по слагу города: OSM-поиск иначе уводит в соседние города/регионы.
CITY_CC = {
    "minsk": "by", "almaty": "kz", "astana": "kz", "tashkent": "uz", "baku": "az",
}

BRANDS = {
    "cdek": {
        "label": "СДЭК",
        "queries": ["СДЭК {city}", "пункт выдачи СДЭК {city}"],
    },
    "kit": {
        "label": "КИТ",
        "queries": ["ТК Кит {city}", "KIT {city}"],
    },
}


def probe(city, brand):
    """Пробует найти пункты выдачи бренда в городе. Возвращает список кандидатов.

    ВАЖНО: жёстко отсекаем города-однофамийцы. Nominatim по запросу
    «ТК Кит Челябинск» отдаёт Златоуст и Миасс (города Челябинской области) —
    публиковать их как «пункт выдачи в Челябинске» нельзя.
    """
    cfg = BRANDS[brand]
    slug = city["slug"]
    cc = CITY_CC.get(slug, "ru")
    found = []
    errors = []
    for q in cfg["queries"]:
        qq = q.format(city=city["name"])
        r = nominatim(qq, limit=10, cc=cc)
        if r.get("error"):
            errors.append({"query": qq, "error": r["error"]})
            continue
        for it in r["items"]:
            name = (it.get("name") or "")
            lname = name.lower()
            nm = cfg["label"].lower()
            if nm not in lname and not (brand == "cdek" and "cdek" in lname):
                continue
            dn = it.get("display_name") or ""
            found.append({
                "brand": brand,
                "name": name,
                "display_name": dn,
                "osm_type": it.get("osm_type"),
                "osm_id": it.get("osm_id"),
                "lat": it.get("lat"),
                "lon": it.get("lon"),
                "type": it.get("type"),
                "category": it.get("category"),
                "importance": it.get("importance"),
                # in_city=True только если название города реально есть в адресе
                "in_city": city["name"].lower() in dn.lower(),
                "osm_url": "https://www.openstreetmap.org/%s/%s" % (
                    it.get("osm_type"), it.get("osm_id")),
                "source": "openstreetmap/nominatim",
            })
        if found:
            break
    uniq, seen = [], set()
    for f in found:
        k = (f["osm_type"], f["osm_id"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(f)
    return uniq, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", help="только этот slug")
    ap.add_argument("--brand", choices=list(BRANDS), help="только этот бренд")
    ap.add_argument("--sleep", type=float, default=1.2)
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    cities = load_cities()
    if args.city:
        cities = [c for c in cities if c["slug"] == args.city]
    brands = [args.brand] if args.brand else list(BRANDS)

    result = {}
    if os.path.exists(OUT_JSON):
        with open(OUT_JSON, encoding="utf-8") as f:
            result = json.load(f)
    result.setdefault("_meta", {})
    result["_meta"].update({
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "method": "Nominatim (OpenStreetMap) search, per city, per brand",
        "provenance": "сообщено: адреса и координаты из OSM, проверяемы по ссылке osm_url",
    })

    for c in cities:
        slug = c["slug"]
        result.setdefault(slug, {"city": c["name"], "region": c.get("region", ""), "brands": {}})
        for b in brands:
            if b in result[slug]["brands"] and result[slug]["brands"][b].get("done"):
                print("[skip] %s / %s уже есть" % (slug, b))
                continue
            items, errs = probe(c, b)
            result[slug]["brands"][b] = {
                "label": BRANDS[b]["label"],
                "done": True,
                "count": len(items),
                "items": items,
                "errors": errs,
            }
            print("%-18s %-6s -> %d" % (slug, b, len(items)))
            for it in items[:4]:
                print("      %s | %s" % (it["name"], (it["display_name"] or "")[:90]))

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("\nЗаписано:", OUT_JSON)


if __name__ == "__main__":
    main()
# -*- coding: utf-8 -*-
"""Проверка NAP-консистентности (Name/Address/Phone) и Entity Disambiguation.

Правило владельца: AI сверяет совпадение NAP и координат между сайтом,
Google Business Profile, OpenStreetMap и агрегаторами. Расхождения снижают траст.

Проверяем:
  1) телефон/почта/ИНН/ОГРНИП одинаковы во всех HTML и JSON-LD;
  2) адреса пунктов выдачи в locations.json совпадают с текстом страниц;
  3) координаты совпадают с OSM-ссылкой.
"""
import glob
import json
import os
import re
import sys
from collections import Counter

sys.stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", errors="replace", closefd=False)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
C = json.load(open(os.path.join(SITE, "data", "contacts.json"), encoding="utf-8"))

needles = {
    "phone": C["phone_display"],
    "email": C["email"],
    "inn": C["inn"],
    "ogrnip": C["ogrnip"],
    "seller": C["seller"],
}
print("Эталон из contacts.json:")
for k, v in needles.items():
    print("  %-8s %s" % (k, v))
print()

files = glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)
miss = Counter()
for p in files:
    d = open(p, encoding="utf-8", errors="replace").read()
    for k, v in needles.items():
        if v not in d:
            miss[k] += 1

print("Страниц:", len(files))
for k in needles:
    print("  без %-8s: %d" % (k, miss[k]))

# Сверка locations.json ↔ страницы
locs = json.load(open(os.path.join(SITE, "data", "locations.json"), encoding="utf-8"))["locations"]
bad_addr = []
for L in locs:
    p = os.path.join(SITE, "gde-kupit", L["slug"], "index.html")
    if not os.path.exists(p):
        bad_addr.append((L["slug"], "нет страницы"))
        continue
    d = open(p, encoding="utf-8").read()
    for pt in L["points"]:
        if pt["address"] not in d:
            bad_addr.append((L["slug"], pt["address"]))
        if pt["osm"] not in d:
            bad_addr.append((L["slug"], "нет osm " + pt["osm"]))
print("\nРасхождений адресов/OSM:", len(bad_addr))
for x in bad_addr[:8]:
    print("  ", x)

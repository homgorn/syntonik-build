# -*- coding: utf-8 -*-
"""Проверка собранных страниц /gde-kupit/: JSON-LD, метатеги, битые ссылки.

Запуск: python tools/check_pickup_pages.py [путь-к-каталогу]
"""
import glob
import json
import os
import re
import sys

sys.stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", errors="replace", closefd=False)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site", "gde-kupit")

files = sorted(glob.glob(os.path.join(TARGET, "**", "index.html"), recursive=True))
bad_ld = 0
short_title = 0
long_desc = 0
broken = 0
report = []

for f in files:
    h = open(f, encoding="utf-8").read()
    rel = os.path.relpath(f, ROOT).replace("\\", "/")
    errs = []

    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
    if not m:
        errs.append("нет JSON-LD")
    else:
        try:
            json.loads(m.group(1))
        except Exception as e:
            errs.append("JSON-LD битый: %s" % e)
    if errs:
        bad_ld += 1

    t = re.search(r"<title>(.*?)</title>", h, re.S)
    d = re.search(r'name="description" content="(.*?)"', h, re.S)
    title = t.group(1) if t else ""
    descr = d.group(1) if d else ""
    if not title or len(title) > 70:
        short_title += 1
        errs.append("title %d симв." % len(title))
    if not descr or len(descr) > 180:
        long_desc += 1
        errs.append("description %d симв." % len(descr))

    # локальные ссылки
    for href in re.findall(r'href="([^"]+)"', h):
        if href.startswith(("http", "#", "mailto:", "tel:")):
            continue
        p = os.path.normpath(os.path.join(os.path.dirname(f), href.split("#")[0]))
        if not os.path.exists(p) and not href.endswith("/"):
            if not os.path.exists(p):
                errs.append("битая ссылка: %s" % href)
                broken += 1

    report.append((rel, title, len(descr), errs))

for rel, title, dl, errs in report:
    flag = "OK " if not errs else "!! "
    print("%s %-52s d=%3d %s" % (flag, rel[-52:], dl, "; ".join(errs)))

print("\nФайлов: %d | проблем JSON-LD: %d | title: %d | description: %d | битых ссылок: %d"
      % (len(files), bad_ld, short_title, long_desc, broken))
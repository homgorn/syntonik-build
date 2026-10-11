# -*- coding: utf-8 -*-
"""Проверка внутренних ссылок сайта без выкладки."""
import os, re, glob, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")

def norm(p):
    return p.replace(os.sep, "/").replace("\\", "/").strip("/")

files = {norm(os.path.relpath(p, SITE)) for p in glob.glob(os.path.join(SITE, "**", "*"), recursive=True)}
bad, checked = [], 0

for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
    rel = norm(os.path.relpath(p, SITE))
    base = os.path.dirname(rel)
    doc = open(p, encoding="utf-8").read()
    for m in re.findall(r'(?:href|src)="([^"#]+?)(?:#[^"]*)?"', doc):
        if m.startswith(("http", "mailto:", "tel:", "data:", "javascript:")):
            continue
        root_abs = m.startswith("/")
        if m.startswith("/sntnk/"):
            m = m[len("/sntnk/"):]
            root_abs = True
        raw = m
        checked += 1
        if raw in ("./", ""):
            tgt = "index.html"
        elif root_abs:
            # абсолютный путь от корня сайта
            tgt = norm(os.path.normpath(raw))
        else:
            tgt = norm(os.path.normpath(os.path.join(base, raw)))
        if tgt.endswith("/"):
            tgt = tgt + "index.html"
        if tgt in ("", "."):
            tgt = "index.html"
        ok = (tgt in files
              or (not os.path.splitext(tgt)[1] and tgt + "/index.html" in files))
        if not ok:
            bad.append(f"{rel} -> {m}")

print(f"checked {checked} links, broken: {len(bad)}")
for b in sorted(set(bad))[:40]:
    print("  BROKEN", b)

# -*- coding: utf-8 -*-
"""Проверка Answer-First блоков: наличие, позиция, длина лида,的事实/источники."""
import glob
import html
import os
import re
import sys

sys.stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", errors="replace", closefd=False)

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
files = sorted(set(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)
                   + glob.glob(os.path.join(SITE, "*.html"))))

missing = []
short = []
long = []
bad_pos = []
samples = []

for path in files:
    doc = open(path, encoding="utf-8").read()
    s = doc.find("<!--ANSWER:START-->")
    e = doc.find("<!--ANSWER:END-->")
    if s == -1 or e == -1:
        missing.append(path)
        continue
    block = doc[s:e]
    m = re.search(r'<p class="answer-first__lead"[^>]*>(.*?)</p>', block, re.S)
    if not m:
        missing.append(path)
        continue
    lead = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()

    # блок должен идти сразу после </h1>
    h1 = doc.find("</h1>")
    if h1 == -1 or s < h1 or (s - h1) > 400:
        bad_pos.append((path, s - h1))

    if len(lead) < 150:
        short.append((path, len(lead)))
    if len(lead) > 320:
        long.append((path, len(lead)))
    if "<table" not in block or "<dl>" not in block or "answer-first__sources" not in block:
        short.append((path, len(lead)))  # неполный блок

    if len(samples) < 6:
        samples.append((os.path.relpath(path, SITE)[:44], len(lead), lead[:88]))

for rel, n, t in samples:
    print("%-46s %3d  %s" % (rel, n, t))
print()
print("Файлов: %d | без блока: %d | коротких/неполных: %d | длинных: %d | не после H1: %d"
      % (len(files), len(missing), len(short), len(long), len(bad_pos)))
for p, off in bad_pos[:5]:
    print("  ПОЗИЦИЯ:", os.path.relpath(p, SITE), "отступ", off)

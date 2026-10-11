# -*- coding: utf-8 -*-
"""Дозагрузка страниц из sitemap + PDF-документов доноров"""
import json, os, re, sys, urllib.request, urllib.parse, time
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crawl import fetch, Extractor, slugify, UA

BASE = "donors"
SITE = "syntonik-avto.ru"
out_dir = os.path.join(BASE, SITE)
pages_dir = os.path.join(out_dir, "pages")
os.makedirs(os.path.join(out_dir, "docs"), exist_ok=True)
manifest_path = os.path.join(out_dir, "manifest.json")
man = json.load(open(manifest_path, encoding="utf-8"))
have = {p["url"] for p in man["pages"]}

# 1) страницы из sitemap
sm, _ = fetch(f"https://{SITE}/sitemap.xml")
urls = re.findall(r"<loc>([^<]+)</loc>", sm)
added = 0
for u in urls:
    u = u.strip()
    if ".pdf" in u.lower() or u in have:
        continue
    if urllib.parse.urlparse(u).path in ("", "/") and u.rstrip("/") == f"https://{SITE}":
        continue
    try:
        uq = urllib.parse.quote(u, safe=":/%?=&#")
        html, final = fetch(uq)
    except Exception as e:
        print("fail", repr(u)[:80], type(e).__name__, flush=True)
        continue
    ex = Extractor()
    try:
        ex.feed(html)
    except Exception:
        pass
    text = "\n".join(ex.text)
    words = len(re.findall(r"[A-Za-zА-Яа-я0-9]+", text))
    slug = slugify(final)
    open(os.path.join(pages_dir, slug + ".html"), "w", encoding="utf-8").write(html)
    open(os.path.join(pages_dir, slug + ".txt"), "w", encoding="utf-8").write(text)
    man["pages"].append({
        "url": final, "seed": u, "title": " ".join(ex.title.split()),
        "desc": ex.meta_desc, "heads": ex.heads[:60], "words": words,
        "html": os.path.relpath(os.path.join(pages_dir, slug + ".html"), out_dir),
        "text": os.path.relpath(os.path.join(pages_dir, slug + ".txt"), out_dir),
    })
    have.add(final)
    added += 1
    print(f"+ {final} ({words}w)", flush=True)
    time.sleep(0.2)

# 2) PDF-документы
pdfs = [u for u in urls if ".pdf" in u.lower()]
for u in pdfs:
    name = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(u).path))
    name = re.sub(r"[^A-Za-z0-9А-Яа-я_\.\-]", "_", name)
    dst = os.path.join(out_dir, "docs", name)
    if os.path.exists(dst):
        continue
    try:
        uq = urllib.parse.quote(u, safe=":/%?=&#")
        req = urllib.request.Request(uq, headers={"User-Agent": UA})
        data = urllib.request.urlopen(req, timeout=40).read()
        open(dst, "wb").write(data)
        print(f"PDF + {name} ({len(data)}b)", flush=True)
    except Exception as e:
        print("pdf fail", repr(u)[:80], type(e).__name__, flush=True)

json.dump(man, open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"added pages: {added}, pdfs: {len(pdfs)}", flush=True)

import glob, os, re, sys
sys.stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", errors="replace", closefd=False)
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for rel in ["index.html", "otzyvy/index.html", "kontakty/index.html",
            "gde-kupit/index.html", "gde-kupit/samara/index.html"]:
    p = os.path.join(R, "site", rel)
    d = open(p, encoding="utf-8").read()
    m = re.search(r'<link rel="canonical" href="([^"]+)"', d)
    o = re.search(r'<meta property="og:url" content="([^"]+)"', d)
    print("%-32s canon=%s  og=%s" % (rel, m.group(1) if m else "НЕТ",
                                     o.group(1) if o else "НЕТ"))
# Сколько всего страниц со старым доменом
old = 0
new = 0
for p in glob.glob(os.path.join(R, "site", "**", "index.html"), recursive=True):
    d = open(p, encoding="utf-8", errors="replace").read()
    if "syntonik.pages.dev" in d:
        old += 1
    if "syntonik.r00m.ru" in d:
        new += 1
print("\nсо старым доменом: %d | с новым: %d" % (old, new))
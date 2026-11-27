import glob, os, re, sys
sys.stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", errors="replace", closefd=False)
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in glob.glob(os.path.join(R, "site", "**", "*.html"), recursive=True):
    d = open(p, encoding="utf-8", errors="replace").read()
    if "syntonik.pages.dev" in d:
        rel = os.path.relpath(p, R)
        for m in re.finditer(r".{0,90}syntonik\.pages\.dev.{0,90}", d):
            print(rel, "|", m.group(0).replace("\n", " ")[:190])
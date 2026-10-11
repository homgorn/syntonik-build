# -*- coding: utf-8 -*-
"""Кроллер сайтов-доноров: BFS по хосту, сохраняет HTML + текст + manifest.json"""
import sys, re, json, os, time, urllib.request, urllib.parse, urllib.error
from html.parser import HTMLParser
from urllib.parse import urlparse, urldefrag

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
SKIP_EXT = re.compile(r"\.(jpg|jpeg|png|gif|webp|svg|ico|pdf|zip|rar|7z|doc|docx|xls|xlsx|mp3|mp4|avi|css|js|woff2?|ttf|xml\?|json)(\?|$)", re.I)

class Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.title = ""
        self.in_title = False
        self.meta_desc = ""
        self.heads = []
        self._h = None
        self.links = []
        self.text = []
        self.in_script_style = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript", "svg"):
            self.in_script_style = True
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name in ("description", "og:description") and a.get("content") and not self.meta_desc:
                self.meta_desc = a["content"]
        if tag in ("h1", "h2", "h3"):
            self._h = [tag, []]
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg"):
            self.in_script_style = False
        if tag == "title":
            self.in_title = False
        if tag in ("h1", "h2", "h3") and self._h:
            t = " ".join("".join(self._h[1]).split())
            if t:
                self.heads.append({"level": self._h[0], "text": t})
            self._h = None

    def handle_data(self, data):
        if self.in_script_style:
            return
        if self.in_title:
            self.title += data
        if self._h:
            self._h[1].append(data)
        s = data.strip()
        if s:
            self.text.append(s)

def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "ru-RU,ru;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        ctype = r.headers.get("Content-Type", "")
        final = r.geturl()
    m = re.search(r"charset=([\w-]+)", ctype)
    enc = m.group(1) if m else None
    for e in ([enc] if enc else []) + ["utf-8", "cp1251"]:
        try:
            return raw.decode(e), final
        except Exception:
            continue
    return raw.decode("utf-8", "replace"), final

def slugify(u):
    p = urlparse(u)
    s = (p.netloc + p.path).strip("/").replace("/", "_")
    s = re.sub(r"[^A-Za-z0-9А-Яа-я_\.-]", "", s)
    return (s or "page")[:110]

def crawl(seed, out_root, max_pages=60, delay=0.25):
    host = urlparse(seed).netloc.lower()
    os.makedirs(out_root, exist_ok=True)
    pages_dir = os.path.join(out_root, "pages")
    os.makedirs(pages_dir, exist_ok=True)
    seen, queue, manifest, errors = set(), [seed], [], []
    while queue and len(manifest) < max_pages:
        url = queue.pop(0)
        url, _ = urldefrag(url)
        if url in seen:
            continue
        seen.add(url)
        try:
            html, final = fetch(url)
        except Exception as e:
            errors.append({"url": url, "err": str(e)[:120]})
            continue
        final, _ = urldefrag(final)
        ex = Extractor()
        try:
            ex.feed(html)
        except Exception:
            pass
        text = "\n".join(ex.text)
        words = len(re.findall(r"[A-Za-zА-Яа-я0-9]+", text))
        slug = slugify(url)
        html_path = os.path.join(pages_dir, slug + ".html")
        text_path = os.path.join(pages_dir, slug + ".txt")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        with open(text_path, "w", encoding="utf-8") as f:
            f.write(text)
        manifest.append({
            "url": final, "seed": url, "title": " ".join(ex.title.split()),
            "desc": ex.meta_desc, "heads": ex.heads[:60], "words": words,
            "html": os.path.relpath(html_path, out_root), "text": os.path.relpath(text_path, out_root),
        })
        print(f"[{host}] {len(manifest)}/{max_pages} {final} ({words}w)", flush=True)
        for href in ex.links:
            try:
                absu = urllib.parse.urljoin(final, href)
                p = urlparse(absu)
                if p.scheme not in ("http", "https"):
                    continue
                if p.netloc.lower() != host:
                    continue
                if SKIP_EXT.search(absu):
                    continue
                if absu not in seen and absu not in queue:
                    queue.append(absu)
            except Exception:
                continue
        time.sleep(delay)
    with open(os.path.join(out_root, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"host": host, "seed": seed, "pages": manifest, "errors": errors}, f, ensure_ascii=False, indent=1)
    print(f"DONE {host}: {len(manifest)} pages, {len(errors)} errors", flush=True)

if __name__ == "__main__":
    seed = sys.argv[1]
    out = sys.argv[2]
    mx = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    crawl(seed, out, mx)

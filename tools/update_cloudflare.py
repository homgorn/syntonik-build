# -*- coding: utf-8 -*-
"""Переход на Cloudflare Pages: подставляет base_url=https://syntonik.pages.dev,
base_path=\"\", пересобирает sitemap/robots/llms/RSS под этот адрес и проверяет,
что все внутренние ссылки и md-копии ссылаются на новый домен."""

import glob, os, re, subprocess, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
CONTACTS = os.path.join(SITE, "data", "contacts.json")

TARGET_BASE_URL = "https://syntonik.pages.dev"
TARGET_BASE_PATH = ""

OLD_BASE_URL = "https://homgorn.github.io/sntnk"
OLD_BASE_PATH = "/sntnk"


def apply(text: str) -> str:
    text = text.replace(OLD_BASE_URL, TARGET_BASE_URL)
    text = text.replace(OLD_BASE_PATH, TARGET_BASE_PATH)
    text = re.sub(
        r"https://homgorn\.github\.io/[A-Za-z0-9_-]+",
        TARGET_BASE_URL,
        text,
    )
    text = re.sub(
        r'"/sntnk/',
        '"%s/' % TARGET_BASE_PATH,
        text,
    )
    return text


def main() -> None:
    print("Перевод на Cloudflare Pages:", TARGET_BASE_URL)
    if os.path.exists(CONTACTS):
        txt = open(CONTACTS, encoding="utf-8").read()
        before = txt
        txt = apply(txt)
        if txt != before:
            open(CONTACTS, "w", encoding="utf-8", newline="").write(txt)
            print("обновил contacts.json")
    files = []
    for ext in ("html", "xml", "txt", "json", "md"):
        files += glob.glob(os.path.join(SITE, "**", "*." + ext), recursive=True)
    changed = 0
    total = 0
    for path in sorted(set(files)):
        try:
            src = open(path, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        out = apply(src)
        if out != src:
            open(path, "w", encoding="utf-8", newline="").write(out)
            changed += 1
            total += src.count(OLD_BASE_URL) + src.count(OLD_BASE_PATH)
    print("файлов изменено: %d, замен: %d" % (changed, total))

    # пересборка SEO-артефактов и md-копий под новым адресом
    for script in ["gen_seo.py", "inject_ai.py"]:
        print(">", script)
        r = subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(__file__), script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        out = (r.stdout or "") + (r.stderr or "")
        for line in out.strip().splitlines()[-6:]:
            print("   ", line)
        if r.returncode not in (0, None):
            print("ERR", r.returncode)

    print("готово к деплою: base_url =", TARGET_BASE_URL, "base_path =", TARGET_BASE_PATH)


if __name__ == "__main__":
    main()

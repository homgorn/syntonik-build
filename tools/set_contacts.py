# -*- coding: utf-8 -*-
"""Правка контактов и базового URL по всему сайту в один запуск.

Использование:
    python tools/set_contacts.py

Читает site/data/contacts.json и идемпотентно заменяет во всех HTML/XML/robots:
  * базовый URL (canonical, og:url, sitemap, RSS)  -> base_url
  * абсолютный префикс путей "/sntnk/"              -> base_path
  * любые mailto:/e-mail                            -> email
  * любые tel:/номера +7                            -> phone
  * ссылки t.me (кроме share и ИИ-бота)             -> telegram_channel_url
  * @упоминания (кроме ИИ-бота и CSS/JSON-LD)       -> @telegram_channel
  * реквизиты продавца, ИНН, ОГРНИП, производитель  -> из конфига

Меняете контакт — правите JSON и запускаете скрипт. Всё.
"""
import glob, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = cfg.ROOT
SITE = cfg.SITE

# CSS/JSON-LD служебные директивы, которые нельзя путать с @упоминаниями
AT_RULES = ("type|context|id|graph|media|charset|font-face|keyframes|import|"
            "supports|layer|container|property|namespace|counter-style|scope|document|page|tailwind|apply")


def tel_norm(display):
    digits = re.sub(r"\D", "", display)
    if not digits.startswith("8") and not digits.startswith("7"):
        digits = "7" + digits
    if digits.startswith("8"):
        digits = "7" + digits[1:]
    return "+" + digits


def fix_text(text, c):
    n = 0

    # --- 1. базовый URL ---
    # Заменяем ВСЕ известные адреса сайта, а не только github.io.
    # Иначе при смене домена старый syntonik.pages.dev «застревает» в трёх
    # страницах, которые генерируются не из шаблона (index/otzyvy/kontakty).
    base = c["base_url"].rstrip("/")
    for old in (
        r"https://homgorn\.github\.io/[A-Za-z0-9_-]+",
        r"https://[A-Za-z0-9-]+\.pages\.dev",
    ):
        # не трогаем текущий домен — он и так правильный
        text, k = re.subn(old, lambda _m, b=base: b, text)
        n += k

    # URL-encoded копии того же адреса в ссылках на ChatGPT/Claude и mailto.
    # Без этого нейросети получают промпт про старый домен.
    encoded_old = [
        urllib.parse.quote("https://syntonik.pages.dev", safe=""),
        "https%3A//syntonik.pages.dev",
        "https%3A%2F%2Fsyntonik.pages.dev",
    ]
    enc_new = urllib.parse.quote(base, safe="")
    for old in sorted(set(encoded_old), key=len, reverse=True):
        if old and old != enc_new:
            text, k = re.subn(re.escape(old), enc_new, text)
            n += k

    # --- 2. префикс путей (/sntnk/assets.. -> base_path) ---
    bp = c.get("base_path", "")
    text, k = re.subn(r'"/sntnk/', '"%s/' % bp, text)
    n += k

    # --- 3. почта ---
    text, k = re.subn(r"mailto:[\w.+-]+@[\w.-]+\.\w+", "mailto:" + c["email"], text)
    n += k
    text, k = re.subn(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", c["email"], text)
    n += k

    # --- 4. телефоны ---
    text, k = re.subn(r"tel:[+\d][\d\s()\ -]*", "tel:" + tel_norm(c["phone_tel"]), text)
    n += k
    text, k = re.subn(r"(?<!tel:)\+7[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}",
                      c["phone_display"], text)
    n += k

    # --- 5. Telegram-ссылки (кроме share и ИИ-бота) ---
    bot = re.escape(c["telegram_ai_bot"])
    text, k = re.subn(r"https://t\.me/(?!share\b|%s\b)[A-Za-z0-9_]+" % bot,
                      c["telegram_channel_url"], text)
    n += k
    # --- 6. @упоминания ---
    text, k = re.subn(r"(?<![\w\"'@])@(?!(?:%s)\b)[A-Za-z0-9_]{4,}\b" % AT_RULES,
                      "@" + c["telegram_channel"], text)
    n += k

    # --- 7. реквизиты ---
    text, k = re.subn(r"ИП Трухачев [А-ЯЁ][а-яё]+ [А-ЯЁ][а-яё]+", c["seller"], text)
    n += k
    text, k = re.subn(r"ИП Трухачев [А-ЯЁ]\.\s?[А-ЯЁ]\.", c["seller_short"], text)
    n += k
    text, k = re.subn(r"(ИНН[:\s\"'>]*|vatID\"?\s*:\s*\")\d{10,12}",
                      lambda m: m.group(1) + c["inn"], text)
    n += k
    text, k = re.subn(r"(ОГРНИП[:\s\"'>]*|taxID\"?\s*:\s*\")\d{13,16}",
                      lambda m: m.group(1) + c["ogrnip"], text)
    n += k
    text, k = re.subn(r"ООО [«\"]Торговый дом Элемент[»\"]", c["producer"], text)
    n += k
    return text, n


def main():
    c = cfg.load()
    files = []
    for ext in ("html", "xml", "txt", "json", "md"):
        files += glob.glob(os.path.join(SITE, "**", "*." + ext), recursive=True)
    total = 0
    changed = 0
    for path in sorted(set(files)):
        try:
            src = open(path, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        out, n = fix_text(src, c)
        if n:
            open(path, "w", encoding="utf-8", newline="").write(out)
            changed += 1
            total += n
    print("files changed: %d, replacements: %d" % (changed, total))
    print("base_url = %s" % c["base_url"])
    print("telegram = %s, email = %s, phone = %s" %
          (c["telegram_channel_url"], c["email"], c["phone_display"]))


if __name__ == "__main__":
    main()

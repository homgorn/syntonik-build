# -*- coding: utf-8 -*-
"""Единый конфиг сайта: site/data/contacts.json.

Любое изменение контактов: отредактируйте JSON и запустите
    python tools/set_contacts.py
(затем python tools/build_all.py для полной пересборки).
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
CONFIG_PATH = os.path.join(SITE, "data", "contacts.json")

_cache = None


def load():
    global _cache
    if _cache is None:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            _cache = json.load(f)
    return _cache


def get(key, default=None):
    return load().get(key, default)


def base_url():
    return load()["base_url"].rstrip("/")


def base_path():
    return load().get("base_path", "")


def url(rel=""):
    """Абсолютный URL: base + /rel"""
    rel = rel.strip("/")
    return base_url() + ("/" + rel if rel else "/")


def tel_href():
    return "tel:" + load()["phone_tel"].replace("+", "").replace(" ", "").replace("-", "")


def mailto(subject, body):
    from urllib.parse import quote
    c = load()
    return "mailto:%s?subject=%s&body=%s" % (
        c["email"], quote(subject), quote(body))


def telegram_ai(url_page="", title=""):
    """Стартовое сообщение для ИИ-бота в Telegram (t.me/mapechcan?text=...)."""
    from urllib.parse import quote
    c = load()
    text = c.get("ai_prompt", "Здравствуйте! Читаю страницу сайта " + c["brand"])
    if title:
        text += " «%s»" % title
    if url_page:
        text += " — %s" % url_page
    text += ". Помоги разобраться: "
    return "https://t.me/%s?text=%s" % (c["telegram_ai_bot"], quote(text))

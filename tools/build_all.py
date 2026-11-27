# -*- coding: utf-8 -*-
"""Полная пересборка сайта одной командой.

    python tools/build_all.py

Порядок: статьи -> кластеры ниш -> 30 городов -> локальные страницы ->
cookie-баннер -> Markdown/нейросети -> sitemap/robots/RSS/llms.txt ->
контакты из конфига -> проверка ссылок -> SEO-отчёт.
"""
import os, subprocess, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))

STEPS = [
    ("Пункты выдачи: сбор адресов из research", "build_locations.py"),
    ("Статьи, категории, теги", "render_articles.py"),
    ("Кластеры: ниши и марки авто", "build_niches.py"),
    ("30 региональных вариантов", "build_cities.py"),
    ("Локальные страницы + карты", "build_local.py"),
    ("Проверка страниц пунктов выдачи", "check_pickup_pages.py"),
    ("Cookie-баннер и политика", "cookie_banner.py"),
    ("Markdown-копии и нейро-ссылки", "inject_ai.py"),
    ("Answer-First блоки для RAG/нейросетей", "inject_answer.py"),
    ("Проверка Answer-First блоков", "check_answer.py"),
    ("Проверка NAP-консистентности", "check_nap.py"),
    # ВАЖНО: контакты (канонический домен) должны примениться ДО генерации
    # sitemap/llms.txt и SEO-проверки — иначе canonical остаётся на старом
    # домене и аудит показывает мёртвые ссылки.
    ("Контакты из site/data/contacts.json", "set_contacts.py"),
    ("Sitemap, robots, RSS, llms.txt", "gen_seo.py"),
    ("Проверка внутренних ссылок", "check_links.py"),
    ("SEO-аудит и отчёт", "seo_check.py"),
]


def main():
    failed = []
    for label, script in STEPS:
        print("=" * 60)
        print(">", label, "(" + script + ")")
        r = subprocess.run([sys.executable, os.path.join(HERE, script)],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        for line in out[-6:]:
            print("   ", line)
        if r.returncode not in (0, None):
            failed.append(script)
    print("=" * 60)
    if failed:
        print("ЕСТЬ ОШИБКИ:", ", ".join(failed))
        return 1
    print("Сборка завершена. Отчёт: reports/seo_report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())

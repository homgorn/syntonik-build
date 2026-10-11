# -*- coding: utf-8 -*-
"""Экспорт статичной версии сайта для деплоя на Cloudflare Pages.

    python tools/export_cloudflare.py

Что делает:
  1. Проверяет сайт (битые ссылки, sitemap);
  2. Кладёт site/ в dist/ (чистая копия для деплоя);
  3. Архивирует в syntonik-cloudflare.zip;
  4. Пишет DEPLOY_CLOUDFLARE.md с инструкцией.

Перед экспортом для своего домена отредактируйте site/data/contacts.json:
  "base_url": "https://<ваш-домен>",
  "base_path": "",
и пересоберите: python tools/build_all.py
"""
import os, shutil, subprocess, sys, zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = cfg.ROOT
SITE = cfg.SITE
DIST = os.path.join(ROOT, "dist")
ZIP = os.path.join(ROOT, "syntonik-cloudflare.zip")

SKIP_DIRS = {"data"}  # конфиги генерации; данные страниц не нужны клиенту? наоборот — data не трогаем


def count_files(d):
    n = 0
    for dp, dns, files in os.walk(d):
        dns[:] = [x for x in dns if x != ".git"]
        n += len(files)
    return n


def main():
    # 1. проверки
    print("== Проверка ссылок ==")
    r = subprocess.run([sys.executable, os.path.join(HERE, "check_links.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or "").strip())
    if r.returncode != 0 or "broken: 0" not in (r.stdout or ""):
        print("СТОП: есть битые ссылки, экспорт отменён")
        return 1

    # 2. синхронизация dist/ с site/, сохраняя dist/.git (рабочий репозиторий)
    if not os.path.exists(DIST):
        os.makedirs(DIST, exist_ok=True)
    keep = {".git"}
    for entry in os.listdir(DIST):
        if entry in keep:
            continue
        full = os.path.join(DIST, entry)
        if os.path.isdir(full):
            shutil.rmtree(full, ignore_errors=True)
        else:
            try:
                os.remove(full)
            except OSError:
                pass
    print("== Копирование site/ -> dist/ (.git не копируем) ==")
    # site/ тоже содержит .git — скопируем всё, кроме .git, и удалим dist/.git если он попал
    shutil.copytree(SITE, DIST, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
    git_in_dist = os.path.join(DIST, ".git")
    if os.path.isdir(git_in_dist):
        import shutil as _sh
        _sh.rmtree(git_in_dist, ignore_errors=True)
        print("удалил dist/.git")
    n = count_files(DIST)
    size = sum(os.path.getsize(os.path.join(dp, f))
               for dp, dns, fs in os.walk(DIST) for f in fs
               if ".git" not in dp.split(os.sep))
    print("файлов: %d, объём: %.1f МБ" % (n, size / 1024 / 1024))

    # 3. zip (всегда без .git)
    print("== Архивация ==")
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for dp, dns, fns in os.walk(DIST):
            dns[:] = [d for d in dns if d not in ("__pycache__", ".git")]
            for fn in fns:
                fp = os.path.join(dp, fn)
                rel = os.path.relpath(fp, DIST).replace("\\", "/")
                if rel.startswith(".git/") or rel == ".git":
                    continue
                z.write(fp, rel)
    zsize = os.path.getsize(ZIP) / 1024 / 1024
    print("архив: %s (%.1f МБ)" % (os.path.basename(ZIP), zsize))

    # 4. инструкция
    open(os.path.join(ROOT, "DEPLOY_CLOUDFLARE.md"), "w", encoding="utf-8",
         newline="\n").write(INSTRUCTIONS.format(base=cfg.base_url(), files=n,
                                                 size=size / 1024 / 1024, zip=zsize,
                                                 ch=cfg.get("telegram_channel", "ecosyntonik")))
    print("Инструкция: DEPLOY_CLOUDFLARE.md")
    return 0


INSTRUCTIONS = """# Деплой на Cloudflare Pages

Архив: `syntonik-cloudflare.zip` ({zip:.1f} МБ, {files} файлов).
Папка: `dist/` — тот же контент без архива.

## Вариант 1 — через веб-интерфейс (проще всего)

1. Cloudflare Dashboard → **Workers & Pages → Create → Pages → Upload assets**.
2. Имя проекта (например `syntonik`) → дропните содержимое папки `dist/`
   (или распакованный zip) → **Deploy site**.
3. Получите адрес `https://syntonik.pages.dev` — он сразу работает.

## Вариант 2 — через Wrangler (из папки dist)

```bash
npm i -g wrangler
cd dist
wrangler pages deploy . --project-name syntonik
```

## Вариант 3 — свой домен

1. Привяжите домен к проекту в Cloudflare Pages (Custom domains).
2. **Важно:** перед деплоем поменяйте в `site/data/contacts.json`:
   - `"base_url": "https://ваш-домен.ru"`
   - `"base_path": ""`
3. Пересоберите и заархивируйте заново:
   ```bash
   python tools/build_all.py
   python tools/export_cloudflare.py
   ```
   (это обновит canonical/og/sitemap/llms.txt на новый адрес)

## Что внутри

- Статический HTML: главная, отзывы, контакты, блог (30 статей 5000–7000
  символов), 9 категорий, 130 тегов, 30 нишевых лендингов `/dlya/`,
  10 лендингов марок `/avto/`, локальные страницы `/gde-kupit/`,
  политика `/cookies/`, 30 региональных вариантов (городских сайтов).
- `sitemap.xml` (278 URL), `robots.txt` (с разрешением для ИИ-краулеров),
  `feed.xml`, `llms.txt`.
- `.md`-копии всех страниц + меню «Markdown / ChatGPT / Claude».
- Cookie-баннер, JSON-LD на всех страницах.
- Никакого сервера: чистый HTML/CSS/JS, шрифты и картинки локально.

## Проверка после деплоя

1. Откройте `https://<домен>/sitemap.xml` — должен отдать XML.
2. `https://<домен>/llms.txt` — список разделов и статей.
3. Любая статья: кнопка «Markdown» → «Смотреть в Markdown» открывает `.md`.
4. Страница контактов: телефон, почта, Telegram @{ch}.
"""
if __name__ == "__main__":
    sys.exit(main())

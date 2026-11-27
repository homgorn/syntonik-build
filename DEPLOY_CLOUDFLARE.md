# Деплой на Cloudflare Pages

Проект: `syntonik` (Cloudflare account e371aed2…, аккаунт homgorn).
Источник: GitHub `homgorn/sntnk`, ветка `main`, корень репозитория.
Рабочий адрес: **https://syntonik.r00m.ru**
(резервный: https://syntonik.pages.dev).

Проект создан через Cloudflare MCP 2026-11-27:

```json
{
  "name": "syntonik",
  "production_branch": "main",
  "source": { "type": "github", "config": { "owner": "homgorn",
              "repo_name": "sntnk", "production_branch": "main" } },
  "build_config": { "build_command": "", "destination_dir": "" }
}
```

## Как это работает

1. Изменения в `site/` коммитятся в `homgorn/sntnk` (ветка `main`).
2. Cloudflare автоматически клонирует репозиторий и публикует корень.
3. Канонический адрес берётся из `site/data/contacts.json` → `base_url`.
   Там же телефон, почта и реквизиты продавца.

## Смена домена

Правка в одном месте — `site/data/contacts.json`:

```json
"base_url": "https://syntonik.r00m.ru"
```

Затем:

```bash
python tools/build_all.py   # из репозитория syntonik-build
```

`tools/set_contacts.py` заменяет domen во всех HTML, включая URL-encoded
ссылки на ChatGPT/Claude и mailto. `tools/gen_seo.py` обновляет sitemap,
robots, RSS и llms.txt. Порядок шагов в `build_all.py` гарантирует, что
`set_contacts.py` выполняется **до** генерации sitemap и SEO-аудита.

## Проверка после деплоя

1. `https://syntonik.r00m.ru/sitemap.xml` — XML, все URL с р00м.ру.
2. `https://syntonik.r00m.ru/llms.txt` — список разделов и 30 городов.
3. `https://syntonik.r00m.ru/gde-kupit/samara/` — адреса ПВЗ и карты OSM.
4. Любая страница → кнопка Markdown → открывается `.md`.
5. `https://syntonik.r00m.ru/kontakty/` — телефон, почта, Telegram.

## Локальный просмотр

```bash
python -m http.server 8899 --directory site
# http://localhost:8899/gde-kupit/samara/
```

## Важно

- Ничего не удаляйте без двойного подтверждения владельца.
- Адреса ПВЗ меняются; точный пункт подтверждается при оформлении заказа.
- Продавец — ИП Трухачев Андрей Витальевич, ИНН 590600754890,
  ОГРНИП 324665800218013.

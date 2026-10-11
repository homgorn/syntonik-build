# Деплой на Cloudflare Pages

Архив: `syntonik-cloudflare.zip` (49.0 МБ, 663 файлов).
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
4. Страница контактов: телефон, почта, Telegram @ecosyntonik.

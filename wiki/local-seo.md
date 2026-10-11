# Локальное SEO: геосигналы, адреса, карта (исследование 2026)

Дата: 2026-10-09. Источники: Google Search Central (Organization/
LocalBusiness), schema.org, обзоры Яндекс-факторов 2026 (sostav.ru,
clickrank.ai, kokoc.com).

## Что учитывается в локальной выдаче

1. **Разметка LocalBusiness** (schema.org) — name, address, geo, telephone,
   email, openingHours, areaServed, hasMap. Адрес должен дословно
   совпадать с текстом страницы.
2. **Геопривязка текста** — город в title/H1/тексте/хлебных крошках,
   но без «шпаргалок»: город один раз в заголовке, 2–4 раза в тексте.
3. **Карта на странице** — iframe OpenStreetMap (бесплатно, без API-ключей)
   или Яндекс.Карты; + ссылка на полный адрес.
4. **NAP-консистентность** — Name/Address/Phone одинаковы на сайте,
   в карточках и в разметке. Смена адреса = правка везде в 2 клика
   (у нас: site/data/locations.json + tools/set_contacts.py).
5. **Сигналы доверия** — реквизиты (ИНН/ОГРНИП), реальные отзывы,
   упоминания в отраслевых каталогах.
6. **Скорость и стабильность** — в 2026 г. Яндекс открыто учитывает
   скорость; дублей и битых ссылок быть не должно.

## Схема адресов на сайте (реализация)

- `site/data/locations.json` — список точек: город, адрес, координаты
  (lat/lon для OpenStreetMap), телефон, почта, часы работы, комментарий.
- `tools/build_local.py` — генерирует:
  - `/gde-kupit/<city>/` — страница города: адрес, карта OSM, телефоны,
    местные ориентиры, JSON-LD LocalBusiness;
  - `/gde-kupit/` — индекс со списком городов и картой.
- Все контакты берутся из contacts.json/locations.json — правка в 2 клика:
  отредактировать JSON → `python tools/build_local.py`.

## Оптимизация под нейросети (локально)

- Указать `areaServed` и `address` — LLM подставляет город в ответы
  вида «где купить в городе X».
- Повторить адрес и телефон текстом (не только в разметке).
- Ссылка на карту и «Как добраться» — дополнительный уместный контент.

## Источники

- https://developers.google.com/search/docs/appearance/structured-data/organization
- https://schema.org/LocalBusiness
- https://www.sostav.ru/blogs/287906/83845
- https://kokoc.com/blog/schema-org-polnoe-rukovodstvo-po-semanticheskoy-razmetke/

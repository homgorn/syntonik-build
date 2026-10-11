# GEO / LLM-SEO: как попадать в ответы нейросетей (исследование 2026)

Дата исследования: 2026-10-09. Источники — обзоры GEO-практик 2026 г.
(Yotpo, EnrichLabs, SEO.com, LLMPulse, Erlin.ai, seocrawl.ai, Mersel) и
документация schema.org / Google Search Central.

## Что такое GEO

Generative Engine Optimization — оптимизация контента так, чтобы его цитировали
ChatGPT, Perplexity, Google AI Mode / AI Overviews, Gemini, Яндекс Алиса и
«Ответы» Яндекса. Классический ранжир выигрывает позицию, GEO выигрывает
**упоминание в синтезированном ответе**.

## Что реально влияет на цитируемость (2026)

1. **Пирамида-инверсия (inverted pyramid).** Ответ — в первом абзаце,
   детали — ниже. LLM выделяет первый осмысленный фрагмент блока.
2. **Собственные данные и цифры.** Таблицы, замеры, цифры с условием
   («9,3 → 5,7 л/100 км, RAV4, 1 200 км») цитируются на порядок чаще,
   чем общие фразы.
3. **Цитируемые сущности.** Имена, модели, стандарты, реквизиты —
   всё, что модель может сопоставить с Wikidata/Википедией.
4. **Структурная разметка.** FAQPage, Article, Product, LocalBusiness,
   BreadcrumbList — машина читает схему раньше текста.
5. **Внутренние связи и однозначность темы.** Кластер страниц вокруг
   одного интента с перелинковкой повышает topical authority.
6. **Доступность для краулеров.** robots.txt без запрета для
   GPTBot/ClaudeBot/PerplexityBot; HTML-рендер без обязательного JS;
   .md-копии страниц (мы делаем) — прямой вход для LLM.
7. **Внешние упоминания.** Цитаты на независимых ресурсах (СМИ, отраслевые
   обзоры, каталоги) сильнее, чем собственные тексты.
8. **Свежесть.** Дата публикации и dateModified в разметке; регулярные
   обновления статей.
9. **Единый факт на сайт.** Одни и те же цифры (цены, дозировка, реквизиты)
   на всех страницах: расхождения снижают доверие модели.

## Что уже сделано на сайте syntonik

- .md-копия каждой страницы + кнопки «Копировать как Markdown», «Смотреть
  в Markdown», «Открыть в ChatGPT», «Открыть в Claude» (сниппет-меню).
- Ссылки на ИИ-бота `t.me/mapechcan?text=` и `mailto:` с subject/body
  на каждой странице.
- JSON-LD: WebSite, Organization, Product+AggregateOffer, FAQPage,
  Article/BlogPosting (автор Person), CollectionPage, ItemList,
  BreadcrumbList, Review, VideoObject.
- robots.txt открыт; sitemap 173+ URL; RSS feed.xml.
- Статьи 5000–7000 символов с таблицами, сущностями и источниками.

## Чек-лист внедрения (осталось)

- [ ] Разрешить в robots.txt: GPTBot, ClaudeBot, PerplexityBot,
      Applebot-Extended (по желанию — наоборот закрыть от тренировки).
- [ ] Добавить llms.txt в корень (карта сайта для LLM).
- [ ] LocalBusiness-разметка с адресами точек (задача локального SEO).
- [ ] Внешние упоминания: каталоги, отраслевые обзоры, отзывы на
      независимых площадках.
- [ ] Регулярное обновление: dateModified + правка статей раз в квартал.

## Источники

- https://www.yotpo.com/blog/chatgpt-seo-geo-tips/
- https://www.enrichlabs.ai/blog/generative-engine-optimization-geo-complete-guide-2026
- https://www.seo.com/blog/geo-trends/
- https://llmpulse.ai/blog/geo-guide/
- https://www.erlin.ai/blog/generative-engine-optimization-trends
- https://seocrawl.ai/blog/generative-engine-optimization
- https://developers.google.com/search/docs/appearance/structured-data/organization
- https://schema.org/

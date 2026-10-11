# -*- coding: utf-8 -*-
"""Рендер блога Syntonik: blog/index.html, blog/<slug>/, blog/category/, blog/tag/.

Данные статей: tools/data/batch*.py  (ARTICLES=[...])
Дополнения (теги, расширения текста, источники): tools/data/expand*.py (EXPAND={slug:...})
Инлайн-разметка: **жирный**, [текст](ссылка), токены ссылок:
    [x](blog:slug)  -> ../../blog/slug/
    [x](cat:slug)   -> ../../blog/category/slug/
    [x](tag:slug)   -> ../../blog/tag/slug/
    [x](page:otzyvy)-> ../../otzyvy/
    [x](home)       -> ../../
После рендера запускать: python tools/inject_ai.py (меню Markdown + нейро-ссылки + .md),
затем python tools/gen_seo.py (sitemap/robots/RSS).
"""
import glob, html, importlib.util, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = cfg.ROOT
SITE = cfg.SITE
BASE = cfg.base_url()
DATA_GLOB = os.path.join(ROOT, "tools", "data", "batch*.py")
EXP_GLOB = os.path.join(ROOT, "tools", "data", "expand*.py")
DATE_DEFAULT = "2026-10-08"

CATS = {
    "Основы": ("osnovy", "Как работает добавка Syntonik: состав, механизм действия, снижение расхода топлива и честные замеры."),
    "Инструкции": ("instrukcii", "Пошаговые инструкции по применению Syntonik: дозировка, порядок заливки, первый тест и замер расхода."),
    "Обслуживание": ("obsluzhivanie", "Топливная система, форсунки, нагар, свечи и холодный запуск: что происходит с двигателем и как с этим работать."),
    "Типы топлива": ("tipy-topliva", "Syntonik для бензина, дизеля, мазута и ГБО: особенности применения и дозировки для каждого типа топлива."),
    "Сегменты": ("segmenty", "Применение Syntonik по сегментам транспорта: легковые авто, такси, грузовики, спецтехника и котельные."),
    "Экономия": ("ekonomiya", "Расчёт экономии на Syntonik: стоимость литра с добавкой, окупаемость и реальные цифры по пробегу."),
    "Выбор": ("vybor", "Как выбрать объём, фасовку и присадку: сравнение вариантов и что учитывать перед покупкой."),
    "Цены": ("ceny", "Цены на Syntonik в 2026 году: прайс по фасовкам, стоимость обработки бака и где дешевле купить."),
    "Кейсы": ("keysy", "Реальные кейсы владельцев: замеры расхода до и после, эндоскопия двигателя и отзывы с пробегом."),
}

# ---------- утилиты ----------
TRANS = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "c",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya",
})


def slugify(s):
    s = s.lower().translate(TRANS)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "str"


def tag_slug(t):
    return slugify(t)


def load_articles():
    arts = []
    for path in sorted(glob.glob(DATA_GLOB)):
        spec = importlib.util.spec_from_file_location("mod_" + os.path.basename(path), path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        arts.extend(mod.ARTICLES)
    seen, uniq = set(), []
    for a in arts:
        if a["slug"] in seen:
            print("SKIP duplicate slug:", a["slug"])
            continue
        seen.add(a["slug"])
        uniq.append(a)
    # расширения (несколько файлов merge-тся по ключу, а не затираются)
    exp = {}
    for path in sorted(glob.glob(EXP_GLOB)):
        spec = importlib.util.spec_from_file_location("exp_" + os.path.basename(path), path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for slug, e in getattr(mod, "EXPAND", {}).items():
            if slug in exp:
                cur = exp[slug]
                for k, v in e.items():
                    if k == "tags":
                        cur["tags"] = list(cur.get("tags", [])) + [t for t in v if t not in cur.get("tags", [])]
                    elif k in ("extra", "faq", "sources"):
                        cur[k] = list(cur.get(k, [])) + list(v)
                    else:
                        cur[k] = v
            else:
                exp[slug] = dict(e)
    out = []
    for a in uniq:
        a = dict(a)
        e = exp.get(a["slug"], {})
        a["tags"] = e.get("tags", a.get("tags", []))
        a["sources"] = e.get("sources", [])
        if e.get("extra"):
            a["body"] = list(a["body"]) + list(e["extra"])
        if e.get("faq"):
            a["faq"] = list(a.get("faq", [])) + list(e["faq"])
        out.append(a)
    return out


def inline(t, p="../../"):
    t = html.escape(t or "", quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    pref = p if p.endswith("/") else p + "/"

    def repl(m):
        text, href = m.group(1), m.group(2).strip()
        if href.startswith("blog:"):
            href = pref + "blog/" + href[5:].strip("/") + "/"
        elif href.startswith("cat:"):
            href = pref + "blog/category/" + href[4:].strip("/") + "/"
        elif href.startswith("tag:"):
            href = pref + "blog/tag/" + href[4:].strip("/") + "/"
        elif href.startswith("page:"):
            href = pref + href[5:].strip("/") + "/"
        elif href == "home":
            href = pref
        return '<a href="%s">%s</a>' % (href, text)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl, t)
    return t


def render_blocks(blocks, p="../../"):
    out = []
    for b in blocks:
        kind = b[0]
        if kind in ("h2", "h3"):
            out.append(f"<{kind}>{inline(b[1], p)}</{kind}>")
        elif kind == "p":
            out.append(f"<p>{inline(b[1], p)}</p>")
        elif kind in ("ul", "ol"):
            items = "".join(f"<li>{inline(i, p)}</li>" for i in b[1])
            out.append(f"<{kind}>{items}</{kind}>")
        elif kind == "callout":
            out.append(f'<div class="callout"><p style="margin:0">{inline(b[1], p)}</p></div>')
        elif kind == "img":
            im = b[1]
            src = p + "assets/img/" + im["src"]
            cap = ("<figcaption>%s</figcaption>" % inline(im["cap"], p)) if im.get("cap") else ""
            out.append(f'<figure><img src="{src}" alt="{html.escape(im["alt"], quote=True)}" '
                       f'width="640" height="360" loading="lazy">{cap}</figure>')
        elif kind == "table":
            t = b[1]
            head = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in t["head"])
            rows = "".join("<tr>" + "".join(f"<td>{inline(c, p)}</td>" for c in r) + "</tr>"
                           for r in t["rows"])
            out.append(f'<div class="table-wrap" style="margin:24px 0"><table class="market-table">'
                       f"<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>")
    return "\n".join(out)


def text_chars(a):
    """Символы текста статьи (lead + body + faq) — метрика объёма."""
    n = len(a.get("lead", ""))
    for b in a["body"]:
        if b[0] in ("h2", "h3", "p", "callout"):
            n += len(b[1])
        elif b[0] in ("ul", "ol"):
            n += sum(len(i) for i in b[1])
        elif b[0] == "img":
            n += len(b[1].get("alt", "")) + len(b[1].get("cap", ""))
        elif b[0] == "table":
            n += sum(len(str(c)) for r in b[1]["rows"] for c in r) + sum(len(h) for h in b[1]["head"])
    for q, ans in a.get("faq", []):
        n += len(q) + len(ans)
    return n


def word_count(a):
    n = len(re.findall(r"[A-Za-zА-Яа-я0-9]+", a.get("lead", "")))
    for b in a["body"]:
        if b[0] in ("h2", "h3", "p", "callout"):
            n += len(re.findall(r"[A-Za-zА-Яа-я0-9]+", b[1]))
        elif b[0] in ("ul", "ol"):
            for i in b[1]:
                n += len(re.findall(r"[A-Za-zА-Яа-я0-9]+", i))
        elif b[0] == "table":
            for r in b[1]["rows"]:
                for c in r:
                    n += len(re.findall(r"[A-Za-zА-Яа-я0-9]+", str(c)))
    for q, ans in a.get("faq", []):
        n += len(re.findall(r"[A-Za-zА-Яа-я0-9]+", q + ans))
    return n


def depth_prefix(rel_dir):
    """../../.. для каталога относительно корня сайта."""
    return "/".join([".."] * (0 if rel_dir in ("", ".") else len(rel_dir.split("/")))) or "."


def head(title, descr, canonical, og_type, opts):
    kw = opts.get("keywords", "")
    kw_tag = f'<meta name="keywords" content="{html.escape(kw)}">\n' if kw else ""
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(descr)}">
{kw_tag}<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="ru_RU">
<meta property="og:site_name" content="Syntonik">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(descr)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0d1b14">
<link rel="icon" href="{opts['icon']}" type="image/svg+xml">
<link rel="stylesheet" href="{opts['css']}">
{opts['ld']}
</head>
<body>
<a class="skip-link" href="#main">Перейти к содержимому</a>
"""

HEADER = """<header class="site-header">
  <div class="container site-header__inner">
    <a class="brand" href="{p}/"><span class="brand__dot" aria-hidden="true"></span>Syntonik</a>
    <nav class="nav" aria-label="Основная навигация">
      <a href="{p}/">Главная</a>
      <a href="{p}/#katalog">Каталог</a>
      <a href="{p}/otzyvy/">Отзывы</a>
      <a href="{p}/blog/" {active}>Блог</a>
      <a href="{p}/kontakty/">Контакты</a>
    </nav>
    <div class="header-cta"><a class="btn btn--primary" href="{p}/kontakty/#order">Заказать <span class="arrow" aria-hidden="true">&rarr;</span></a></div>
    <button class="burger" type="button" aria-label="Меню" aria-expanded="false"><span></span></button>
  </div>
</header>"""

FOOTER = """<footer class="site-footer">
  <div class="container">
    <div class="site-footer__top">
      <div>
        <a class="brand" href="{p}/"><span class="brand__dot" aria-hidden="true"></span>Syntonik</a>
        <p style="margin-top:14px;font-size:14.5px;max-width:320px">Концентрированная добавка к топливу для бензина, дизеля, мазута и ГБО. Экономия до 35% и чистая топливная система.</p>
        <p style="font-size:14.5px"><a href="https://t.me/ecosyntonik" target="_blank" rel="noopener">Telegram-канал: @ecosyntonik</a></p>
      </div>
      <div>
        <h4>Разделы</h4>
        <ul>
          <li><a href="{p}/">Главная</a></li>
          <li><a href="{p}/#katalog">Каталог</a></li>
          <li><a href="{p}/otzyvy/">Отзывы</a></li>
          <li><a href="{p}/blog/">Блог</a></li>
          <li><a href="{p}/kontakty/">Контакты</a></li>
        </ul>
      </div>
      <div class="site-footer__contacts">
        <b>Продавец и контакты</b>
        <span>ИП Трухачев Андрей Витальевич</span>
        <span>ИНН: 590600754890 · ОГРНИП: 324665800218013</span>
        <span><a href="mailto:x.element@bk.ru">x.element@bk.ru</a></span>
        <span><a href="tel:+79197157979">+7 919 715-79-79</a></span>
      </div>
    </div>
    <div class="site-footer__bottom">
      <span>&copy; 2026 ИП Трухачев А.В. Все права защищены.</span>
      <span>ОГРНИП: 324665800218013, ИНН: 590600754890</span>
    </div>
  </div>
</footer>"""

CTA = """<section class="section section--tight">
  <div class="container">
    <div class="cta-band">
      <div>
        <p class="eyebrow eyebrow--light">Готовы проверить результат?</p>
        <h2>Закажите Syntonik <span class="accent-bright">и замерьте расход</span></h2>
        <p>Подберём объём под ваш пробег, поможем с дозировкой и проконсультируем по замерам. Консультация бесплатна.</p>
      </div>
      <div class="cta-band__actions">
        <a class="btn btn--primary" href="{p}/kontakty/#order">Оставить заявку <span class="arrow" aria-hidden="true">&rarr;</span></a>
        <a class="btn btn--outline" href="{p}/otzyvy/">Посмотреть отзывы</a>
      </div>
    </div>
  </div>
</section>"""

AUTHOR = cfg.get("author", {"name": "Syntonik", "role": "эксперт", "bio": ""})


def post_card(a, href_prefix, assets_prefix=None, meta_extra=""):
    """href_prefix — путь до blog/, assets_prefix — путь до assets/."""
    ap = assets_prefix if assets_prefix is not None else href_prefix
    return f"""        <article class="post-card">
          <a class="post-card__media" href="{href_prefix}{a['slug']}/" aria-label="{html.escape(a['title'])}"><img src="{ap}assets/img/hero/{a.get('img', 'how-lab.jpg')}" alt="{html.escape(a['h1'])}" width="640" height="360" loading="lazy"></a>
          <div class="post-card__body"><span class="post-card__meta">{html.escape(a.get('cat', 'Блог'))}{meta_extra}</span><h3>{html.escape(a['h1'])}</h3><p>{html.escape(a['descr'][:140])}</p><a class="post-card__link" href="{href_prefix}{a['slug']}/">Читать статью &rarr;</a></div>
        </article>
"""


def related_for(a, all_arts, i, k=3):
    """Связанные статьи: сначала общие теги, потом соседи по списку."""
    tags = set(a.get("tags", []))
    scored = []
    for j, b in enumerate(all_arts):
        if b["slug"] == a["slug"]:
            continue
        score = len(tags & set(b.get("tags", [])))
        score += 2 if b.get("cat") == a.get("cat") else 0
        scored.append((score, j, b))
    scored.sort(key=lambda x: (-x[0], x[1]))
    res = [b for s, j, b in scored[:k] if s > 0]
    j = 0
    while len(res) < k and j < len(all_arts):
        b = all_arts[(i + 1 + j) % len(all_arts)]
        if b["slug"] != a["slug"] and b not in res:
            res.append(b)
        j += 1
    return res[:k]


def article_page(a, all_arts, i):
    p = "../.."
    url = f"{BASE}/blog/{a['slug']}/"
    words = word_count(a)
    chars = text_chars(a)
    read = max(3, round(words / 140))
    cat_slug = CATS.get(a.get("cat", ""), (slugify(a.get("cat", "blog")), ""))[0]
    tags = a.get("tags", [])
    rel = related_for(a, all_arts, i)
    prev_a = all_arts[i - 1] if i > 0 else all_arts[-1]
    next_a = all_arts[(i + 1) % len(all_arts)]

    # --- FAQ ---
    faq_html = ""
    ld_faq = ""
    if a.get("faq"):
        items = "".join(
            f'<details class="faq-item"><summary>{inline(q, p)}</summary><p>{inline(ans, p)}</p></details>'
            for q, ans in a["faq"])
        faq_html = f'      <h2 style="margin-top:1.6em">Частые вопросы</h2>\n      <div class="faq-list">\n{items}\n      </div>\n'
        main_entity = ",\n".join(
            '{ "@type": "Question", "name": %s, "acceptedAnswer": { "@type": "Answer", "text": %s } }'
            % (json.dumps(q, ensure_ascii=False), json.dumps(ans, ensure_ascii=False))
            for q, ans in a["faq"])
        ld_faq = (',\n    {\n      "@type": "FAQPage",\n      "mainEntity": [\n'
                  + main_entity + "\n      ]\n    }")

    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{
      "@type": "BreadcrumbList",
      "itemListElement": [
        {{ "@type": "ListItem", "position": 1, "name": "Главная", "item": "{BASE}/" }},
        {{ "@type": "ListItem", "position": 2, "name": "Блог", "item": "{BASE}/blog/" }},
        {{ "@type": "ListItem", "position": 3, "name": {json.dumps(a.get('cat', 'Блог'), ensure_ascii=False)}, "item": "{BASE}/blog/category/{cat_slug}/" }},
        {{ "@type": "ListItem", "position": 4, "name": {json.dumps(a['title'], ensure_ascii=False)}, "item": "{url}" }}
      ]
    }},
    {{
      "@type": "BlogPosting",
      "headline": {json.dumps(a['title'], ensure_ascii=False)},
      "description": {json.dumps(a['descr'], ensure_ascii=False)},
      "datePublished": "{a.get('date', DATE_DEFAULT)}",
      "dateModified": "{a.get('date', DATE_DEFAULT)}",
      "inLanguage": "ru-RU",
      "mainEntityOfPage": {{ "@type": "WebPage", "@id": "{url}" }},
      "author": {{ "@type": "Person", "name": {json.dumps(AUTHOR['name'], ensure_ascii=False)}, "jobTitle": {json.dumps(AUTHOR.get('role', ''), ensure_ascii=False)}, "url": "{BASE}/kontakty/" }},
      "publisher": {{ "@type": "Organization", "name": "Syntonik", "url": "{BASE}/",
        "logo": {{ "@type": "ImageObject", "url": "{BASE}/assets/img/landing/Syntonik_1.svg" }} }},
      "image": "{BASE}/assets/img/og.jpg",
      "articleSection": {json.dumps(a.get('cat', 'Блог'), ensure_ascii=False)},
      "keywords": {json.dumps(", ".join(tags), ensure_ascii=False)},
      "wordCount": {words}
    }}{ld_faq},
    {{
      "@type": "Person", "name": {json.dumps(AUTHOR['name'], ensure_ascii=False)},
      "jobTitle": {json.dumps(AUTHOR.get('role', ''), ensure_ascii=False)},
      "description": {json.dumps(AUTHOR.get('bio', ''), ensure_ascii=False)},
      "url": "{BASE}/kontakty/"
    }}
  ]
}}
</script>"""

    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css", "ld": ld,
            "keywords": ", ".join(tags + [a.get("cat", ""), "Syntonik", "расход топлива"])}
    doc = head(a["title"], a["descr"], url, "article", opts)
    doc += HEADER.format(p=p, active='aria-current="page"')

    tag_links = "".join(f'<a href="../../blog/tag/{tag_slug(t)}/">{html.escape(t)}</a>' for t in tags)
    tags_html = f'\n        <div class="tag-row tag-row--links"><a href="../../blog/category/{cat_slug}/">{html.escape(a.get("cat", "Блог"))}</a>{tag_links}</div>' if tags else ""

    src_html = ""
    if a.get("sources"):
        lis = "".join(f'<li><a href="{html.escape(u, quote=True)}" target="_blank" rel="noopener">{html.escape(t)}</a></li>'
                      for t, u in a["sources"])
        src_html = f'\n        <div class="sources-box"><h2>Источники и материалы</h2><ol>{lis}</ol></div>'

    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../../">Главная</a></li><li><a href="../../blog/">Блог</a></li><li><a href="../../blog/category/{cat_slug}/">{html.escape(a.get('cat', 'Статья'))}</a></li><li aria-current="page">{html.escape(a['h1'])}</li></ol>
    </nav>
  </div>

  <article class="section section--tight">
    <div class="container">
      <div class="article">
        <header class="article-head">
          <span class="tag">{html.escape(a.get('cat', 'Блог'))}</span>
          <h1>{inline(a['h1'], p)}</h1>
          <p class="post-card__meta">{a.get('date', DATE_DEFAULT)} · {read} мин чтения · {words} слов · Syntonik</p>
{tags_html}
        </header>
        <p class="lead">{inline(a['lead'], p)}</p>
{render_blocks(a['body'], p)}
{faq_html}
{src_html}
        <div class="author-box">
          <div class="author-box__ava" aria-hidden="true">{html.escape(AUTHOR['name'][:1])}</div>
          <div>
            <b>{html.escape(AUTHOR['name'])}</b>
            <span class="author-box__role">{html.escape(AUTHOR.get('role', ''))}</span>
            <p>{html.escape(AUTHOR.get('bio', ''))} <a href="../../kontakty/">Задать вопрос &rarr;</a></p>
          </div>
        </div>

        <nav class="post-nav" aria-label="Соседние статьи">
          <a class="prev" href="../../blog/{prev_a['slug']}/"><span>&larr; Предыдущая</span><b>{html.escape(prev_a['h1'])}</b></a>
          <a class="next" href="../../blog/{next_a['slug']}/"><span>Следующая &rarr;</span><b>{html.escape(next_a['h1'])}</b></a>
        </nav>

        <div class="share">
          <a href="https://t.me/share/url?url={url}&text={html.escape(a['title'])}" target="_blank" rel="noopener">Поделиться в Telegram</a>
          <a href="../../otzyvy/">Отзывы с замерами</a>
          <a href="../../#katalog">Каталог и цены</a>
        </div>
      </div>
    </div>
  </article>

  <section class="section section--tight" aria-labelledby="rel-h">
    <div class="container">
      <div class="section__head"><p class="eyebrow">Читайте также</p><h2 id="rel-h" style="font-size:clamp(24px,3vw,32px)">Ещё материалы <span class="accent">блога</span></h2></div>
      <div class="grid grid--3">
"""
    for r in rel:
        doc += post_card(r, "../", "../../")
    doc += """      </div>
    </div>
  </section>

""" + CTA.format(p=p) + """
</main>
""" + FOOTER.format(p=p) + f"""
<script src="../../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def chips_row(active_cat=""):
    links = [f'<a href="category/{slug}/">{"*" if name == active_cat else ""}{html.escape(name)}</a>'
             for name, (slug, _) in sorted(CATS.items())]
    # убрать звёздочку — активная категория не выделяется маркером в чипсах
    links = [f'<a href="category/{slug}/">{html.escape(name)}</a>' for name, (slug, _) in sorted(CATS.items())]
    return '      <div class="chips">\n        ' + "\n        ".join(links) + '\n        <a href="../">Все статьи</a>\n      </div>\n'


def blog_index(arts, tags_all):
    p = ".."
    url = f"{BASE}/blog/"
    items = "".join(
        '      { "@type": "ListItem", "position": %d, "item": { "@type": "BlogPosting", "headline": %s, "url": "%s/blog/%s/", "datePublished": "%s" } },\n'
        % (i + 1, json.dumps(a["title"], ensure_ascii=False), BASE, a["slug"], a.get("date", DATE_DEFAULT))
        for i, a in enumerate(arts)).rstrip(",\n")
    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{
      "@type": "Blog",
      "name": "Блог Syntonik — экономия топлива, инструкции и кейсы",
      "url": "{url}",
      "inLanguage": "ru-RU",
      "publisher": {{ "@type": "Organization", "name": "Syntonik", "url": "{BASE}/" }}
    }},
    {{
      "@type": "CollectionPage",
      "name": "Статьи блога Syntonik",
      "url": "{url}",
      "inLanguage": "ru-RU",
      "mainEntity": {{
        "@type": "ItemList",
        "numberOfItems": {len(arts)},
        "itemListElement": [
{items}        ]
      }}
    }}
  ]
}}
</script>"""
    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css", "ld": ld,
            "keywords": "Syntonik, добавка к топливу, расход топлива, инструкция, " + ", ".join(tags_all[:12])}
    title = "Блог Syntonik: экономия топлива, инструкции и замеры расхода"
    descr = "Статьи о добавке Syntonik: как работает состав, дозировка и применение, методика замеров расхода, цены и кейсы реальных владельцев. %d практических материалов." % len(arts)
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active='aria-current="page"')
    tag_cloud = "".join(f'<a href="tag/{tag_slug(t)}/">{html.escape(t)}</a>' for t in tags_all[:18])
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../">Главная</a></li><li aria-current="page">Блог</li></ol>
    </nav>
  </div>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head">
        <p class="eyebrow">Блог Syntonik</p>
        <h1>Полезные <span class="accent">материалы</span></h1>
        <p>Инструкции по применению, методика честных замеров, разбор цены и кейсы владельцев — всё, что нужно, чтобы проверить результат самостоятельно. {len(arts)} статей, обновляется каждый месяц.</p>
      </div>
{chips_row()}      <div class="grid grid--3">
"""
    for a in arts:
        doc += post_card(a, "", "../")
    doc += """      </div>
      <h2 style="font-size:clamp(22px,2.6vw,28px);margin-top:44px">Теги</h2>
      <div class="chips">
""" + tag_cloud + """
      </div>
    </div>
  </section>
"""
    doc += CTA.format(p=p) + """
</main>
""" + FOOTER.format(p=p) + """
<script src="../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def _tax_page(kind, name, descr, arts, all_tags):
    """Страница категории (kind='category') или тега (kind='tag')."""
    slug = CATS[name][0] if kind == "category" else tag_slug(name)
    p = "../../.."
    url = f"{BASE}/blog/{kind}/{slug}/"
    cards = "".join(post_card(a, "../../", "../../../") for a in arts)
    li = "".join(
        '      { "@type": "ListItem", "position": %d, "item": { "@type": "BlogPosting", "headline": %s, "url": "%s" } },\n'
        % (i + 1, json.dumps(a["title"], ensure_ascii=False), f"{BASE}/blog/{a['slug']}/")
        for i, a in enumerate(arts)).rstrip(",\n")
    ld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{ "@type": "BreadcrumbList", "itemListElement": [
      {{ "@type": "ListItem", "position": 1, "name": "Главная", "item": "{BASE}/" }},
      {{ "@type": "ListItem", "position": 2, "name": "Блог", "item": "{BASE}/blog/" }},
      {{ "@type": "ListItem", "position": 3, "name": {json.dumps(name, ensure_ascii=False)}, "item": "{url}" }}
    ] }},
    {{ "@type": "CollectionPage", "name": {json.dumps(("Категория: " if kind == "category" else "Тег: ") + name, ensure_ascii=False)},
      "url": "{url}", "inLanguage": "ru-RU", "description": {json.dumps(descr, ensure_ascii=False)},
      "mainEntity": {{ "@type": "ItemList", "numberOfItems": {len(arts)}, "itemListElement": [
{li}      ] }} }}
  ]
}}
</script>"""
    title = ("%s — статьи о добавке Syntonik" if kind == "category" else "%s — статьи и материалы | Syntonik") % name
    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css", "ld": ld,
            "keywords": name + ", Syntonik, добавка к топливу"}
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active='aria-current="page"')
    tag_cloud = "".join(f'<a href="../../../blog/tag/{tag_slug(t)}/">{html.escape(t)}</a>'
                        for t in all_tags[:14] if (kind == "tag" or True))
    label = "Категория" if kind == "category" else "Тег"
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../../../">Главная</a></li><li><a href="../../../blog/">Блог</a></li><li aria-current="page">{html.escape(name)}</li></ol>
    </nav>
  </div>

  <section class="section section--tight">
    <div class="container">
      <div class="section__head">
        <p class="eyebrow">{label}</p>
        <h1 style="font-size:clamp(30px,4vw,44px)">{html.escape(name)}</h1>
        <p>{html.escape(descr)}</p>
      </div>
      <p class="tax-note">{len(arts)} материалов в подборке · <a href="../../../blog/">Все статьи блога</a></p>
      <div class="grid grid--3">
{cards}      </div>
      <div class="chips" style="margin-top:34px">
{tag_cloud}
      </div>
    </div>
  </section>

""" + CTA.format(p=p) + """
</main>
""" + FOOTER.format(p=p) + """
<script src="../../../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def main():
    arts = load_articles()
    tags_all = sorted({t for a in arts for t in a.get("tags", [])}, key=str.lower)

    # статьи
    for i, a in enumerate(arts):
        out_dir = os.path.join(SITE, "blog", a["slug"])
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="") as f:
            f.write(article_page(a, arts, i))
    print("articles rendered:", len(arts))

    # индекс блога
    with open(os.path.join(SITE, "blog", "index.html"), "w", encoding="utf-8", newline="") as f:
        f.write(blog_index(arts, tags_all))

    # категории
    by_cat = {}
    for a in arts:
        by_cat.setdefault(a.get("cat", "Блог"), []).append(a)
    for cat, group in by_cat.items():
        if cat not in CATS:
            CATS[cat] = (slugify(cat), "Материалы раздела «%s» о добавке к топливу Syntonik." % cat)
        slug, descr = CATS[cat]
        d = os.path.join(SITE, "blog", "category", slug)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="") as f:
            f.write(_tax_page("category", cat, descr, group, tags_all))
    print("categories rendered:", len(by_cat))

    # теги
    by_tag = {}
    for a in arts:
        for t in a.get("tags", []):
            by_tag.setdefault(t, []).append(a)
    for t, group in by_tag.items():
        slug = tag_slug(t)
        descr = "Статьи с тегом «%s»: практические материалы о добавке к топливу Syntonik — применение, замеры, экономия. %d публикаций." % (t, len(group))
        d = os.path.join(SITE, "blog", "tag", slug)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="") as f:
            f.write(_tax_page("tag", t, descr, group, tags_all))
    print("tags rendered:", len(by_tag))

    # сводка по объёму
    short = [(a["slug"], text_chars(a)) for a in arts if text_chars(a) < 5000]
    print("articles < 5000 символов:", len(short))
    for s, c in sorted(short, key=lambda x: x[1]):
        print("   ", s, c)


if __name__ == "__main__":
    main()

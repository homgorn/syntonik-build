# -*- coding: utf-8 -*-
"""Cookie-баннер (согласие на обработку, 152-ФЗ) + страница /cookies/.

Идемпотентно вставляет баннер перед </body> на каждой странице.
Согласие хранится в localStorage; кнопки: «Принять» и «Только необходимые».
Внешние виджеты (Telegram-эмбеды) не блокируются — они не ставят рекламных
cookie, но в политике это описано.

Использование: python tools/cookie_banner.py
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg
from render_articles import BASE, FOOTER, HEADER, CTA, head

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SITE = cfg.SITE
C = cfg.load()

SNIPPET = """<!--COOKIE:START-->
<style>
.cc{position:fixed;left:16px;right:16px;bottom:16px;z-index:90;background:#0d1b14;color:#fff;
border-radius:14px;padding:18px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;
box-shadow:0 12px 40px rgba(0,0,0,.3);font-size:14.5px;max-width:920px;margin-inline:auto}
.cc p{margin:0;flex:1;min-width:260px;color:rgba(255,255,255,.82)}
.cc a{color:#67d13e}
.cc__btn{border:0;border-radius:8px;padding:10px 18px;font:inherit;font-weight:600;cursor:pointer}
.cc__ok{background:#4ba326;color:#0e0e0e}
.cc__ok:hover{background:#357b22;color:#fff}
.cc__no{background:transparent;color:#fff;border:1px solid rgba(255,255,255,.4)}
.cc__no:hover{border-color:#67d13e;color:#67d13e}
@media(max-width:600px){.cc{left:10px;right:10px;bottom:10px;padding:14px}}
</style>
<div class="cc" id="cc-banner" role="dialog" aria-label="Согласие на обработку cookie" hidden>
  <p>Мы используем cookie и локальное хранилище, чтобы сайт работал корректно и мы понимали,
  какие материалы полезны. Подробности — в <a href="__BASE__/cookies/">политике обработки данных</a>.</p>
  <button class="cc__btn cc__ok" type="button" data-cc="all">Принять</button>
  <button class="cc__btn cc__no" type="button" data-cc="need">Только необходимые</button>
</div>
<script>
(function(){var b=document.getElementById('cc-banner');if(!b)return;
try{if(localStorage.getItem('syntonik_cc'))return;}catch(e){}
b.hidden=false;
function done(v){try{localStorage.setItem('syntonik_cc',v);}catch(e){}b.hidden=true;}
b.addEventListener('click',function(e){var t=e.target.closest('[data-cc]');if(t)done(t.getAttribute('data-cc'));});
})();
</script>
<!--COOKIE:END-->""".replace("__BASE__", cfg.base_path())


def policy_page():
    p = ".."
    url = "%s/cookies/" % BASE
    title = "Политика обработки персональных данных и cookie — Syntonik"
    descr = ("Политика обработки персональных данных и использования cookie сайта Syntonik: "
             "какие данные собираются, зачем, как удалить согласие и куда писать по вопросам.")
    ld = """<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    { "@type": "BreadcrumbList", "itemListElement": [
      { "@type": "ListItem", "position": 1, "name": "Главная", "item": "%s/" },
      { "@type": "ListItem", "position": 2, "name": "Политика cookie", "item": "%s" }
    ] },
    { "@type": "WebPage", "name": %s, "url": "%s", "inLanguage": "ru-RU" }
  ]
}
</script>""" % (BASE, url, __import__("json").dumps(title, ensure_ascii=False), url)
    opts = {"icon": f"{p}/assets/favicon.svg", "css": f"{p}/assets/css/style.css",
            "ld": ld, "keywords": "политика cookie, обработка персональных данных, согласие"}
    doc = head(title, descr, url, "website", opts)
    doc += HEADER.format(p=p, active="")
    email = C["email"]
    doc += f"""
<main id="main">
  <div class="container">
    <nav class="breadcrumbs" aria-label="Хлебные крошки">
      <ol><li><a href="../">Главная</a></li><li aria-current="page">Политика cookie</li></ol>
    </nav>
  </div>
  <article class="section section--tight">
    <div class="container">
      <div class="article">
        <header class="article-head">
          <span class="tag">Правовая информация</span>
          <h1>Политика обработки персональных данных и cookie</h1>
          <p class="post-card__meta">Редакция от 2026-10-09 · {C['seller_short']}</p>
        </header>
        <p class="lead">Коротко: сайт не использует рекламные трекеры и не продаёт данные.
        Cookie и локальное хранилище применяются только для работы интерфейса и агрегированной
        статистики посещений. Согласие можно отозвать в любой момент — инструкция ниже.</p>

        <h2>Какие данные обрабатываются</h2>
        <ul>
          <li><strong>Технические cookie</strong> — сессия, язык, состояние баннера согласия
              (хранится в localStorage ключом <code>syntonik_cc</code>);</li>
          <li><strong>Данные обращения</strong> — если вы пишете нам на почту {email}
              или в Telegram, мы получаем текст сообщения и контакт, указанный вами;</li>
          <li><strong>Статистика посещений</strong> — обезличенные агрегаты: просмотренные
              страницы, источник перехода, тип устройства (если подключён аналитический
              сервис).</li>
        </ul>

        <h2>Чего на сайте нет</h2>
        <ul>
          <li>рекламных пикселей и ретаргетинга третьих сторон;</li>
          <li>отпечатков браузера и скрытых трекеров;</li>
          <li>передачи данных сторонним рекламным сетям.</li>
        </ul>

        <h2>Внешние сервисы</h2>
        <p>На странице отзывов встраиваются публикации Telegram: при их загрузке Telegram
        может установить свои cookie в соответствии с его политикой. Карта OpenStreetMap
        на страницах «Где купить» загружается с openstreetmap.org. Эти элементы вы можете
        не открывать — основной контент сайта от них не зависит.</p>

        <h2>Как отозвать согласие</h2>
        <ol>
          <li>В настройках браузера удалите данные сайта (cookie и localStorage);</li>
          <li>Либо напишите нам на {email} — удалим данные, которые вы передавали через обращения.</li>
        </ol>

        <h2>Контакты оператора</h2>
        <p>{C['seller']} · ИНН {C['inn']} · ОГРНИП {C['ogrnip']}<br>
        Почта: <a href="mailto:{email}">{email}</a> · Телефон: <a href="tel:{C['phone_tel']}">{C['phone_display']}</a><br>
        Telegram: <a href="{C['telegram_channel_url']}" target="_blank" rel="noopener">@{C['telegram_channel']}</a></p>

        <div class="callout"><p style="margin:0">Согласие хранится локально в вашем браузере:
        нажав «Принять», вы записываете флаг <code>syntonik_cc</code>; чтобы отменить —
        удалите данные сайта в настройках браузера.</p></div>
      </div>
    </div>
  </article>
</main>
""" + CTA.format(p=p) + """
</main>
""" + FOOTER.format(p=p) + f"""
<script src="../assets/js/main.js" defer></script>
</body>
</html>
"""
    return doc


def main():
    d = os.path.join(SITE, "cookies")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="").write(policy_page())
    print("policy: /cookies/")

    files = sorted(set(glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)
                       + glob.glob(os.path.join(SITE, "*.html"))))
    n = 0
    for path in files:
        doc = open(path, encoding="utf-8").read()
        if "<!--COOKIE:START-->" in doc:
            s = doc.index("<!--COOKIE:START-->")
            e = doc.index("<!--COOKIE:END-->") + len("<!--COOKIE:END-->")
            doc = doc[:s] + SNIPPET + doc[e:]
        elif "</body>" in doc:
            doc = doc.replace("</body>", SNIPPET + "\n</body>", 1)
        else:
            continue
        open(path, "w", encoding="utf-8", newline="").write(doc)
        n += 1
    print("cookie banner:", n, "pages")


if __name__ == "__main__":
    main()

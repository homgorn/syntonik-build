# -*- coding: utf-8 -*-
"""Переиспользуемые HTML-блоки: меню «Markdown и нейросети» и блок вопросов."""
import html
from urllib.parse import quote

import site_config as cfg


def _abs(page_url, rel):
    """Относительную ссылку страницы превратить в абсолютную."""
    if rel.startswith(("http://", "https://", "mailto:", "tel:", "#")):
        return rel
    from urllib.parse import urljoin
    return urljoin(page_url + "/", rel)


def ai_tools_menu(title, page_url, md_rel="index.md"):
    """Выпадающее меню как на скрине: Copy as Markdown / View as MD / ChatGPT / Claude."""
    prompt = "Прочитай страницу «%s» (%s) и объясни её содержание по теме добавки к топливу Syntonik." % (title, page_url)
    chatgpt = "https://chatgpt.com/?q=" + quote(prompt)
    claude = "https://claude.ai/new?q=" + quote(prompt)
    return """<!--AI_TOOLS:START-->
<div class="ai-tools" data-md="{md_rel}">
  <button class="ai-tools__btn" type="button" aria-expanded="false" aria-haspopup="true">
    <span class="ai-tools__ico" aria-hidden="true">&#9776;</span> Markdown <span class="ai-tools__caret" aria-hidden="true">&#9662;</span>
  </button>
  <div class="ai-tools__menu" role="menu">
    <button class="ai-tools__item" type="button" data-action="copy-md" role="menuitemitem">
      <b>Копировать как Markdown</b><span>Текст страницы для LLM в буфер</span>
    </button>
    <a class="ai-tools__item" href="{md_rel}" role="menuitem" target="_blank" rel="noopener">
      <b>Смотреть в Markdown &nearr;</b><span>Открыть .md-копию страницы</span>
    </a>
    <a class="ai-tools__item" href="{chatgpt}" role="menuitem" target="_blank" rel="noopener">
      <b>Открыть в ChatGPT &nearr;</b><span>Вопросить по этой странице</span>
    </a>
    <a class="ai-tools__item" href="{claude}" role="menuitem" target="_blank" rel="noopener">
      <b>Открыть в Claude &nearr;</b><span>Аналогично в Anthropic</span>
    </a>
  </div>
</div>
<!--AI_TOOLS:END-->""".format(md_rel=html.escape(md_rel, quote=True),
                              chatgpt=html.escape(chatgpt, quote=True),
                              claude=html.escape(claude, quote=True))


def ai_ask_section(title, page_url):
    """Блок «спросить нейросеть / написать продавцу» — на каждой странице."""
    c = cfg.load()
    tg = cfg.telegram_ai(page_url, title)
    mail = cfg.mailto(c["mail_subject"] + " — " + title,
                      c["mail_body"].format(url=page_url))
    return """<!--AI_ASK:START-->
<section class="section section--tight" aria-labelledby="ai-ask-h">
  <div class="container">
    <div class="ai-ask">
      <div class="ai-ask__text">
        <p class="eyebrow eyebrow--light">Помощь и вопросы</p>
        <h2 id="ai-ask-h">Спросить <span class="accent-bright">по этой странице</span></h2>
        <p>Нейросеть-бот в Telegram отвечает по данным сайта, продавец — по почте. Страницу можно сохранить в Markdown кнопкой выше и задать вопрос в любом чат-боте.</p>
        <p class="ai-ask__contacts">Канал: <a href="{channel}" target="_blank" rel="noopener">@{ch}</a> · <a href="{tel}">{phone}</a> · <a href="mailto:{email}">{email}</a></p>
      </div>
      <div class="ai-ask__actions">
        <a class="btn btn--primary" href="{tg}" target="_blank" rel="noopener">Спросить у нейросети в Telegram <span class="arrow" aria-hidden="true">&rarr;</span></a>
        <a class="btn btn--outline" href="{mail}">Написать на почту</a>
        <a class="btn btn--ghost" href="{channel}" target="_blank" rel="noopener">Канал @{ch}</a>
      </div>
    </div>
  </div>
</section>
<!--AI_ASK:END-->""".format(channel=c["telegram_channel_url"], ch=c["telegram_channel"],
                            tel=cfg.tel_href(), phone=html.escape(c["phone_display"]),
                            email=c["email"], tg=html.escape(tg, quote=True),
                            mail=html.escape(mail, quote=True))


def upsert_markers(doc, start_marker, end_marker, new_block, anchor_pat=None):
    """Заменить блок между маркерами или вставить его (по anchor — перед ним/после)."""
    import re
    s = doc.find(start_marker)
    e = doc.find(end_marker)
    if s != -1 and e != -1 and e > s:
        e += len(end_marker)
        return doc[:s] + new_block + doc[e:], True
    if anchor_pat:
        m = re.search(anchor_pat, doc)
        if m:
            return doc[:m.end()] + "\n" + new_block + doc[m.end():], True
    return doc, False

# -*- coding: utf-8 -*-
"""Обновление LLM-вики: добавляет новые wiki/*.md в wiki.md, index.json, wiki.db.

Использование: python tools/wiki_update.py
"""
import glob, json, os, re, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_config as cfg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = cfg.ROOT
WIKI = os.path.join(ROOT, "wiki")
STOP = set("и в на по с к у д для о не это из а что как же бы да от до при за то или уже".split())


def tokens(text):
    return [t for t in re.findall(r"[а-яёa-z0-9]{4,}", text.lower())
            if t not in STOP]


def main():
    # 1. wiki.md — добавить раздел с новыми файлами
    digest = os.path.join(WIKI, "wiki.md")
    md_files = sorted(p for p in glob.glob(os.path.join(WIKI, "*.md"))
                      if os.path.basename(p) != "wiki.md")
    block = ["", "## Исследования 2026-10-09 (для LLM и локального SEO)", ""]
    for p in md_files:
        title = open(p, encoding="utf-8").readline().strip().lstrip("# ").strip()
        block.append("- [wiki/%s](%s) — %s" % (os.path.basename(p), os.path.basename(p), title))
    new_block = "\n".join(block) + "\n"
    cur = open(digest, encoding="utf-8").read() if os.path.exists(digest) else "# wiki\n"
    if "Исследования 2026-10-09" in cur:
        cur = cur.split("## Исследования 2026-10-09")[0].rstrip() + "\n" + new_block
    else:
        cur = cur.rstrip() + "\n" + new_block
    open(digest, "w", encoding="utf-8", newline="\n").write(cur)

    # 2–3. wiki.db и index.json (сразу вместе: индексу нужны page_id)
    db = sqlite3.connect(os.path.join(WIKI, "wiki.db"))
    idx_path = os.path.join(WIKI, "index.json")
    idx = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {}
    site_id = db.execute("SELECT id FROM sites WHERE host='research.wiki'").fetchone()
    if not site_id:
        db.execute("INSERT INTO sites(host, seed, pages_count, total_words) VALUES(?,?,0,0)",
                   ("research.wiki", "wiki/"))
        site_id = db.execute("SELECT id FROM sites WHERE host='research.wiki'").fetchone()[0]
    else:
        site_id = site_id[0]
    for p in md_files:
        name = os.path.basename(p)
        url = "wiki/" + name
        text = open(p, encoding="utf-8").read()
        words = len(re.findall(r"[A-Za-zА-Яа-я0-9]+", text))
        title = text.splitlines()[0].lstrip("# ").strip() or name
        row = db.execute("SELECT id FROM pages WHERE url=?", (url,)).fetchone()
        if row:
            pid = row[0]
            db.execute("UPDATE pages SET title=?, words=?, body=? WHERE id=?",
                       (title, words, text, pid))
            db.execute("DELETE FROM postings WHERE page_id=?", (pid,))
        else:
            cur = db.execute("INSERT INTO pages(site_id,url,title,descr,heads,words,text_file,body)"
                             " VALUES(?,?,?,?,?,?,?,?)",
                             (site_id, url, title, "", "", words, name, text))
            pid = cur.lastrowid
        from collections import Counter
        for t, tf in Counter(tokens(text)).items():
            db.execute("INSERT INTO postings(token,page_id,tf) VALUES(?,?,?)", (t, pid, tf))
        for t in set(tokens(text)):
            lst = idx.setdefault(t, [])
            if pid not in lst and len(lst) < 500:
                lst.append(pid)
        print("wiki.db:", name, words, "слов")
    json.dump({t: sorted(set(v)) for t, v in idx.items()},
              open(idx_path, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False)
    print("index.json: %d токенов" % len(idx))
    db.execute("UPDATE sites SET pages_count=?, total_words=? WHERE id=?",
               (db.execute("SELECT count(*) FROM pages WHERE site_id=?", (site_id,)).fetchone()[0],
                db.execute("SELECT coalesce(sum(words),0) FROM pages WHERE site_id=?",
                           (site_id,)).fetchone()[0], site_id))
    db.commit()
    db.close()
    print("wiki.md обновлён, файлов:", len(md_files))


if __name__ == "__main__":
    main()

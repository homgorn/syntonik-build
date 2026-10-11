# -*- coding: utf-8 -*-
"""Строит LLM-вики из фетчей доноров: SQLite БД + инвертированный индекс + дайджест для синтеза."""
import json, os, re, sqlite3, sys, collections

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONORS = os.path.join(ROOT, "donors")
WIKI = os.path.join(ROOT, "wiki")
os.makedirs(WIKI, exist_ok=True)
DB = os.path.join(WIKI, "wiki.db")

STOP = set("""и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него до вас нибудь опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой совсем ним здесь этом один почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец два об другой хоть после над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою этой перед иногда лучше чуть том нельзя такой им более всегда конечно всю между это как бы the of and to in for a is on with синтоник syntonik sintonic""".split())

PRICE_RE = re.compile(r"(\d[\d\s]{1,10})\s*(?:₽|руб\.?|рублей)", re.I)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}")
TG_RE = re.compile(r"@[A-Za-z0-9_]{4,}|t\.me/[A-Za-z0-9_]{4,}")
DOC_RE = re.compile(r"[\wА-Яа-я\- ]+\.(?:pdf|docx?|xlsx?)", re.I)

def tokens(text):
    out = []
    for t in re.findall(r"[а-яёa-z0-9\-]{3,}", text.lower()):
        if t in STOP or t.isdigit() and len(t) < 4:
            continue
        out.append(t)
    return out

def main():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.executescript("""
    CREATE TABLE sites(id INTEGER PRIMARY KEY, host TEXT, seed TEXT, pages_count INTEGER, total_words INTEGER);
    CREATE TABLE pages(id INTEGER PRIMARY KEY, site_id INTEGER, url TEXT, title TEXT, descr TEXT,
                       heads TEXT, words INTEGER, text_file TEXT, body TEXT);
    CREATE TABLE facts(id INTEGER PRIMARY KEY, page_id INTEGER, ftype TEXT, value TEXT, context TEXT);
    CREATE TABLE postings(token TEXT, page_id INTEGER, tf INTEGER);
    CREATE INDEX idx_postings_token ON postings(token);
    CREATE INDEX idx_facts_type ON facts(ftype);
    """)

    index = collections.defaultdict(list)
    digest_parts = []
    fact_count = 0

    for host in sorted(os.listdir(DONORS)):
        mpath = os.path.join(DONORS, host, "manifest.json")
        if not os.path.isfile(mpath):
            continue
        man = json.load(open(mpath, encoding="utf-8"))
        pages_meta = man.get("pages", [])
        total_words = sum(p.get("words", 0) for p in pages_meta)
        cur.execute("INSERT INTO sites(host, seed, pages_count, total_words) VALUES (?,?,?,?)",
                    (man.get("host", host), man.get("seed", ""), len(pages_meta), total_words))
        site_id = cur.lastrowid
        digest_parts.append(f"\n# {host}\nстраниц: {len(pages_meta)}, слов: {total_words}\n")

        for p in pages_meta:
            tfile = os.path.join(DONORS, host, p["text"])
            body = ""
            if os.path.isfile(tfile):
                body = open(tfile, encoding="utf-8", errors="replace").read()
            heads = p.get("heads", [])
            cur.execute(
                "INSERT INTO pages(site_id, url, title, descr, heads, words, text_file, body) VALUES (?,?,?,?,?,?,?,?)",
                (site_id, p["url"], p.get("title", ""), p.get("desc", "") or "",
                 json.dumps(heads, ensure_ascii=False), p.get("words", 0), p["text"], body))
            pid = cur.lastrowid

            # факты
            facts = []
            for rx, ftype in ((EMAIL_RE, "email"), (PHONE_RE, "phone"), (TG_RE, "telegram"),
                              (PRICE_RE, "price"), (DOC_RE, "document")):
                for m in set(rx.findall(body or "")):
                    val = m if isinstance(m, str) else " ".join(m).strip()
                    val = re.sub(r"\s+", " ", val)[:120]
                    if len(val) > 3:
                        ctx = ""
                        i = (body or "").find(val[:40])
                        if i >= 0:
                            ctx = (body[max(0, i - 70):i + 110]).replace("\n", " ")
                        facts.append((ftype, val, ctx))
            for ftype, val, ctx in facts:
                cur.execute("INSERT INTO facts(page_id, ftype, value, context) VALUES (?,?,?,?)",
                            (pid, ftype, val, ctx))
                fact_count += 1

            # индекс
            toks = tokens(body)
            tf = collections.Counter(toks)
            for tok, n in tf.most_common(400):
                cur.execute("INSERT INTO postings(token, page_id, tf) VALUES (?,?,?)", (tok, pid, n))
                if n >= 1 and len(index[tok]) < 500:
                    index[tok].append(pid)

            # дайджест
            h1s = [h["text"] for h in heads if h["level"] == "h1"]
            h2s = [h["text"] for h in heads if h["level"] == "h2"][:14]
            facts_line = "; ".join(f"{f[0]}={f[1]}" for f in facts[:8])
            excerpt = re.sub(r"\s+", " ", body)[:420]
            digest_parts.append(
                f"\n## {p.get('title','')[:110]}\nurl: {p['url']}\n"
                f"h1: {', '.join(h1s[:3])}\nh2: {' | '.join(h2s)}\n"
                f"facts: {facts_line}\nexcerpt: {excerpt}\n")

    con.commit()

    with open(os.path.join(WIKI, "index.json"), "w", encoding="utf-8") as f:
        json.dump({t: sorted(set(ids)) for t, ids in index.items()}, f, ensure_ascii=False)
    with open(os.path.join(WIKI, "digest.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(digest_parts))

    # топ-термины по сайтам
    tops = []
    for site_id, host in cur.execute("SELECT id, host FROM sites"):
        rows = cur.execute("""
            SELECT p.token, SUM(p.tf) AS s FROM postings p
            JOIN pages pg ON pg.id = p.page_id
            WHERE pg.site_id = ? GROUP BY p.token ORDER BY s DESC LIMIT 18""", (site_id,)).fetchall()
        tops.append(f"{host}: " + ", ".join(f"{t}({s})" for t, s in rows))
    with open(os.path.join(WIKI, "keywords.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(tops))

    n_pages = cur.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    n_sites = cur.execute("SELECT COUNT(*) FROM sites").fetchone()[0]
    n_facts = cur.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
    n_toks = cur.execute("SELECT COUNT(DISTINCT token) FROM postings").fetchone()[0]
    print(f"sites={n_sites} pages={n_pages} facts={n_facts} tokens={n_toks} index_terms={len(index)}")
    print("top facts by type:")
    for t, c in cur.execute("SELECT ftype, COUNT(*) FROM facts GROUP BY ftype ORDER BY 2 DESC"):
        print(f"  {t}: {c}")
    con.close()

if __name__ == "__main__":
    main()

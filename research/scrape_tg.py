import json, re, sys, urllib.request, html
from html.parser import HTMLParser

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'}

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')

class PostParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.posts = []
        self.cur = None
        self.in_text = False
        self.in_video = False
        self.in_photo = False
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class', '')
        if tag == 'div' and 'tgme_widget_message ' in cls + ' ' and 'js-widget_message' in cls:
            pass
        if tag == 'div' and a.get('data-post'):
            self.cur = {'post': a['data-post'], 'text': '', 'video': [], 'photo': [], 'date': '', 'views': ''}
            self.posts.append(self.cur)
        if self.cur is None:
            return
        if tag == 'div' and 'js-message_text' in cls:
            self.in_text = True
        if tag == 'video':
            self.in_video = True
            src = a.get('src') or ''
            if src: self.cur['video'].append(src)
        if tag == 'source' and self.in_video:
            src = a.get('src') or ''
            if src and src not in self.cur['video']: self.cur['video'].append(src)
        if tag == 'img' and 'tgme_widget_message_photo' in cls:
            src = a.get('src') or ''
            if src: self.cur['photo'].append(src)
        if tag == 'time' and a.get('datetime'):
            self.cur['date'] = a['datetime']
        if 'tgme_widget_message_views' in cls:
            self.in_views = True

    def handle_data(self, data):
        if self.cur is None: return
        if self.in_text:
            self.cur['text'] += data
        if getattr(self, 'in_views', False):
            self.cur['views'] += data

    def handle_endtag(self, tag):
        if tag == 'div':
            self.in_text = False
        if tag == 'video':
            self.in_video = False
        if tag == 'span':
            self.in_views = False

all_posts = {}
before = None
for page in range(12):
    url = 'https://t.me/s/ecosyntonik' + (f'?before={before}' if before else '')
    try:
        doc = fetch(url)
    except Exception as e:
        print('fetch fail', url, e, file=sys.stderr)
        break
    p = PostParser()
    p.feed(doc)
    if not p.posts:
        break
    new = 0
    for post in p.posts:
        pid = int(post['post'].split('/')[1])
        if pid not in all_posts:
            all_posts[pid] = post
            new += 1
    print(f'page {page}: {len(p.posts)} posts, {new} new', file=sys.stderr)
    before = min(int(x['post'].split('/')[1]) for x in p.posts)
    if new == 0:
        break
    if before <= 1:
        break

posts = [all_posts[k] for k in sorted(all_posts)]
for p in posts:
    p['text'] = re.sub(r'\n{3,}', '\n\n', p['text']).strip()
with open('fetch/reviews.json', 'w', encoding='utf-8') as f:
    json.dump(posts, f, ensure_ascii=False, indent=1)
print(f'total {len(posts)} posts', file=sys.stderr)

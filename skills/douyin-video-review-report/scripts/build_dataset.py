import json, re

d = json.load(open('videos.json', encoding='utf-8'))
rows = d['rows']

def num(s):
    s = (s or '').strip().replace(',', '')
    if not s or s == '-':
        return 0.0
    if s.endswith('万'):
        return float(s[:-1]) * 10000
    if s.endswith('亿'):
        return float(s[:-1]) * 1e8
    try:
        return float(s)
    except ValueError:
        return 0.0

def pct(s):
    s = (s or '').strip().replace('%', '')
    if not s or s == '-':
        return None
    try:
        return float(s)
    except ValueError:
        return None

def dur(s):
    s = (s or '').replace('秒', '').strip()
    if not s or s == '-':
        return None
    m = re.match(r'(\d+)分(\d+)秒', s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.match(r'(\d+)分', s)
    if m:
        return int(m.group(1)) * 60
    try:
        return float(s)
    except ValueError:
        return None

out = []
for r in rows:
    head = r[0]
    m = re.search(r'(20\d\d-\d\d-\d\d \d\d:\d\d)\s*(\S+)$', head)
    date = m.group(1) if m else ''
    length = m.group(2) if m else ''
    title = head[:m.start()].strip() if m else head
    out.append(dict(
        title=title, date=date, length=length,
        play=num(r[2]), finish=pct(r[3]), f5=pct(r[4]), ctr=pct(r[5]), bounce=pct(r[6]),
        avg=dur(r[7]), like=num(r[8]), share=num(r[9]), comment=num(r[10]),
        collect=num(r[11]), homepage=num(r[12]), fans=num(r[13]),
    ))

json.dump(out, open('videos_clean.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), round(sum(o['play'] for o in out)), round(sum(o['fans'] for o in out)), round(sum(o['comment'] for o in out)))
for o in out[:5]:
    print(o['date'], round(o['play']), round(o['fans']), o['finish'], o['f5'], o['title'][:24])

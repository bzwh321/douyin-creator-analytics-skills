import json, re, collections

raw = json.load(open('comments.json', encoding='utf-8'))
comments = []
for block in raw:
    for t in block['comments']:
        lines = [x.strip() for x in t.split('\n') if x.strip()]
        # 形如: 用户名 / 时间 / 正文 / 点赞 / 回复 删除 举报
        body_lines = []
        like = None
        for i, ln in enumerate(lines):
            if re.fullmatch(r'\d+', ln) and i >= 2:
                like = int(ln)
                break
            if re.search(r'回复|举报|删除', ln):
                break
            if i >= 2:
                body_lines.append(ln)
        body = ' '.join(body_lines).strip()
        if body:
            comments.append(dict(work=block['i'], user=lines[0] if lines else '', body=body, like=like or 0))

print('comments', len(comments))
print('unique texts', len({c['body'] for c in comments}))
cnt = collections.Counter(c['body'] for c in comments)
print(cnt.most_common(5))
json.dump(comments, open('comments_clean.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

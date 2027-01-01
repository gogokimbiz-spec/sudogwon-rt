"""직접 다듬은 블로그 글 올리기 (수동, .github/workflows/blog_manual.yml) – 2027-01-01
사용법: python blog_manual.py <html 파일> "<제목>" "<라벨1,라벨2>" [draft]
- BLOG_OFF 와 상관없이 올림 (사용자가 직접 확인하고 올리라고 한 글만 쓸 것 – 자동 글은 BLOG_OFF 유지)
- 같은 제목의 글이 있으면 수정(PUT), 없으면 새 글. draft 면 임시보관으로.
필요: BLOGGER_BLOG_ID/CLIENT_ID/CLIENT_SECRET/REFRESH_TOKEN
"""
import os, sys, json, urllib.request, urllib.parse

path, title, labels = sys.argv[1], sys.argv[2].strip(), [x.strip() for x in sys.argv[3].split(',') if x.strip()]
draft = len(sys.argv) > 4 and sys.argv[4] == 'draft'
env = {k: os.environ.get(k, '').strip() for k in ['BLOGGER_BLOG_ID', 'BLOGGER_CLIENT_ID', 'BLOGGER_CLIENT_SECRET', 'BLOGGER_REFRESH_TOKEN']}
if not all(env.values()): sys.exit('블로거 설정값이 없습니다')
content = open(path, encoding='utf-8').read()
tok = json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', urllib.parse.urlencode({
    'client_id': env['BLOGGER_CLIENT_ID'], 'client_secret': env['BLOGGER_CLIENT_SECRET'],
    'refresh_token': env['BLOGGER_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()))['access_token']
H = {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json; charset=utf-8'}
API = f"https://www.googleapis.com/blogger/v3/blogs/{env['BLOGGER_BLOG_ID']}/posts"
same = []
for st in (['LIVE', 'DRAFT']):
    r = json.load(urllib.request.urlopen(urllib.request.Request(API + '?' + urllib.parse.urlencode({'status': st, 'fetchBodies': 'false', 'maxResults': 50}), headers=H)))
    same += [p for p in r.get('items', []) if p.get('title', '').strip() == title]
body = json.dumps({'title': title, 'content': content, 'labels': labels}).encode()
if same:
    p = same[0]
    r = urllib.request.urlopen(urllib.request.Request(f"{API}/{p['id']}", data=body, headers=H, method='PUT'))
    post = json.load(r)
    if not draft and p.get('status') == 'DRAFT':
        post = json.load(urllib.request.urlopen(urllib.request.Request(f"{API}/{p['id']}/publish", data=b'', headers=H, method='POST')))
    print('블로그 글 수정:', post.get('url') or post.get('id'))
else:
    r = urllib.request.urlopen(urllib.request.Request(API + ('?isDraft=true' if draft else ''), data=body, headers=H, method='POST'))
    post = json.load(r); print('블로그 새 글' + (' (임시보관)' if draft else '') + ':', post.get('url') or post.get('id'))

"""인스타그램 릴스 게시 (law.yml 의 판례 카드 → 세로 영상 reel/make_reel.py 가 만든 law_now/law/reel.mp4) – 2026-12-03
- SITE_URL(raw.githubusercontent…/<커밋>/law_now/) 의 insta/posts.json 에서 key='law' 캡션을 읽고, law/reel.mp4 를 릴스로 올립니다.
- 같은 캡션 첫 줄이 이미 최근 게시물에 있으면 건너뜁니다 (중복 방지).
- 실패하면 비정상 종료 → law.yml 이 기존 이미지 게시(post_instagram.py)로 대신 올립니다.
- 시험: VIDEO_URL=<영상 주소> python3 post_reel.py --test  → 릴스 컨테이너만 만들어 처리 상태(FINISHED)를 확인하고 게시는 하지 않습니다.
- COVER_URL 이 있으면 그 이미지를 릴스 표지로 씀 (단지 맞대결 썸네일, 2026-12-16)
필요한 Secret: IG_USER_ID, IG_TOKEN  (IG… 토큰 → graph.instagram.com / EAA… 토큰 → graph.facebook.com)
"""
import os, sys, json, time, urllib.request, urllib.parse, urllib.error

TEST = '--test' in sys.argv
SITE = (os.environ.get('SITE_URL', '').strip() or 'https://gogokimbiz-spec.github.io/sudogwon-rt/').rstrip('/') + '/'
UID, TOKEN = os.environ.get('IG_USER_ID', '').strip(), os.environ.get('IG_TOKEN', '').strip()
FB = TOKEN.startswith('EAA')
G = 'https://graph.facebook.com/v21.0' if FB else 'https://graph.instagram.com'
if not (UID and TOKEN):
    sys.exit('IG_USER_ID / IG_TOKEN Secret 이 없어 릴스를 올리지 못했습니다')


def api(path, params=None, post=False):
    params = dict(params or {}); params['access_token'] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f'{G}/{path}' if post else f'{G}/{path}?{data.decode()}'
    req = urllib.request.Request(url, data=data if post else None, method='POST' if post else 'GET')
    try:
        return json.load(urllib.request.urlopen(req, timeout=90))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{path}: {e.code} {e.read().decode("utf-8", "replace")[:500]}')


def wait_ready(cid, tries=72):   # 릴스는 처리 시간이 이미지보다 길다 (최대 약 6분)
    last = ''
    for _ in range(tries):
        r = api(cid, {'fields': 'status_code,status'}); st = r.get('status_code'); last = str(r)
        if st == 'FINISHED': return st
        if st in ('ERROR', 'EXPIRED'): raise RuntimeError(f'릴스 처리 실패: {last}')
        time.sleep(5)
    raise RuntimeError(f'릴스 처리 시간 초과: {last}')


if FB:   # 페이스북 토큰이면 연결된 인스타 비즈니스 계정 ID 로 맞춤
    try:
        ids = [p['instagram_business_account']['id'] for p in api('me/accounts', {'fields': 'instagram_business_account'}).get('data', []) if p.get('instagram_business_account')]
        if ids and UID not in ids: UID = ids[0]
    except Exception as e:
        print('인스타 비즈니스 계정 확인 실패 (계속 진행):', str(e)[:200])

if TEST:
    url = os.environ.get('VIDEO_URL', '').strip(); cap = '[시험] 릴스 업로드 확인용 – 게시되지 않습니다'
    if not url: sys.exit('VIDEO_URL 이 필요합니다')
elif os.environ.get('CAPTION_FILE'):   # 수동 게시: 캡션 파일과 영상 주소를 직접 지정 (2026-12-03)
    cap = open(os.environ['CAPTION_FILE'], encoding='utf-8').read().strip(); url = os.environ['VIDEO_URL'].strip()
else:
    P = json.load(urllib.request.urlopen(f'{SITE}insta/posts.json?t={int(time.time())}', timeout=30))
    law = [p for p in P.get('posts', []) if p.get('key') == 'law']
    if not law: sys.exit('posts.json 에 판례(law) 게시물이 없습니다')
    cap = law[0]['caption']; url = os.environ.get('VIDEO_URL', '').strip() or SITE + 'law/reel.mp4'
    head = lambda c: next((l.strip() for l in (c or '').split('\n') if l.strip() and not l.strip().startswith('🗳')), '')   # 투표 질문 줄은 빼고 비교 (12-20)
    first = head(cap)
    if os.environ.get('FORCE') == '1': first = None   # 일부러 다시 올릴 때 (중복 확인 건너뜀)
    try:
        for m in api(f'{UID}/media', {'fields': 'caption', 'limit': 15}).get('data', []):
            if first and head(m.get('caption')) == first:
                print('이미 올라간 게시물이라 건너뜁니다.'); sys.exit(0)
    except SystemExit: raise
    except Exception as e:
        print('최근 게시물 확인 실패 (계속 진행):', str(e)[:200])

PQ = os.environ.get('POLL_QUESTION', '').strip()   # 판례 공감 투표 질문 (12-20): 캡션 맨 앞에 붙임 (인스타는 캡션을 투표 질문으로 보여줌)
if PQ and not TEST and not cap.startswith(PQ): cap = PQ + '\n\n' + cap

# 영상 주소 확인
try:
    r = urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=30)
    print('영상 주소 확인:', r.status, r.headers.get('Content-Type'), r.headers.get('Content-Length'))
except Exception as e:
    sys.exit(f'영상 주소를 열 수 없습니다: {url} {e}')

params = {'media_type': 'REELS', 'video_url': url, 'caption': cap, 'share_to_feed': 'true'}
if os.environ.get('COVER_URL', '').strip(): params['cover_url'] = os.environ['COVER_URL'].strip()   # 릴스 표지(썸네일) 이미지 (2026-12-16 단지 맞대결)
PF = os.environ.get('POLL_FILE', '').strip()   # 투표(캡션 애드온, 2026-12-20 단지 맞대결): {"option_a":..,"option_b":..}
if PF and os.path.exists(PF):
    params['poll_attachment'] = json.dumps(json.load(open(PF, encoding='utf-8')), ensure_ascii=False, separators=(',', ':'))
    if os.environ.get('POLL_EXTENDED', '') == '1': params['is_poll_duration_extended'] = 'true'   # 기간 제한 없이 계속
    print('투표 붙임:', params['poll_attachment'], '(기간 제한 없음)' if 'is_poll_duration_extended' in params else '(3일)')
try:
    cid = api(f'{UID}/media', params, post=True)['id']
except Exception as e:
    if 'poll_attachment' not in params: raise
    print('::warning::투표를 붙인 컨테이너 생성 실패 – 투표 없이 다시 시도:', str(e)[:300])
    params.pop('poll_attachment', None); params.pop('is_poll_duration_extended', None)
    cid = api(f'{UID}/media', params, post=True)['id']
print('릴스 컨테이너 생성:', cid)
print('처리 상태:', wait_ready(cid))
if TEST:
    print('시험 성공: 릴스 컨테이너가 FINISHED 상태입니다 (게시는 하지 않았습니다).'); sys.exit(0)
pub = api(f'{UID}/media_publish', {'creation_id': cid}, post=True); mid = pub['id']
print('릴스 게시 완료:', mid)
if 'poll_attachment' in params:
    st_ = pub.get('caption_add_on_attachment_status')
    print('::warning::투표가 붙지 않았습니다:', st_) if st_ else print('투표 붙음 확인')

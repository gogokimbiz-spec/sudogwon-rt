"""판례 카드 릴스(세로 9:16 mp4) 만들기 – 2026-12-03
사용법: python reel/make_reel.py <판례 JSON> <출력.mp4> [used.json]
- 판례 JSON 은 law_make.py 가 읽는 것과 같은 형식. 추가 선택 키:
    scene: {"bg":"lot","left":"coin","right":"tax","winner":"right","doc":"종부세 고지서"}
      bg     : 기·승 장면 배경 (court 대법원, apt 아파트단지, aptbldg 아파트동, park 공원, empty 공터, dev 개발예정,
               farm 밭, lot 주차장, road 도로, shop 상가거리, site 공사현장, office 등기소, aptdoor 아파트현관)
      left   : 사건 당사자 왼쪽 (coin 소유자·일반인 / tenant 세입자 / landlord 집주인 / realtor 공인중개사 / tax 과세관청)
      right  : 사건 상대방 오른쪽 (같은 목록)
      winner : left 또는 right (없으면 환호·울음 없이 판결만)
      doc    : 승 장면에 붙는 문서 이름표 (선택)
      title_bg / tip_bg : 첫 화면·TIP 화면 배경 (선택, 위 bg 이름. 기본 도로·공원)
    hl: 강조할 짧은 단어 목록 (없으면 blog.keywords 단어)
- 에셋: reel/spr/*.png (캐릭터·소품), reel/bg/*.jpg (배경), fonts/NotoSansCJKkr-*.otf
- 음악·효과음은 코드로 합성(저작권 없음). ffmpeg 필요.
- 목소리 설명(12-04): 환경변수 GOOGLE_TTS_KEY 가 있으면 Google Cloud Text-to-Speech 로 제목·기·승·전·결·TIP 을 읽어 넣음.
    목소리 GOOGLE_TTS_VOICE (기본 ko-KR-Neural2-C 남자), 빠르기 GOOGLE_TTS_RATE (기본 1.1).
    장면마다 말이 끝날 때까지 화면을 늘려서(영상 약 30초) 말이 잘리지 않게 하고, 배경음악은 끝까지 작게 깔고 목소리는 크게.
    키가 없거나 실패하면 예전처럼 음악만 (20.5초).
"""
import json, sys, os, re, math, random, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
card = json.load(open(sys.argv[1], encoding='utf-8-sig')); OUT = sys.argv[2]
try:   # 12-04 사용자: 문장 끝을 '~했습니다'체로 (글씨·목소리 모두)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from polite_ko import polite, polite_tip
    card['story'] = [[k, polite(x)] for k, x in card['story']]; card['tip'] = polite_tip(card.get('tip', ''))
except Exception as e: print('::warning::존댓말 변환 건너뜀:', e)
USED = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'cards/law/used.json')
W, H, FPS, DUR = 1080, 1920, 30, 20.5
T = [0, 2.8, 5.8, 8.8, 11.8, 16.2, 20.5]; KINDS = ['title', 'gi', 'seung', 'jeon', 'gyeol', 'tip']
FR, FB = os.path.join(ROOT, 'fonts/NotoSansCJKkr-Regular.otf'), os.path.join(ROOT, 'fonts/NotoSansCJKkr-Bold.otf')
F = lambda p, s: ImageFont.truetype(p, s)
PAGE = (255, 246, 230); INK = (52, 58, 66); ACC = (236, 120, 80); SLATE = (52, 58, 66); CREAM = (250, 244, 232)
TXT = (30, 30, 30); HLC = (217, 56, 30)

# ---------- 회차 번호 (used.json 의 서로 다른 사건 수) ----------
norm = lambda s: re.sub(r'\s', '', str(s or ''))
try:
    used = json.load(open(USED, encoding='utf-8'))
except Exception:
    used = []
cases = {norm(u.get('case_no')) for u in used if u.get('case_no')} | {norm(card.get('case_no'))}
EP = card.get('no') or len(cases)

# ---------- 장면 힌트 ----------
S = card.get('scene') or {}
BGN = {'court': 0, 'apt': 1, 'aptbldg': 2, 'park': 3, 'empty': 4, 'dev': 5, 'farm': 6, 'lot': 7, 'road': 8,
       'shop': 9, 'site': 10, 'office': 11, 'aptdoor': 12,
       'villa': 13, 'bank': 14, 'oldtown': 15, 'house': 16}   # 12-04 추가: 빌라골목·은행창구·재개발구역·단독주택
BG_MAIN = BGN.get(S.get('bg'), 3)
BG_TITLE = BGN.get(S.get('title_bg'), 8)   # 첫 화면 배경 (기본: 도로)
BG_TIP = BGN.get(S.get('tip_bg'), 3)       # TIP 화면 배경 (기본: 공원)
LEFT, RIGHT = S.get('left', 'coin'), S.get('right', 'tax')
WIN = S.get('winner') if S.get('winner') in ('left', 'right') else None
# 12-07 사용자: scene 이 빠지면 결 장면에서 누가 이겼는지 안 보임 → 글에서 짐작해서 채움
_ALL = ' '.join(str(x[1]) for x in card.get('story', [])); _JEON = ' '.join(str(x[1]) for x in card.get('story', [])[2:3]); _RES = str(card.get('result') or '') + ' ' + ' '.join(str(x[1]) for x in card.get('story', [])[3:4])
if not S.get('left') and not S.get('right'):
    for kw, l, r in (('세입자|임차인|전세|보증금', 'tenant', 'landlord'), ('근저당|경매|대출|채권자|은행', 'coin', 'bank'), ('조합', 'coin', 'union'),
                     ('건설사|시행사|분양|하자', 'coin', 'builder'), ('이웃|층간|일조', 'coin', 'neighbor'), ('중개', 'coin', 'realtor')):
        if re.search(kw, _ALL): LEFT, RIGHT = l, r; break
if not S.get('bg'):
    for kw, b in (('빌라|다세대|다가구', 'villa'), ('근저당|대출|은행', 'bank'), ('재개발|재건축|정비|조합', 'oldtown'), ('단독주택|상속|증여', 'house'),
                  ('땅|토지|필지|농지|임야', 'farm'), ('상가', 'shop'), ('아파트|분양', 'aptbldg')):
        if re.search(kw, _ALL): BG_MAIN = BGN[b]; break
if WIN is None:
    lower_right = re.search(r'과세 (인정|정당)|처분 (적법|정당)|(집주인|과세관청|세무서|은행|조합|건설사|시행사|임대인|임대사업자)\S* (편|손|승소)|청구 기각|신청권 부정|원고 패소', _JEON)
    lower_left = re.search(r'(세입자|임차인|소유자|납세자|원고)\S* (편|손|승소)|처분 취소|청구 (인정|인용)|배상 인정|원고 승소', _JEON)
    if re.search('뒤집', _JEON): lower_left, lower_right = lower_right, lower_left   # '1심은 ~편, 2심에서 뒤집힘'
    if '파기' in _RES: WIN = 'right' if (lower_left and not lower_right) else 'left'
    elif '기각' in _RES: WIN = 'left' if (lower_left and not lower_right) else 'right'
    print('승패 짐작(scene.winner 없음):', WIN, LEFT, RIGHT)
NAME = {'coin': '소유자', 'tax': '과세관청', 'landlord': '집주인', 'tenant': '세입자', 'realtor': '공인중개사',
        'bank': '은행', 'union': '조합', 'builder': '건설사', 'neighbor': '이웃'}   # 12-04 추가 4명
NAME.update(S.get('names') or {})
POSE = {  # 역할별 자세 (파일 이름)
    'coin': dict(neutral='explain', doc='paper', win='cheer', lose='cry', shock='shock', think='ponder', argue='explain'),
    'tax': dict(neutral='t0', doc='t2', win='t4', lose='t5', shock='t5', think='t1', argue='t3'),
    'landlord': dict(neutral='l0', doc='l4', win='l1', lose='l2', shock='l2', think='l4', argue='l3'),
    'tenant': dict(neutral='n0', doc='n4', win='n1', lose='n2', shock='n3', think='n4', argue='n3'),
    'realtor': dict(neutral='r0', doc='r1', win='r0', lose='r4', shock='r4', think='r2', argue='r1'),
}
for _r, _p in (('bank', 'b'), ('union', 'u'), ('builder', 'c'), ('neighbor', 'e')):   # 0기본 1서류 2이김 3짐 4놀람 5반박
    POSE[_r] = dict(neutral=_p + '0', doc=_p + '1', win=_p + '2', lose=_p + '3', shock=_p + '4', think=_p + '1', argue=_p + '5')
HGT = {'coin': 330, 'tax': 440, 'landlord': 440, 'tenant': 440, 'realtor': 440, 'bank': 440, 'union': 440, 'builder': 440, 'neighbor': 440}
PROPS = ('gavel', 'contract', 'blueprint', 'seizure', 'calc', 'crackhouse')   # scene.prop → reel/spr/x_<이름>.png (기 화면)
for r in (LEFT, RIGHT):
    if r not in POSE: sys.exit(f'알 수 없는 역할: {r}')

# ---------- 에셋 ----------
_cache = {}
def spr(n):
    if n not in _cache: _cache[n] = Image.open(os.path.join(HERE, 'spr', n + '.png')).convert('RGBA')
    return _cache[n]
BGI = {}
def bg(n):
    if n not in BGI: BGI[n] = Image.open(os.path.join(HERE, 'bg', f'bg{n}.jpg')).convert('RGB')
    return BGI[n]
HEAD = {}
def head(n):
    if n not in HEAD:
        al = np.array(spr(n).split()[3]); top = al[:int(al.shape[0] * 0.45)]; cols = np.where(top.sum(axis=0) > 0)[0]
        HEAD[n] = cols.mean() / al.shape[1]
    return HEAD[n]
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3

def blit(hi, name, cx, th, dy=0, anch=0.5, feet=812, flip=False):
    im = spr(name); w = int(im.width * th / im.height); sp = im.resize((w, th), Image.LANCZOS); sp = sp.transpose(Image.FLIP_LEFT_RIGHT) if flip else sp
    sh = Image.new('RGBA', hi.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - w * 0.3 + (0.5 - anch) * w, feet - 10, cx + w * 0.3 + (0.5 - anch) * w, feet + 14), fill=(40, 60, 40, 90))
    hi.paste(sh, (0, 0), sh); hi.paste(sp, (int(cx - anch * w), int(feet - th + dy)), sp)

def role_blit(hi, role, mood, cx, bob, scale=1.0):
    nm = POSE[role][mood]; blit(hi, nm, cx, int(HGT[role] * scale), bob, flip=(role == 'tax' and role == RIGHT and LEFT != RIGHT and nm != 't2'))

def wrap(d, t, f, mw):
    L, c = [], ''
    for w in t.split(' '):
        n = (c + ' ' + w).strip()
        if d.textlength(n, font=f) > mw and c: L.append(c); c = w
        else: c = n
    if c: L.append(c)
    return L

HL = card.get('hl') or [w for k in (card.get('blog') or {}).get('keywords', []) for w in str(k).split()]
def draw_hl(d, x, y, line, f, base, center=False, width=0):
    ws = line.split(' '); sp = d.textlength(' ', font=f); tot = sum(d.textlength(w, font=f) for w in ws) + sp * (len(ws) - 1)
    if center: x = x + (width - tot) / 2
    for w in ws:
        d.text((x, y), w, font=f, fill=HLC if any(h and h in w for h in HL) else base); x += d.textlength(w, font=f) + sp

def pixbox(d, x0, y0, x1, y1, p=6):
    def notch(x0, y0, x1, y1, c):
        d.rectangle((x0 + p, y0, x1 - p, y1), fill=c); d.rectangle((x0, y0 + p, x1, y1 - p), fill=c)
    notch(x0, y0, x1, y1, (44, 34, 30)); notch(x0 + p, y0 + p, x1 - p, y1 - p, (255, 253, 245))
    notch(x0 + p * 2, y0 + p * 2, x1 - p * 2, y1 - p * 2, (236, 222, 190)); notch(x0 + p * 2 + 4, y0 + p * 2 + 4, x1 - p * 2 - 4, y1 - p * 2 - 4, (255, 253, 245))

def tags(img, items):
    d = ImageDraw.Draw(img); f = F(FB, 30)
    for txt, x, y, c in items:
        w = d.textlength(txt, font=f) + 34; X = x - w / 2
        d.rounded_rectangle((X, y + 270, X + w, y + 270 + 50), 14, fill=c); d.text((X + 17, y + 270 + 6), txt, font=f, fill=(255, 255, 255))

# ---------- 장면 ----------
def scene(kind, tl, t):
    hi = bg({'title': BG_TITLE, 'gi': BG_MAIN, 'seung': BG_MAIN, 'jeon': 0, 'gyeol': 0, 'tip': BG_TIP}[kind]).copy(); tg = []
    bob = -int(5 * math.sin(t * 5) ** 2); sl = lambda a, b, dur=0.5: a + (b - a) * ease(tl / dur)
    if kind == 'title':
        cx = -110 + min(tl / 1.8, 1) * 510
        if tl < 1.8:
            nm = 'w%d' % (int(t * 10) % 6); im = spr(nm); blit(hi, nm, cx, int(im.height * 400 / 540), -abs(int(math.sin(t * 10) * 4)), head(nm))
        else: blit(hi, 'wave', cx, 400, bob)
    elif kind == 'gi':
        if S.get('prop') in PROPS:
            blit(hi, 'paper', 330, 400, bob); blit(hi, 'x_' + S['prop'], 780, 250, -bob)
        else: blit(hi, 'paper', 400, 400, bob)
    elif kind == 'seung':
        role_blit(hi, LEFT, 'shock', sl(-150, 250), bob, 1.0 if LEFT != 'coin' else 1.03)
        role_blit(hi, RIGHT, 'doc', sl(1250, 800), bob, 1.0 if RIGHT != 'coin' else 1.0)
        tg = [(NAME[RIGHT], 800, 198, (80, 100, 160))] + ([(S['doc'], 800, 262, (220, 80, 80))] if S.get('doc') else [])
    elif kind == 'jeon':
        role_blit(hi, LEFT, 'argue', sl(-200, 215), bob, 0.9 if LEFT != 'coin' else 1.0)
        blit(hi, 'j1' if tl < 1.5 else 'j2', 540, 430, bob)
        role_blit(hi, RIGHT, 'neutral', sl(1300, 880), bob, 1.0 if RIGHT != 'coin' else 1.0)
        tg = [(NAME[LEFT] + ' 주장', 215, 270, (150, 100, 60)), ('판사', 540, 290, (70, 70, 90)), (NAME[RIGHT], 880, 280, (80, 100, 160))]
    elif kind == 'gyeol':
        strike = tl >= 0.7
        lm = rm = 'neutral'
        if strike and WIN: lm, rm = ('win', 'lose') if WIN == 'left' else ('lose', 'win')
        lx = 170 if strike else sl(-150, 170)
        role_blit(hi, LEFT, lm, lx, -abs(int(math.sin(t * 8) * 18)) if lm == 'win' else (0 if strike else bob), 0.84 if LEFT != 'coin' else 0.94)
        blit(hi, 'j3' if strike else 'j0', 520, 430, bob if not strike else 0)
        role_blit(hi, RIGHT, rm, 870, -abs(int(math.sin(t * 8) * 18)) if rm == 'win' else 0, 0.95 if RIGHT != 'coin' else 0.94)
        d = ImageDraw.Draw(hi)
        if strike:
            if WIN:
                rnd = random.Random(3)
                for k in range(60):
                    x = rnd.randint(0, 1080); y = int((rnd.random() * 900 + (tl - 0.7) * 260 * (0.6 + rnd.random())) % 896)
                    d.rectangle((x, y, x + 8, y + 8), fill=rnd.choice([(255, 90, 90), (255, 200, 60), (90, 170, 255), (120, 220, 120)]))
            if tl < 1.4:
                f = F(FB, 110); sc = '탕!'; d.text((520 - d.textlength(sc, font=f) / 2, 150), sc, font=f, fill=(255, 90, 60), stroke_width=6, stroke_fill=(255, 255, 255))
            tg = [(card.get('result') or '판결', 520, 300, (60, 60, 70))]
            if WIN:
                wx, lx2 = (170, 870) if WIN == 'left' else (870, 170)
                wr, lr = (LEFT, RIGHT) if WIN == 'left' else (RIGHT, LEFT)
                tg += [(NAME[wr] + ' 승!', wx, 300, (220, 80, 80)), (NAME[lr] + ' 패소', lx2, 330, (110, 110, 120))]
    else:
        blit(hi, 'explain', 540, 360, bob)
        d = ImageDraw.Draw(hi); by = 170 - abs(math.sin(t * 4)) * 14
        d.ellipse((560, by, 620, by + 60), fill=(255, 225, 80)); d.rectangle((575, by + 60, 605, by + 74), fill=(160, 160, 160))
        for k in range(6):
            ang = t * 2 + k; xx = 590 + math.cos(ang) * 110; yy = by + 30 + math.sin(ang) * 80; d.rectangle((xx, yy, xx + 8, yy + 8), fill=(255, 235, 130))
    return hi, tg

st = card['story']
def render(t):
    img = Image.new('RGB', (W, H), PAGE); d = ImageDraw.Draw(img)
    i = max(k for k in range(6) if T[k] <= t); tl = t - T[i]; kind = KINDS[i]
    hi, tg = scene(kind, tl, t); img.paste(hi, (0, 270)); tags(img, tg); d = ImageDraw.Draw(img)
    fh = F(FB, 38); hs = '@data_jaetech'; d.text(((W - d.textlength(hs, font=fh)) / 2, 112), hs, font=fh, fill=INK)
    fb = F(FB, 44); bt = '부동산 판례 #%s' % EP; bw = d.textlength(bt, font=fb) + 72
    d.rounded_rectangle(((W - bw) / 2, 178, (W + bw) / 2, 252), 37, fill=SLATE); d.text(((W - bw) / 2 + 36, 186), bt, font=fb, fill=CREAM)
    l1 = (card.get('court_date') or '') + ' 선고 · 대법원 ' + (card.get('result') or ''); l2 = '법률 자문 아님 · 데이터로 보는 재테크'
    pw = max(d.textlength(l1, font=F(FR, 28)), d.textlength(l2, font=F(FR, 24))) + 44
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).rounded_rectangle((40, 280, 40 + pw, 380), 28, fill=(255, 255, 255, 190)); img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img); d.text((62, 292), l1, font=F(FR, 28), fill=(40, 48, 64)); d.text((62, 336), l2, font=F(FR, 24), fill=(60, 70, 88))
    fade = min(1, tl / 0.35); dy = int((1 - fade) * 20); BX0, BX1, BY0, BY1 = 100, 890, 1190, 1530
    pixbox(d, BX0, BY0 + dy, BX1, BY1)
    if kind == 'title':
        y = 1250 + dy
        for l in card['title'].split('\n'):
            f = F(FB, 62); draw_hl(d, BX0, y, l, f, TXT, True, BX1 - BX0); y += 96
    elif kind == 'tip':
        f = F(FB, 38); d.text((BX0 + (BX1 - BX0 - d.textlength('TIP', font=f)) / 2, 1235 + dy), 'TIP', font=f, fill=(200, 90, 40))
        y = 1295 + dy; f = F(FB, 48)
        for l in wrap(d, card['tip'], f, 720): draw_hl(d, BX0, y, l, f, TXT, True, BX1 - BX0); y += 72
        f = F(FR, 32); draw_hl(d, BX0, y + 20, card.get('one_line') or '', f, (96, 84, 72), True, BX1 - BX0)
    else:
        lab, txt = st[{'gi': 0, 'seung': 1, 'jeon': 2, 'gyeol': 3}[kind]]
        d.ellipse((BX0 + 30, 1235 + dy, BX0 + 106, 1311 + dy), fill=ACC); f = F(FB, 46); d.text((BX0 + 68 - f.getlength(lab) / 2, 1243 + dy), lab, font=f, fill=(255, 255, 255))
        y = 1240 + dy; f = F(FR, 46)
        for l in wrap(d, txt, f, 600): draw_hl(d, BX0 + 130, y, l, f, TXT); y += 74
    return img

# ---------- 음악·효과음 ----------
def make_audio(path):
    sr = 44100; n = int(sr * DUR); tt = np.arange(n) / sr; beat = 0.5; m = np.zeros(n)
    def pluck(t0, note, vel=1.0, dec=0.45):
        i = int(t0 * sr)
        if i >= n: return
        L = min(int(1.2 * sr), n - i); x = np.arange(L) / sr; f = 440 * 2 ** ((note - 69) / 12)
        w = (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 9) + 0.15 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 14)) * np.exp(-x / dec)
        w[:200] *= np.arange(200) / 200; m[i:i + L] += w * vel
    prog = [(48, [60, 64, 67, 72]), (55, [59, 62, 67, 71]), (57, [60, 64, 69, 72]), (53, [60, 65, 69, 72])]
    for bar in range(int(DUR / (4 * beat)) + 1):
        root, arp = prog[bar % 4]; t0 = bar * 4 * beat
        pluck(t0, root - 12, 0.9, 0.9); pluck(t0 + 2 * beat, root - 12, 0.7, 0.9)
        for k in range(8): pluck(t0 + k * beat / 2, arp[[0, 1, 2, 3, 2, 1, 2, 3][k]], 0.55 if k % 2 == 0 else 0.4)
        for k in range(8):
            i = int((t0 + k * beat / 2 + (beat / 4 if k % 2 else 0)) * sr)
            if i + 1500 < n: m[i:i + 1500] += np.random.RandomState(k).randn(1500) * np.exp(-np.arange(1500) / 250) * 0.08
    m *= np.minimum(1, np.minimum(tt / 1.0, (DUR - tt) / 2.0)); m = m / np.abs(m).max() * 0.6
    dl = np.zeros(n); k = int(0.18 * sr); dl[k:] += m[:-k] * 0.25; m = m + dl; m = m / np.abs(m).max() * 0.6
    def addsfx(t0, freqs, dur=0.35, kind='bell', vol=0.5):
        i = int(t0 * sr); L = int(dur * sr)
        if i + L >= n: return
        for k, f in enumerate(freqs):
            o = int(k * 0.08 * sr)
            if o + L >= len(m) - i: continue
            xx = np.arange(L) / sr
            if kind == 'thud': w = np.sin(2 * np.pi * (90 + 60 * np.exp(-xx * 30)) * xx) * np.exp(-xx * 14) + np.random.RandomState(1).randn(L) * 0.25 * np.exp(-xx * 40)
            elif kind == 'pop': w = np.sin(2 * np.pi * np.cumsum(500 + 900 * np.exp(-xx * 25)) / sr) * np.exp(-xx * 22)
            else: w = (np.sin(2 * np.pi * f * xx) + 0.4 * np.sin(2 * np.pi * 2.7 * f * xx) * np.exp(-xx * 10)) * np.exp(-xx * 7)
            m[i + o:i + o + L] += w[:L] * vol
    for t0 in T[:5]: addsfx(t0 + 0.02, [0], 0.2, 'pop', 0.45)
    addsfx(T[4] + 0.7, [0], 0.4, 'thud', 0.9)
    if WIN: addsfx(T[4] + 0.9, [1047, 1319, 1568, 2093], 0.7, 'bell', 0.35)
    addsfx(T[5] + 0.05, [1568, 2093], 0.7, 'bell', 0.3)
    m = m / np.abs(m).max() * 0.6
    if NARR:   # 12-04 사용자: 배경음악은 처음부터 끝까지 작게 이어지고, 목소리는 크게
        v = np.zeros(n)
        for t0, a in NARR:
            i = int(t0 * sr); L = min(len(a), n - i)
            if L > 0: v[i:i + L] += a[:L]
        v = v / (np.abs(v).max() or 1) * 0.6        # 12-04 사용자: 목소리가 너무 커서 낮춤 (억지 증폭 없앰)
        m = m / (np.abs(m).max() or 1) * 0.14 + v    # 음악은 늘 14% 크기로 잔잔하게
        m = np.clip(m, -0.99, 0.99)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((m * 32767).astype(np.int16).tobytes())

# ---------- 목소리 설명 (Google TTS, 12-04) ----------
NARR = []   # (시작 초, 소리 배열)
# 12-04 사용자: 더 자연스러운 목소리 → Chirp 3 HD 남자(Charon). 예전 Neural2-C 는 기계 느낌
VOICE = os.environ.get('GOOGLE_TTS_VOICE') or 'ko-KR-Chirp3-HD-Charon'
def tts(text):
    import base64, urllib.request
    body = {'input': {'text': text},
            'voice': {'languageCode': 'ko-KR', 'name': VOICE},
            'audioConfig': {'audioEncoding': 'LINEAR16', 'sampleRateHertz': 44100}}
    if os.environ.get('GOOGLE_TTS_RATE'): body['audioConfig']['speakingRate'] = float(os.environ['GOOGLE_TTS_RATE'])
    req = urllib.request.Request('https://texttospeech.googleapis.com/v1/text:synthesize?key=' + os.environ['GOOGLE_TTS_KEY'],
                                 data=json.dumps(body).encode(), headers={'Content-Type': 'application/json; charset=utf-8'})
    raw = base64.b64decode(json.load(urllib.request.urlopen(req, timeout=60))['audioContent'])
    a = np.frombuffer(raw[44:], dtype=np.int16).astype(np.float64) / 32768   # WAV 머리(44바이트) 빼고
    return a

def say(t):   # 읽기 좋게 기호 정리
    t = re.sub(r'\([^)]*\)', '', str(t or '')).replace('\n', ' ').replace('·', ', ').replace('→', ', ').replace('…', ', ')
    return re.sub(r'\s+', ' ', t).strip()

if os.environ.get('GOOGLE_TTS_KEY') and os.environ.get('NARRATION', '1') != '0':
    try:
        lines = [say(card['title'])] + [say(x[1]) for x in st[:4]] + ['팁. ' + say(card.get('tip'))]
        voices = [tts(x) for x in lines]
        base = [T[k + 1] - T[k] for k in range(6)]; LEAD, TAIL = 0.25, 0.55
        seg = [max(b, LEAD + len(v) / 44100 + TAIL) for b, v in zip(base, voices)]
        T = [0]
        for x in seg: T.append(round(T[-1] + x, 2))
        DUR = T[-1] + 1.0   # 끝에 1초 여유
        NARR = [(T[k] + LEAD, voices[k]) for k in range(6)]
        print('목소리 설명 넣음:', VOICE, '· 영상 %.1f초' % DUR)
    except Exception as e:
        print('::warning::목소리 설명 실패 – 음악만 넣습니다:', str(e)[:300])
        NARR = []

wav = OUT + '.wav'; make_audio(wav)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav,
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for i in range(int(FPS * DUR)): p.stdin.write(render(i / FPS).tobytes())
p.stdin.close(); p.wait(); os.remove(wav)
print('릴스 완료:', OUT, '회차 #%s' % EP)

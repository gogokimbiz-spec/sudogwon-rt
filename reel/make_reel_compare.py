"""단지 맞대결 릴스 v2 (1080×1920 mp4) – make_cards_compare.py 와 같은 spec.json 사용.
사용법: python make_reel_compare.py spec.json out.mp4      → out.mp4 + out_thumb.png(① 제목 화면 = 썸네일)
디자인 (12-16 사용자 시안): 크림 모눈 배경 · 벽돌빨강 #B43E2B / 네이비 #284B63 / 앤틱 골드 #9C7433 · 금메달 '승'
          + 판례 릴스의 도트 요소(골드코인 캐릭터, 크림 픽셀 대화창, 도트 아파트 배경) + 격투게임식 VS·라운드·스코어
장면: ① VS 제목  ② ③ ④ ROUND 1~3 그해 최고가(높은 쪽 금메달)  ⑤ FINAL ROUND 그래프 그려지기 + 상승률  ⑥ 최종 결과
필요: ffmpeg, fonts/, reel/bg/bg1.jpg, reel/spr/{explain,cheer,shock,ponder,wave,paper}.png
"""
import os, sys, json, math, wave, random, subprocess, statistics as st
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE if os.path.isdir(os.path.join(HERE, 'fonts')) else os.path.dirname(HERE)
FONT_DIR = os.environ.get('FONT_DIR', os.path.join(ROOT, 'fonts'))
REEL = os.environ.get('REEL_DIR', HERE if os.path.isdir(os.path.join(HERE, 'spr')) else os.path.join(ROOT, 'reel'))
_fc = {}
def F(size, w='Bold'):
    k = (int(size), w)
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(FONT_DIR, f'NotoSansCJKkr-{w}.otf'), int(size))
    return _fc[k]

CREAM, GRID, CARD = (244, 241, 234), (228, 222, 210), (255, 255, 255)
INK, INK2, LINE = (35, 45, 60), (110, 116, 126), (226, 220, 208)
RED, NAVY, GOLD, GOLD2, GOLD3 = (180, 62, 43), (40, 75, 99), (156, 116, 51), (212, 170, 92), (246, 222, 160)
BROWN = (70, 50, 30)
IG = '@data_jaetech'


def eok(man):
    e, r = divmod(int(round(man)), 10000)
    return f'{e}억 {r:,}' if e and r else f'{e}억' if e else f'{r:,}만'
def eok1(man):
    if 0 < abs(man) < 10000: return f'{round(man / 100) * 100:,.0f}만'
    return f'{man / 10000:.1f}억'.replace('.0억', '억')
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def back(x):   # 살짝 튀어나왔다 들어가는 이징
    x = max(0.0, min(1.0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def josa(w, a='이', b='가'):
    c = ord(w[-1]) - 0xAC00
    return a if 0 <= c < 11172 and c % 28 else b
def ctext(d, y, s, f, fill, cx=W / 2, **kw):
    d.text((cx - d.textlength(s, font=f) / 2, y), s, font=f, fill=fill, **kw)


# ---------- 자료 ----------
spec = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]
NA, NB = spec['title_a'], spec['title_b']
A, B = sorted(spec['a']), sorted(spec['b'])
first, last = min(A[0][0], B[0][0]), max(A[-1][0], B[-1][0])
y0, y1 = int(first[:4]), int(last[:4])
yearly = (y1 - y0) >= 5

def ymax(rows):
    g = {}
    for r in rows:
        y = int(r[0][:4])
        if y not in g or r[1] > g[y][1]: g[y] = r
    return g
xa, xb = ymax(A), ymax(B)
years = sorted(set(xa) & set(xb))
if y1 - y0 >= 10: picks = [(y1 - 10, '10년 전'), (y1 - 5, '5년 전'), (y1, '지금')]
elif y1 - y0 >= 5: picks = [(y1 - 5, '5년 전'), (y1 - (y1 - y0) // 2, ''), (y1, '지금')]
else: picks = [(years[0], ''), (years[len(years) // 2], ''), (years[-1], '지금')]
picks = [(y if y in years else min(years, key=lambda v: abs(v - y)), lab) for y, lab in picks]
span_txt = spec.get('span') or (f'{y1 - y0}년간 변화' if y1 - y0 >= 5 else f"{first[2:4]}.{int(first[5:7])}~{last[2:4]}.{int(last[5:7])} 변화")
WINNER = [0 if xa[y][1] > xb[y][1] else 1 if xb[y][1] > xa[y][1] else None for y, _ in picks]
SCORE = [[sum(1 for w in WINNER[:i + 1] if w == 0), sum(1 for w in WINNER[:i + 1] if w == 1)] for i in range(3)]

def bucket(date):
    y, m = int(date[:4]), int(date[5:7]); return (y, 0) if yearly else (y, (m - 1) // 3 + 1)
def med(rows):
    g = {}
    for r in rows: g.setdefault(bucket(r[0]), []).append(r[1])
    return {k: st.median(v) for k, v in g.items()}
ma, mb = med(A), med(B)
keys = sorted(set(ma) | set(mb)); common = sorted(set(ma) & set(mb)); k0, k1 = common[0], common[-1]
rate_a, rate_b = (ma[k1] / ma[k0] - 1) * 100, (mb[k1] / mb[k0] - 1) * 100
RW = 0 if rate_a > rate_b else 1
klab = (lambda k: f"{k[0]}") if yearly else (lambda k: f"{str(k[0])[2:]}.{k[1]}Q")
g0, g1 = ma[k0] - mb[k0], ma[k1] - mb[k1]
EP = spec.get('no')

# ---------- 시간표 ----------
T_TITLE, T_ROUND, T_GRAPH, T_END = 3.2, 3.9, 8.6, 5.6   # 12-16 사용자: 결과 화면 2초 더 (숫자 다 읽고 넘어가게)
END_CTA = 2.8   # 결과 화면에서 말풍선이 댓글 유도로 바뀌는 때
G_DONE, G_TWIST = 4.6, 6.3   # 그래프 다 그려지고 상승률 카드가 뜨는 때 / 승자(반전) 발표
WIN_T = 2.1
SC = [('title', T_TITLE)] + [('round', T_ROUND)] * 3 + [('graph', T_GRAPH), ('end', T_END)]
STARTS = np.cumsum([0] + [d for _, d in SC]).tolist(); DUR = STARTS[-1]

# ---------- 에셋 ----------
_spr = {}
def spr(n, h):
    k = (n, h)
    if k not in _spr:
        im = Image.open(os.path.join(REEL, 'spr', n + '.png')).convert('RGBA')
        _spr[k] = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return _spr[k]

def coin(im, pose, cx, feet, h, t, jump=False):
    sp = spr(pose, h); bob = -abs(math.sin(t * 9)) * 26 if jump else -abs(math.sin(t * 4)) * 6
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - sp.width * 0.28, feet - 8, cx + sp.width * 0.28, feet + 12), fill=(90, 70, 40, 70))
    im.paste(sh, (0, 0), sh); im.paste(sp, (int(cx - sp.width / 2), int(feet - h + bob)), sp)

BASE = Image.new('RGB', (W, H), CREAM)
_d = ImageDraw.Draw(BASE)
for x in range(0, W, 36): _d.line((x, 0, x, H), fill=GRID, width=1)
for y in range(0, H, 36): _d.line((0, y, W, y), fill=GRID, width=1)
for x in range(0, W, 180): _d.line((x, 0, x, H), fill=(220, 212, 196), width=2)
for y in range(0, H, 180): _d.line((0, y, W, y), fill=(220, 212, 196), width=2)
APT = None
try:
    bg1 = Image.open(os.path.join(REEL, 'bg', 'bg1.jpg')).convert('RGB')
    APT = bg1.resize((W, int(bg1.height * W / bg1.width))).crop((0, 120, W, 640))
except Exception:
    pass


def pixtext(s, size, fill, stroke=None, px=5):
    """도트 글씨: 작게 그린 뒤 NEAREST 로 키움"""
    f = F(max(8, size // px), 'Black'); sw = 2 if stroke else 0
    tmp = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bb = tmp.textbbox((0, 0), s, font=f, stroke_width=sw)
    im = Image.new('RGBA', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), s, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im.resize((im.width * px, im.height * px), Image.NEAREST)


def vs_text():
    """VS 글씨: 선명한 글씨 + 갈색 테두리 + 아래 그림자 (12-16 사용자: 도트 VS 가 너무 깨져 보임)"""
    if 'vs' not in _spr:
        f = F(230, 'Black'); tmp = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
        bb = tmp.textbbox((0, 0), 'VS', font=f, stroke_width=14)
        im = Image.new('RGBA', (bb[2] - bb[0] + 50, bb[3] - bb[1] + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((20 - bb[0] + 10, 20 - bb[1] + 14), 'VS', font=f, fill=(40, 28, 18), stroke_width=14, stroke_fill=(40, 28, 18))
        d.text((20 - bb[0], 20 - bb[1]), 'VS', font=f, fill=GOLD3, stroke_width=14, stroke_fill=BROWN)
        _spr['vs'] = im
    return _spr['vs']


def pixbox(d, x0, y0, x1, y1, p=6, tail=None):
    def notch(a, b, c, e, col):
        d.rectangle((a + p, b, c - p, e), fill=col); d.rectangle((a, b + p, c, e - p), fill=col)
    notch(x0, y0, x1, y1, (44, 34, 30)); notch(x0 + p, y0 + p, x1 - p, y1 - p, (255, 253, 245))
    notch(x0 + p * 2, y0 + p * 2, x1 - p * 2, y1 - p * 2, (236, 222, 190)); notch(x0 + p * 2 + 4, y0 + p * 2 + 4, x1 - p * 2 - 4, y1 - p * 2 - 4, (255, 253, 245))
    if tail:   # 말꼬리 (왼쪽, 도트 계단)
        tx, ty = tail
        for k in range(5):
            d.rectangle((tx - (k + 1) * p * 1.6, ty + k * p, tx + 2, ty + (k + 1) * p), fill=(44, 34, 30))
            if k < 4: d.rectangle((tx - (k + 1) * p * 1.6 + p, ty + k * p, tx + 2, ty + (k + 1) * p - 1), fill=(255, 253, 245))


def talk(im, lines, t, pose='explain', y=1430, jump=False, hl=None):
    """코인 캐릭터 + 크림 픽셀 대화창. 글자는 차례로 나타남(타자 효과)"""
    d = ImageDraw.Draw(im)
    coin(im, pose, 160, y + 290, 250, t, jump)
    pixbox(d, 300, y, W - 50, y + 270, tail=(306, y + 150))
    total = sum(len(s) for s in lines); n = int(total * min(1, t / 0.7)); y2 = y + 40 + (2 - len(lines)) * 40
    for s in lines:
        shown = s[:max(0, n)]; n -= len(s)
        f = F(50); x = 345
        for part, col in split_hl(shown, hl):
            d.text((x, y2), part, font=f, fill=col); x += d.textlength(part, font=f)
        y2 += 84


def split_hl(s, hl):
    if not hl: return [(s, BROWN)]
    out, i = [], 0
    while i < len(s):
        best = None
        for w, col in hl:
            j = s.find(w, i)
            if j >= 0 and (best is None or j < best[0]): best = (j, w, col)
        if not best: out.append((s[i:], BROWN)); break
        j, w, col = best
        if j > i: out.append((s[i:j], BROWN))
        out.append((w, col)); i = j + len(w)
    return out


def medal(im, cx, cy, r, k=1.0):
    """금메달 '승' (리본 + 톱니 테두리)"""
    if r * k < 8: return
    r = r * k; lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sx, col in ((-1, RED), (1, NAVY)):   # 리본
        d.polygon([(cx + sx * r * 0.15, cy + r * 0.5), (cx + sx * r * 0.75, cy + r * 0.5), (cx + sx * r * 0.85, cy + r * 1.55),
                   (cx + sx * r * 0.5, cy + r * 1.3), (cx + sx * r * 0.25, cy + r * 1.6)], fill=col)
    n = 18
    for i in range(n):
        a = 2 * math.pi * i / n; x, y = cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9
        d.ellipse((x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2), fill=GOLD)
    d.ellipse((cx - r * 0.95, cy - r * 0.95, cx + r * 0.95, cy + r * 0.95), fill=GOLD)
    d.ellipse((cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78), fill=GOLD2)
    d.ellipse((cx - r * 0.66, cy - r * 0.66, cx + r * 0.66, cy + r * 0.66), outline=GOLD3, width=max(2, int(r * 0.05)))
    f = F(int(r * 0.85), 'Black'); s = '승'
    d.text((cx - d.textlength(s, font=f) / 2, cy - r * 0.62), s, font=f, fill=(92, 62, 20))
    d.arc((cx - r * 0.6, cy - r * 0.62, cx + r * 0.2, cy + r * 0.1), 200, 260, fill=(255, 245, 210), width=max(2, int(r * 0.06)))   # 반짝
    im.paste(lay, (0, 0), lay)


def stamp(im, cx, cy, text, t):
    """빨간 도장 '역전 승' – 크게 떨어져서 쾅 찍힘, 비스듬히, 이중 테두리, 살짝 거친 잉크"""
    if t <= 0: return
    k = 1 + 1.4 * (1 - ease(t / 0.22)); a = min(1, t / 0.12)
    f = F(72, 'Black'); tmp = ImageDraw.Draw(Image.new('RGBA', (1, 1))); tw = tmp.textlength(text, font=f)
    w, h = int(tw + 80), 150
    st_ = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(st_); col = RED + (int(235 * a),)
    d.rounded_rectangle((6, 6, w - 6, h - 6), 18, outline=col, width=10)
    d.rounded_rectangle((22, 22, w - 22, h - 22), 10, outline=col, width=4)
    d.text(((w - tw) / 2, 22), text, font=f, fill=col)
    rnd = random.Random(7); px = st_.load()
    for _ in range(int(w * h * 0.05)):   # 잉크 빠진 자국
        x, y = rnd.randrange(w), rnd.randrange(h)
        if px[x, y][3]: px[x, y] = (0, 0, 0, 0)
    st_ = st_.rotate(-12, expand=True, resample=Image.BICUBIC)
    st_ = st_.resize((max(1, int(st_.width * k)), max(1, int(st_.height * k))), Image.LANCZOS)
    im.paste(st_, (int(cx - st_.width / 2), int(cy - st_.height / 2)), st_)


def chrome(im, d):
    """위 칩 · 아래 출처/아이디 (모든 장면 공통)"""
    AREA = spec.get('area', '전용 84㎡')   # 12-16 사용자: 면적 표기 '전용 84㎡'로 통일
    chip = (f"#{EP:02d} " if EP else '') + f'단지 맞대결 · {AREA}'
    f = F(34); w = d.textlength(chip, font=f)
    d.rounded_rectangle((50, 60, 50 + w + 48, 118), 29, fill=(255, 251, 240), outline=(214, 200, 170), width=3)
    d.text((74, 64), chip, font=f, fill=BROWN)
    ctext(d, 132, IG, F(28, 'Medium'), INK2)
    d.line((50, H - 120, W - 50, H - 120), fill=(214, 204, 186), width=2)
    d.text((50, H - 100), spec['source'], font=F(26, 'Regular'), fill=INK2)
    d.text((W - 50 - d.textlength(IG, font=F(30)), H - 102), IG, font=F(30), fill=INK2)


def scoreboard(im, d, sa, sb, y=190, pulse=None, t=0):
    """격투게임식 스코어: [분당파크뷰 1] : [0 상록우성]"""
    for j, (name, s, col) in enumerate(((NA, sa, RED), (NB, sb, NAVY))):
        x0 = 60 if j == 0 else W / 2 + 40; x1 = W / 2 - 40 if j == 0 else W - 60
        d.rounded_rectangle((x0, y, x1, y + 78), 14, fill=col)
        f = F(36); nm = name
        while d.textlength(nm, font=f) > (x1 - x0) - 120 and len(nm) > 2: nm = nm[:-1]
        if j == 0: d.text((x0 + 24, y + 14), nm, font=f, fill=CARD)
        else: d.text((x1 - 24 - d.textlength(nm, font=f), y + 14), nm, font=f, fill=CARD)
        k = 1.0 + (0.35 * max(0, 1 - (t - pulse[1]) / 0.4) if pulse is not None and j == pulse[0] and t >= pulse[1] else 0)
        sf = F(int(52 * k), 'Black'); ss = str(s); cx = x1 - 50 if j == 0 else x0 + 50
        d.text((cx - d.textlength(ss, font=sf) / 2, y + 39 - 52 * k * 0.72), ss, font=sf, fill=GOLD3)
    ctext(d, y + 4, ':', F(56, 'Black'), INK)


# ---------- 장면 ----------
def corner(j):   # 12-16 사용자: 영문 RED/BLUE CORNER 대신 한글 → 단지 위치 'OO시 OO구 OO동 · 준공'
    bt = spec.get('build_a' if j == 0 else 'build_b'); loc = spec.get('loc_a' if j == 0 else 'loc_b')
    return (loc or f"{'A' if j == 0 else 'B'}단지") + (f' · {bt}년 준공' if bt else '')


def sc_title(t, still=False):
    im = BASE.copy(); d = ImageDraw.Draw(im)
    if APT is not None:
        im.paste(APT, (0, 180)); d = ImageDraw.Draw(im)
        d.rectangle((0, 180, W, 186), fill=INK); d.rectangle((0, 180 + APT.height - 6, W, 180 + APT.height), fill=INK)
    py0, py1 = 720, 1210
    e = ease(t / 0.45)
    # 왼쪽(빨강)·오른쪽(네이비) 비스듬한 판
    off = (1 - e) * 700
    d.polygon([(0 - off, py0), (W / 2 + 70 - off, py0), (W / 2 - 70 - off, py1), (0 - off, py1)], fill=RED)
    d.polygon([(W / 2 + 70 + off, py0), (W + off, py0), (W + off, py1), (W / 2 - 70 + off, py1)], fill=NAVY)
    for j, (name, col) in enumerate(((NA, RED), (NB, NAVY))):   # 격투게임처럼 왼쪽 위 / 오른쪽 아래, 이름 아래 위치·준공
        size = 104; mw = 440 if j == 0 else 470   # 오른쪽 긴 이름은 VS 와 안 겹치게 더 줄임
        while d.textlength(name, font=F(size, 'Black')) > mw and size > 56: size -= 4
        f = F(size, 'Black'); tw = d.textlength(name, font=f)
        loc = spec.get('loc_a' if j == 0 else 'loc_b') or ''; bt = spec.get('build_a' if j == 0 else 'build_b')
        ls = 34
        while loc and d.textlength(loc, font=F(ls, 'Black')) > 380 and ls > 22: ls -= 2   # VS 와 겹치지 않게
        lines = [(loc, F(ls, 'Black')), (f'{bt}년 준공' if bt else '', F(28, 'Bold'))]
        c2 = GOLD3 if j == 0 else (170, 200, 220)
        if j == 0:
            x = 50 - off; yy = py0 + 40
            d.text((x, yy), name, font=f, fill=CARD); y2 = yy + size * 1.22
            for s_, f_ in lines:
                if s_: d.text((x + 4, y2), s_, font=f_, fill=c2); y2 += f_.size * 1.3
        else:
            yy = py1 - 34 - size * 1.22 - sum(f_.size * 1.3 for s_, f_ in lines if s_)
            d.text((W - 50 - tw + off, yy), name, font=f, fill=CARD); y2 = yy + size * 1.22
            for s_, f_ in lines:
                if s_: d.text((W - 54 - d.textlength(s_, font=f_) + off, y2), s_, font=f_, fill=c2); y2 += f_.size * 1.3
    # VS 쾅
    if t > 0.5:
        k = back((t - 0.5) / 0.35); s = (2.2 - 1.2 * k) * 0.62
        vs = vs_text()
        vs = vs.resize((max(1, int(vs.width * s)), max(1, int(vs.height * s))), Image.LANCZOS)
        im.paste(vs, (int(W / 2 - vs.width / 2), int((py0 + py1) / 2 - 20 - vs.height / 2)), vs); d = ImageDraw.Draw(im)
    if t > 0.95:
        e2 = ease((t - 0.95) / 0.4); f = F(62, 'Black'); s2 = span_txt; w = d.textlength(s2, font=f)
        d.rounded_rectangle(((W - w) / 2 - 36, 1250, (W - w) / 2 - 36 + (w + 72) * e2, 1350), 18, fill=INK)
        if e2 > 0.6: ctext(d, 1258, s2, f, GOLD3)
        ctext(d, 1368, spec['sub2'], F(36, 'Medium'), INK2)
    chrome(im, d)
    if t > 1.3 or still:
        talk(im, ['10년 동안 누가', '더 올랐을까요?'], 9 if still else t - 1.3, 'wave', y=1450,
             hl=[('누가', RED), ('더 올랐을까요?', NAVY)])
    if 0.5 < t < 0.75 and not still:   # 쾅 흔들림
        a = int(14 * math.sin(t * 90)); im = im.transform(im.size, Image.AFFINE, (1, 0, a, 0, 1, -a // 2), fillcolor=CREAM)
    return im


def sc_round(i, t):
    im = BASE.copy(); d = ImageDraw.Draw(im); chrome(im, d)
    y, lab = picks[i]; win = WINNER[i]
    pre = SCORE[i - 1] if i else [0, 0]
    sc_now = SCORE[i] if t > WIN_T + 0.2 else pre
    scoreboard(im, d, sc_now[0], sc_now[1], pulse=(win, WIN_T + 0.2) if win is not None else None, t=t)
    # ROUND 도트 배지
    rb = pixtext(f'ROUND {i + 1}', 64, GOLD3, stroke=BROWN, px=4)
    k = back(t / 0.35); rb2 = rb.resize((max(1, int(rb.width * k)), max(1, int(rb.height * k))), Image.NEAREST)
    im.paste(rb2, (int(W / 2 - rb2.width / 2), int(330 - rb2.height / 2)), rb2); d = ImageDraw.Draw(im)
    head = f"{lab} · {y}년" if lab else f"{y}년"
    ctext(d, 375, head, F(70, 'Black'), INK)
    ctext(d, 468, '그해 최고가 (실거래 기준)', F(34, 'Medium'), INK2)
    prev = picks[i - 1][0] if i else None
    for j, (name, g, col) in enumerate(((NA, xa, RED), (NB, xb, NAVY))):
        r = g[y]; top = 545 + j * 410; e = ease((t - 0.15 - 0.2 * j) / 0.4)
        x0 = 70 + (1 if j else -1) * 600 * (1 - e); x1 = x0 + W - 140
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0 + 6, top + 10, x1 + 6, top + 370), 26, fill=(120, 100, 70, 40))
        im.paste(sh, (0, 0), sh); d = ImageDraw.Draw(im)
        d.rounded_rectangle((x0, top, x1, top + 360), 26, fill=CARD, outline=LINE, width=2)
        cx = (x0 + x1) / 2
        d.rounded_rectangle((cx - 130, top - 9, cx + 130, top + 9), 9, fill=col)
        ctext(d, top + 28, name, F(54, 'Black'), col, cx=cx)
        loc = spec.get('loc_a' if j == 0 else 'loc_b')
        if loc: ctext(d, top + 96, loc, F(32, 'Medium'), INK2, cx=cx)
        cnt = ease((t - 0.35 - 0.2 * j) / 1.0); v = r[1] * cnt
        ctext(d, top + (128 if loc else 112), eok(round(v / 100) * 100 if cnt < 1 else r[1]), F(116 if loc else 124, 'Black'), col, cx=cx)
        sub = f"{r[0][:4]}.{int(r[0][5:7])}.{int(r[0][8:10])} 계약 · {r[2]}층"
        if prev is not None and t > 1.5:
            diff = r[1] - g[prev][1]; sub += f"   {'▲' if diff >= 0 else '▼'}{eok1(abs(diff))}"
        ctext(d, top + 284, sub, F(36, 'Medium'), INK2, cx=cx)
    if win is not None and t > WIN_T:
        e = ease((t - WIN_T) / 0.3); lt = 545 + (1 - win) * 410
        box = (70, lt, W - 70, lt + 361); reg = im.crop(box)
        im.paste(Image.blend(reg, Image.new('RGB', reg.size, CREAM), 0.5 * e), box[:2]); d = ImageDraw.Draw(im)
        top = 545 + win * 410; col = RED if win == 0 else NAVY
        d.rounded_rectangle((64, top - 6, W - 64, top + 366), 30, outline=col, width=int(2 + 7 * e))
        medal(im, W - 120, top + 30, 72, back((t - WIN_T) / 0.4))
    # 코인 해설
    if t > WIN_T + 0.25 and win is not None:
        wn = NA if win == 0 else NB; gap = abs(xa[y][1] - xb[y][1]); col = RED if win == 0 else NAVY
        sweep = i == 2 and SCORE[2][win] == 3
        lines = [f'{wn} 승!', f'{eok(gap)} 더 높아요'] if not sweep else [f'3라운드 모두 {wn} 승!', f'지금은 {eok(gap)} 차이']
        talk(im, lines, t - WIN_T - 0.25, 'cheer' if sweep else 'explain', y=1385, jump=sweep, hl=[(wn, col), (eok(gap), col)])
    elif t > 0.6:
        talk(im, ['과연', f"{head.split(' · ')[0] if lab else str(y) + '년'} 승자는?"], t - 0.6, 'ponder', y=1385)
    return im


def sc_graph(t):
    im = BASE.copy(); d = ImageDraw.Draw(im); chrome(im, d)
    rb = pixtext('FINAL ROUND', 60, GOLD3, stroke=BROWN, px=4); k = back(t / 0.35)
    rb = rb.resize((max(1, int(rb.width * k)), max(1, int(rb.height * k))), Image.NEAREST)
    im.paste(rb, (int(W / 2 - rb.width / 2), int(215 - rb.height / 2)), rb); d = ImageDraw.Draw(im)
    ctext(d, 262, f"{y1 - y0}년 상승률 대결" if yearly else '상승률 대결', F(70, 'Black'), INK)
    ctext(d, 356, f"{'연도별' if yearly else '분기별'} 중앙값 흐름", F(34, 'Medium'), INK2)
    cx0, cy0, cx1, cy1 = 60, 420, W - 60, 1090
    d.rounded_rectangle((cx0, cy0, cx1, cy1), 26, fill=CARD, outline=LINE, width=2)
    gx0, gx1, gy0, gy1 = 200, W - 110, 520, 990
    allv = list(ma.values()) + list(mb.values())
    lo, hi = min(allv), max(allv)
    step = next(x for x in (5000, 10000, 20000, 50000, 100000) if (hi - lo) / x <= 5)
    lo = (int(lo) // step) * step; hi = ((int(hi) + step - 1) // step) * step
    if hi == lo: hi += step
    X = lambda kk: gx0 + (gx1 - gx0) * keys.index(kk) / max(1, len(keys) - 1)
    Y = lambda p: gy1 - (gy1 - gy0) * (p - lo) / (hi - lo)
    v = lo
    while v <= hi:
        d.line((gx0, Y(v), gx1, Y(v)), fill=LINE, width=2)
        s = eok1(v) if v else '0'; d.text((gx0 - 20 - d.textlength(s, font=F(30, 'Medium')), Y(v) - 20), s, font=F(30, 'Medium'), fill=INK2); v += step
    every = max(1, (len(keys) + 4) // 5)
    for i, kk in enumerate(keys):
        if (i % every == 0 and len(keys) - 1 - i >= every * 0.6) or i == len(keys) - 1:
            s = klab(kk); d.text((X(kk) - d.textlength(s, font=F(30, 'Medium')) / 2, gy1 + 18), s, font=F(30, 'Medium'), fill=INK2)
    lx = gx0
    for name, col in ((NA, RED), (NB, NAVY)):
        d.rounded_rectangle((lx, 462, lx + 40, 478), 8, fill=col); d.text((lx + 52, 446), name, font=F(34), fill=INK)
        lx += 52 + d.textlength(name, font=F(34)) + 46
    p = ease(t / 4.6) if t < 4.6 else 1.0
    xcut = gx0 + (gx1 - gx0) * p
    for m, col in ((ma, RED), (mb, NAVY)):
        pts = [(X(kk), Y(m[kk])) for kk in keys if kk in m]
        shown = [pts[0]] if pts[0][0] <= xcut else []
        for (xa_, ya_), (xb_, yb_) in zip(pts, pts[1:]):
            if xb_ <= xcut: shown.append((xb_, yb_))
            elif xa_ < xcut:
                f_ = (xcut - xa_) / (xb_ - xa_); shown.append((xcut, ya_ + (yb_ - ya_) * f_)); break
            else: break
        if len(shown) > 1: d.line(shown, fill=col, width=9, joint='curve')
        for x, y in pts:
            if x <= xcut: d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=col, outline=CARD, width=4)
        if shown and p < 1:
            x, y = shown[-1]; d.rectangle((x - 12, y - 12, x + 12, y + 12), fill=GOLD3, outline=BROWN, width=3)   # 도트 펜 끝
    if t > G_DONE:
        e = ease((t - G_DONE) / 0.5); top = 1120 + 40 * (1 - e)
        for j, (name, rate, col) in enumerate(((NA, rate_a, RED), (NB, rate_b, NAVY))):
            x0 = 60 + j * 490; x1 = x0 + 470
            d.rounded_rectangle((x0, top, x1, top + 200), 24, fill=CARD, outline=col, width=5 if j == RW and t > G_TWIST else 2)
            ctext(d, top + 24, name, F(38), INK, cx=(x0 + x1) / 2)
            s = f"{'+' if rate >= 0 else ''}{rate:.1f}%"; ctext(d, top + 74, s, F(86, 'Black'), col, cx=(x0 + x1) / 2)
        if t > G_TWIST: medal(im, (60 + RW * 490) + 455, top + 4, 46, back((t - G_TWIST) / 0.4))
        d = ImageDraw.Draw(im)
    if G_DONE <= t < G_TWIST:   # 12-16 사용자: 그래프가 끝나면 바로 다음 말로
        talk(im, ['그런데', f"{f'{y1 - y0}년 ' if yearly else ''}상승률을 보면?"], t - G_DONE, 'ponder', y=1385, hl=[('상승률', GOLD)])
    elif t < G_DONE:
        talk(im, ['가격은 계속', f'{NA if SCORE[2][0] >= SCORE[2][1] else NB}{josa(NA if SCORE[2][0] >= SCORE[2][1] else NB)} 앞섰는데…'], t - 0.5, 'ponder', y=1385)
    else:
        rn = NA if RW == 0 else NB; col = RED if RW == 0 else NAVY
        twist = SCORE[2][RW] < SCORE[2][1 - RW]
        talk(im, [f"{'반전! ' if twist else ''}상승률은 {rn} 승!", f'격차 {eok1(abs(g0))} → {eok1(abs(g1))}'], t - G_TWIST, 'shock' if twist else 'cheer', y=1385,
             hl=[(rn, col), ('반전!', GOLD)])
    return im


def sc_end(t):
    im = BASE.copy(); d = ImageDraw.Draw(im); chrome(im, d)
    rb = pixtext('RESULT', 72, GOLD3, stroke=BROWN, px=4); k = back(t / 0.35)
    rb = rb.resize((max(1, int(rb.width * k)), max(1, int(rb.height * k))), Image.NEAREST)
    im.paste(rb, (int(W / 2 - rb.width / 2), int(250 - rb.height / 2)), rb); d = ImageDraw.Draw(im)
    pw = 0 if SCORE[2][0] > SCORE[2][1] else 1 if SCORE[2][1] > SCORE[2][0] else None
    rows = [('가격 대결', f'{SCORE[2][0]} : {SCORE[2][1]}', pw), (f'{y1 - y0}년 상승률' if yearly else '상승률', f'{rate_a:+.0f}% vs {rate_b:+.0f}%', RW)]
    for j, (lab, val, w) in enumerate(rows):
        e = ease((t - 0.2 - 0.35 * j) / 0.4); top = 360 + j * 330; x0 = 70 - 700 * (1 - e)
        d.rounded_rectangle((x0, top, x0 + W - 140, top + 290), 26, fill=CARD, outline=LINE, width=2)
        d.text((x0 + 44, top + 30), lab, font=F(40), fill=INK2)
        d.text((x0 + 44, top + 84), val, font=F(64, 'Black'), fill=INK)
        if w is not None:
            wn = NA if w == 0 else NB; col = RED if w == 0 else NAVY
            d.text((x0 + 44, top + 182), f'{wn} 승', font=F(54, 'Black'), fill=col)
            twist = j == 1 and pw is not None and pw != w
            if t > 0.6 + 0.35 * j:
                if twist: stamp(im, x0 + W - 140 - 165, top + 185, '역전 승', (t - 0.6 - 0.35 * j))
                else: medal(im, x0 + W - 140 - 120, top + 130, 70, back((t - 0.6 - 0.35 * j) / 0.4))
                d = ImageDraw.Draw(im)
    if t > 1.2:
        s = '저장해 두고 다음 맞대결도 확인하세요'; f = F(42); w = d.textlength(s, font=f)
        d.rounded_rectangle(((W - w) / 2 - 40, 1060, (W + w) / 2 + 40, 1156), 18, fill=GOLD); ctext(d, 1078, s, f, CARD)
    if t < END_CTA:
        if pw is not None and pw != RW: talk(im, ['비싼 쪽이 꼭', '더 오르는 건 아니네요!'], t - 0.3, 'cheer', y=1385, jump=True, hl=[('더 오르는 건', NAVY)])
        else:
            wn = NA if RW == 0 else NB
            talk(im, [f'{wn}{josa(wn)}', '가격도 상승률도 승!'], t - 0.3, 'cheer', y=1385, jump=True, hl=[(wn, RED if RW == 0 else NAVY)])
    else:   # 댓글 유도
        talk(im, ['다음 맞대결 원하는 단지를', '댓글로 남겨주세요!'], t - END_CTA, 'wave', y=1385, hl=[('댓글', GOLD)])
    rnd = random.Random(5)
    for kq in range(36):   # 도트 꽃가루 (위쪽만)
        x = rnd.randint(0, W); yy = (rnd.random() * 340 + t * 260 * (0.6 + rnd.random())) % 340
        d.rectangle((x, yy, x + 12, yy + 12), fill=rnd.choice([RED, NAVY, GOLD2, GOLD3]))
    return im


def render(t):
    for idx, ((kind, dur), s0) in enumerate(zip(SC, STARTS)):
        if t < s0 + dur or idx == len(SC) - 1:
            lt = t - s0
            if kind == 'title': return sc_title(lt)
            if kind == 'round': return sc_round(idx - 1, lt)
            if kind == 'graph': return sc_graph(lt)
            return sc_end(lt)


def make_audio(path):   # 배경음 = 1차 릴스(판례 릴스와 같은 잔잔한 피아노 아르페지오) + 효과음(쾅·뿅·딩)
    sr = 44100; n = int(sr * DUR); tt = np.arange(n) / sr; beat = 0.5; m = np.zeros(n)
    def pluck(t0, note, vel=1.0, dec=0.45):
        i = int(t0 * sr)
        if i >= n: return
        L = min(int(1.2 * sr), n - i); x = np.arange(L) / sr; f = 440 * 2 ** ((note - 69) / 12)
        w = (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 9)) * np.exp(-x / dec)
        w[:200] *= np.arange(200) / 200; m[i:i + L] += w * vel
    prog = [(48, [60, 64, 67, 72]), (55, [59, 62, 67, 71]), (57, [60, 64, 69, 72]), (53, [60, 65, 69, 72])]
    for bar in range(int(DUR / (4 * beat)) + 1):
        root, arp = prog[bar % 4]; t0 = bar * 4 * beat
        pluck(t0, root - 12, 0.9, 0.9); pluck(t0 + 2 * beat, root - 12, 0.7, 0.9)
        for kk in range(8): pluck(t0 + kk * beat / 2, arp[[0, 1, 2, 3, 2, 1, 2, 3][kk]], 0.5 if kk % 2 == 0 else 0.35)
    m *= np.minimum(1, np.minimum(tt / 1.0, (DUR - tt) / 1.5)); m = m / np.abs(m).max() * 0.35
    def sfx(t0, kind, vol=0.6):
        i = int(t0 * sr); L = min(int(0.5 * sr), n - i)
        if L <= 0: return
        xx = np.arange(L) / sr
        if kind == 'thud': w = np.sin(2 * np.pi * (70 + 90 * np.exp(-xx * 25)) * xx) * np.exp(-xx * 9) + np.random.RandomState(1).randn(L) * 0.3 * np.exp(-xx * 30)
        elif kind == 'pop': w = np.sin(2 * np.pi * np.cumsum(500 + 900 * np.exp(-xx * 25)) / sr) * np.exp(-xx * 22)
        elif kind == 'tick':   # 숫자 올라갈 때 틱
            L = min(int(0.03 * sr), L); xx = xx[:L]; w = np.sin(2 * np.pi * 2400 * xx) * np.exp(-xx * 180)
        elif kind == 'stamp':   # 메달 꽂힐 때 탁
            w = np.sin(2 * np.pi * (180 + 120 * np.exp(-xx * 40)) * xx) * np.exp(-xx * 28) + np.random.RandomState(3).randn(L) * 0.25 * np.exp(-xx * 60)
        else: w = sum(np.sin(2 * np.pi * f * xx) * np.exp(-xx * 6) for f in (1046, 1318, 1568)) / 2   # ding
        m[i:i + L] += w * vol
    sfx(0.5, 'thud', 0.9)
    for j in range(3):
        s0 = STARTS[1 + j]; sfx(s0 + 0.05, 'pop'); sfx(s0 + 0.2, 'pop', 0.4); sfx(s0 + 0.4, 'pop', 0.4)
        for c in range(2):   # 두 카드 숫자 카운트업 틱틱 (카드마다 1초)
            tt0 = s0 + 0.35 + 0.2 * c; kq = 0
            while kq * 0.07 < 0.95: sfx(tt0 + kq * 0.07, 'tick', 0.22); kq += 1
        sfx(s0 + WIN_T, 'stamp', 0.7); sfx(s0 + WIN_T + 0.04, 'ding', 0.55)
    sfx(STARTS[4] + 0.05, 'pop'); sfx(STARTS[4] + G_DONE, 'pop', 0.5); sfx(STARTS[4] + G_TWIST, 'thud', 0.8); sfx(STARTS[4] + G_TWIST + 0.05, 'stamp', 0.6); sfx(STARTS[4] + G_TWIST + 0.08, 'ding', 0.6)
    sfx(STARTS[5] + 0.6, 'stamp', 0.6); sfx(STARTS[5] + 0.64, 'ding', 0.5); sfx(STARTS[5] + END_CTA, 'pop', 0.5); sfx(STARTS[5] + 0.95 + 0.2, 'thud', 0.8)   # 두 번째 칸: 역전 도장 쾅
    m = np.clip(m, -0.99, 0.99)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((m * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    sc_title(T_TITLE, still=True).save(os.path.splitext(OUT)[0] + '_thumb.png')   # 썸네일 = ① 제목 화면 (완성 상태)
    wav = OUT + '.wav'; make_audio(wav)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
                          '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(render(i / FPS).convert('RGB').tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print(f'{OUT} {DUR:.1f}초, 라운드 {picks}, 승자 {WINNER}, 점수 {SCORE[2]}, 상승률 {rate_a:.1f}% / {rate_b:.1f}%')

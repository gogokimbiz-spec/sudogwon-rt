"""단지 맞대결 요약 카드 (1080×1350, 4:5) – 릴스(reel/make_reel_compare.py)와 같은 spec.json · 같은 디자인.
사용법: python make_cards_compare.py spec.json out.png
디자인 (12-16 사용자): 크림 모눈 배경 #F4F1EA · 브릭 레드 #B43E2B / 딥 네이비 #284B63 / 앤틱 골드 #9C7433,
          노란 계정 상자 대신 위·아래 은은한 계정명 + 옅은 워터마크. 면적 표기는 '전용 84㎡'로 통일(spec.area).
spec = {"title_a","title_b","build_a","build_b","where":"성남 분당구 정자동","area":"전용 84㎡","no":5,
        "a":[[계약일, 거래가(만원), 층], ...], "b":[...], "source":"국토교통부 실거래가 · 해제 거래 제외"}
- 기간이 5년 넘으면 연도별, 아니면 분기별 중앙값 (부드러운 선) + 개별 거래 점
- 상승률·가격 차이는 두 단지가 모두 거래가 있는 첫 구간 → 마지막 구간 중앙값
"""
import os, sys, json, math, statistics as st
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.environ.get('FONT_DIR', os.path.join(HERE, 'fonts'))
_fc = {}
def F(size, w='Bold'):
    k = (int(size), w)
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(FONT_DIR, f'NotoSansCJKkr-{w}.otf'), int(size))
    return _fc[k]

CREAM, GRID, GRID2, CARD = (244, 241, 234), (230, 224, 212), (221, 213, 198), (255, 255, 255)
INK, INK2, LINE = (35, 45, 60), (105, 112, 122), (226, 220, 208)
RED, NAVY, GOLD, GOLD2, GOLD3, BROWN = (180, 62, 43), (40, 75, 99), (156, 116, 51), (212, 170, 92), (246, 222, 160), (70, 50, 30)
IG, BRAND = '@data_jaetech', '데이터로 보는 재테크'


def eok(man):
    e, r = divmod(int(round(man)), 10000)
    return f'{e}억 {r:,}' if e and r else f'{e}억' if e else f'{r:,}만'
def eok1(man):
    if 0 < abs(man) < 10000: return f'{round(man / 100) * 100:,.0f}만'
    return f'{man / 10000:.1f}억'.replace('.0억', '억')
def josa(w, a='이', b='가'):
    c = ord(w[-1]) - 0xAC00
    return a if 0 <= c < 11172 and c % 28 else b


def spline(pts, n=16):   # Catmull-Rom – 점을 지나는 부드러운 선
    if len(pts) < 3: return pts
    P = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1]); return out


def medal(im, cx, cy, r):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sx, col in ((-1, RED), (1, NAVY)):
        d.polygon([(cx + sx * r * 0.15, cy + r * 0.5), (cx + sx * r * 0.75, cy + r * 0.5), (cx + sx * r * 0.85, cy + r * 1.55),
                   (cx + sx * r * 0.5, cy + r * 1.3), (cx + sx * r * 0.25, cy + r * 1.6)], fill=col)
    for i in range(18):
        a = 2 * math.pi * i / 18; x, y = cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9
        d.ellipse((x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2), fill=GOLD)
    d.ellipse((cx - r * 0.95, cy - r * 0.95, cx + r * 0.95, cy + r * 0.95), fill=GOLD)
    d.ellipse((cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78), fill=GOLD2)
    f = F(int(r * 0.85), 'Black'); d.text((cx - d.textlength('승', font=f) / 2, cy - r * 0.62), '승', font=f, fill=(92, 62, 20))
    im.paste(lay, (0, 0), lay)


def base():
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    for x in range(0, W, 30): d.line((x, 0, x, H), fill=GRID)
    for y in range(0, H, 30): d.line((0, y, W, y), fill=GRID)
    for x in range(0, W, 150): d.line((x, 0, x, H), fill=GRID2, width=2)
    for y in range(0, H, 150): d.line((0, y, W, y), fill=GRID2, width=2)
    return im


def watermark(im, alpha=22):
    f = F(60, 'Black'); tmp = ImageDraw.Draw(Image.new('RGBA', (1, 1))); tw = int(tmp.textlength(IG, font=f)) + 30
    tile = Image.new('RGBA', (tw, 96), (0, 0, 0, 0)); ImageDraw.Draw(tile).text((15, 6), IG, font=f, fill=INK + (alpha,))
    tile = tile.rotate(22, expand=True, resample=Image.BICUBIC)
    for cx, cy in ((330, 800), (790, 950)):
        im.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)


def main(spec, out):
    NA, NB = spec['title_a'], spec['title_b']; AREA = spec.get('area', '전용 84㎡')
    A, B = sorted(spec['a']), sorted(spec['b'])
    first, last = min(A[0][0], B[0][0]), max(A[-1][0], B[-1][0])
    y0, y1 = int(first[:4]), int(last[:4]); yearly = (y1 - y0) >= 5
    def bucket(date):
        y, m = int(date[:4]), int(date[5:7]); return (y, 0) if yearly else (y, (m - 1) // 3 + 1)
    def med(rows):
        g = {}
        for r in rows: g.setdefault(bucket(r[0]), []).append(r[1])
        return {k: st.median(v) for k, v in g.items()}
    ma, mb = med(A), med(B)
    keys = sorted(set(ma) | set(mb)); common = sorted(set(ma) & set(mb)); k0, k1 = common[0], common[-1]
    lab = (lambda k: f"{k[0]}년") if yearly else (lambda k: f"{str(k[0])[2:]}년 {k[1]}분기")
    span = f'{y0}~{y1} {y1 - y0}년간' if yearly else f"{first[2:4]}.{int(first[5:7])}~{last[2:4]}.{int(last[5:7])}"

    im = base(); d = ImageDraw.Draw(im)
    # ── 머리
    chip = (f"#{spec['no']:02d} " if spec.get('no') else '') + f'단지 맞대결 · {AREA}'
    f = F(30); w = d.textlength(chip, font=f)
    d.rounded_rectangle((50, 46, 50 + w + 44, 98), 26, fill=(255, 251, 240), outline=(214, 200, 170), width=3)
    d.text((72, 49), chip, font=f, fill=BROWN)
    d.text((W - 50 - d.textlength(IG, font=F(28, 'Medium')), 56), IG, font=F(28, 'Medium'), fill=INK2)
    # 12-16 사용자: 큰 제목 = '10년간 어디가 더 올랐을까?', 그 아래 'A vs B'
    title = spec.get('headline') or (f'{y1 - y0}년간 어디가 더 올랐을까?' if yearly else '어디가 더 올랐을까?'); ts = 80
    while d.textlength(title, font=F(ts, 'Black')) > W - 100 and ts > 54: ts -= 2
    d.text((48, 112 + (80 - ts) * 0.5), title, font=F(ts, 'Black'), fill=INK)
    x = 52; vs_size = 52
    while d.textlength(f'{NA} vs {NB}', font=F(vs_size, 'Black')) > W - 104 and vs_size > 36: vs_size -= 2
    for s_, col in ((NA, RED), (' vs ', INK2), (NB, NAVY)):
        d.text((x, 214), s_, font=F(vs_size, 'Black'), fill=col); x += d.textlength(s_, font=F(vs_size, 'Black'))
    d.text((52, 290), f"{spec.get('where', '')} · {span} 실거래 추이", font=F(28, 'Medium'), fill=INK2)
    d.line((50, 340, W - 50, 340), fill=(200, 192, 176), width=3)

    # ── 단지별 상자
    by, bh = 356, 252   # 12-16 사용자: 단지명 아래 'OO시 OO구 OO동'
    for i, (name, rows, m, col) in enumerate(((NA, A, ma, RED), (NB, B, mb, NAVY))):
        x0 = 50 + i * 500; x1 = x0 + 480
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0 + 5, by + 8, x1 + 5, by + bh + 8), 18, fill=(120, 100, 70, 38))
        im.paste(sh, (0, 0), sh); d = ImageDraw.Draw(im)
        d.rounded_rectangle((x0, by, x1, by + bh), 18, fill=CARD, outline=LINE, width=2)
        d.rounded_rectangle((x0, by, x1, by + 12), 6, fill=col); d.rectangle((x0, by + 6, x1, by + 12), fill=col)
        bt = spec.get('build_a' if i == 0 else 'build_b'); bw = d.textlength(f'{bt}년 준공', font=F(24, 'Medium')) if bt else 0
        if bt: d.text((x1 - 26 - bw, by + 30), f'{bt}년 준공', font=F(24, 'Medium'), fill=INK2)
        ns = 38   # 긴 단지명은 준공연도와 겹치지 않게 줄임 (12-16 '백련산힐스테이트2차')
        while ns > 24 and d.textlength(name, font=F(ns, 'Black')) > (x1 - 26 - bw - 14) - (x0 + 26): ns -= 2
        d.text((x0 + 26, by + 20 + (38 - ns) * 0.6), name, font=F(ns, 'Black'), fill=col)
        loc = spec.get('loc_a' if i == 0 else 'loc_b') or spec.get('where', '')
        d.text((x0 + 27, by + 70), loc, font=F(23, 'Medium'), fill=INK2)
        ly = max(r[0][:4] for r in rows)
        lr = max((r for r in rows if r[0][:4] == ly), key=lambda r: (r[1], r[0]))   # 올해 최고가 (직거래 등 낮은 거래에 흔들리지 않게)
        d.text((x0 + 24, by + 98), eok(lr[1]), font=F(56, 'Black'), fill=col)
        d.text((x0 + 26, by + 170), f"{ly}년 최고가 · {lr[0][2:4]}.{int(lr[0][5:7])}.{int(lr[0][8:10])} 계약 · {lr[2]}층", font=F(23, 'Medium'), fill=INK)
        d.line((x0 + 24, by + 206, x1 - 24, by + 206), fill=LINE, width=2)
        rate = (m[k1] / m[k0] - 1) * 100; top = max(rows, key=lambda r: (r[1], r[0]))
        x = x0 + 26; s1 = f"{y1 - y0}년 상승률 " if yearly else '상승률 '
        d.text((x, by + 214), s1, font=F(24, 'Medium'), fill=INK); x += d.textlength(s1, font=F(24, 'Medium'))
        s2 = f"{rate:+.1f}%"; d.text((x, by + 212), s2, font=F(26, 'Black'), fill=col); x += d.textlength(s2, font=F(26, 'Black'))
        d.text((x, by + 214), f" · 최고 {eok1(top[1])}", font=F(24, 'Medium'), fill=INK)

    # ── 그래프
    d.text((52, 628), f"{'연도별' if yearly else '분기별'} 중앙값 추이 (점 = 개별 거래)", font=F(28), fill=INK)
    lx = W - 50
    for name, col in ((NB, NAVY), (NA, RED)):
        w = d.textlength(name, font=F(24, 'Medium')); lx -= w
        d.text((lx, 632), name, font=F(24, 'Medium'), fill=INK); lx -= 30
        d.ellipse((lx, 640, lx + 20, 660), fill=col); lx -= 26
    gx0, gx1, gy0, gy1 = 120, W - 60, 694, 1046
    # 12-16 사용자: Y축을 중앙값 범위에 바짝 맞춰 두 선의 차이가 확연하게 (0부터 시작하지 않음 – 눈금 숫자로 표시)
    mv = list(ma.values()) + list(mb.values()); lo, hi = min(mv) * 0.92, max(mv) * 1.02
    step = next(x for x in (1000, 2000, 5000, 10000, 20000, 50000, 100000) if (hi - lo) / x <= 10)
    lo = (int(lo) // step) * step; hi = ((int(hi) + step - 1) // step) * step
    X = lambda k: gx0 + (gx1 - gx0) * keys.index(k) / max(1, len(keys) - 1)
    def Xd(date):
        k = bucket(date); i = keys.index(k)
        frac = ((int(date[5:7]) - 1 + int(date[8:10]) / 31) / 12) if yearly else (((int(date[5:7]) - 1) % 3 + int(date[8:10]) / 31) / 3)
        return gx0 + (gx1 - gx0) * max(0, min(len(keys) - 1, i - 0.5 + frac)) / max(1, len(keys) - 1)
    Y = lambda p: gy1 - (gy1 - gy0) * (p - lo) / (hi - lo)
    v = lo
    while v <= hi:
        d.line((gx0, Y(v), gx1, Y(v)), fill=(214, 206, 190), width=2 if v in (lo, hi) else 1)
        if round((v - lo) / step) % (2 if (hi - lo) / step > 6 else 1) == 0:   # 눈금이 많으면 숫자는 하나 걸러
            s = eok1(v) if v else '0'; d.text((gx0 - 14 - d.textlength(s, font=F(22, 'Medium')), Y(v) - 16), s, font=F(22, 'Medium'), fill=INK2)
        v += step
    if lo > 0: d.text((W - 60 - d.textlength(f'※ 세로축은 {eok1(lo)}부터', font=F(20, 'Regular')), gy0 - 30), f'※ 세로축은 {eok1(lo)}부터', font=F(20, 'Regular'), fill=INK2)
    every = max(1, (len(keys) + 5) // 6)
    for i, k in enumerate(keys):
        if (i % every == 0 and len(keys) - 1 - i >= every * 0.6) or i == len(keys) - 1:
            s = lab(k); d.text((X(k) - d.textlength(s, font=F(22, 'Medium')) / 2, gy1 + 12), s, font=F(22, 'Medium'), fill=INK2)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for rows, col in ((A, RED), (B, NAVY)):
        for r in rows:
            if not lo <= r[1] <= hi: continue          # 축 범위 밖(직거래 등 튀는 값) 점은 생략
            x, y = max(gx0, min(gx1, Xd(r[0]))), Y(r[1]); od.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col + (55,))
    # 두 선 사이 격차를 금색으로 칠함
    ca = spline([(X(k), Y(ma[k])) for k in common]); cb = spline([(X(k), Y(mb[k])) for k in common])
    od.polygon(ca + cb[::-1], fill=GOLD2 + (70,))
    im.paste(ov, (0, 0), ov); d = ImageDraw.Draw(im)
    for m, col in ((mb, NAVY), (ma, RED)):
        pts = [(X(k), Y(m[k])) for k in keys if k in m]
        d.line(spline(pts), fill=col, width=6, joint='curve')
        for x, y in pts: d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=col, outline=CARD, width=3)
    # 처음·마지막 격차 표시 (세로 괄호 + 금액)
    for kk, side in ((k0, 1), (k1, -1)):
        xg = X(kk); ya_, yb_ = Y(ma[kk]), Y(mb[kk]); top_, bot_ = min(ya_, yb_) + 12, max(ya_, yb_) - 12
        if bot_ - top_ < 6: top_, bot_ = min(ya_, yb_) + 3, max(ya_, yb_) - 3
        xl = xg + side * 22
        d.line((xl, top_, xl, bot_), fill=GOLD, width=4); d.line((xl - 8 * side, top_, xl, top_), fill=GOLD, width=4); d.line((xl - 8 * side, bot_, xl, bot_), fill=GOLD, width=4)
        s_ = f'격차 {eok1(abs(ma[kk] - mb[kk]))}'; f_ = F(26, 'Black'); tw = d.textlength(s_, font=f_)
        bx = xl + 12 if side == 1 else xl - 12 - tw - 24; cy_ = (top_ + bot_) / 2
        if side == 1 and bx + tw + 24 > gx1: bx = gx1 - tw - 24
        d.rounded_rectangle((bx, cy_ - 22, bx + tw + 24, cy_ + 22), 11, fill=(255, 248, 230), outline=GOLD, width=2)
        d.text((bx + 12, cy_ - 19), s_, font=f_, fill=(120, 86, 30))

    # ── 아래 요약 상자
    g0, g1 = ma[k0] - mb[k0], ma[k1] - mb[k1]
    ra, rb = (ma[k1] / ma[k0] - 1) * 100, (mb[k1] / mb[k0] - 1) * 100
    by = 1094
    d.rounded_rectangle((50, by, W - 50, by + 178), 18, fill=(252, 249, 241), outline=(214, 196, 160), width=3)
    lead = NA if g1 > 0 else NB
    def runs(y, parts):
        x = 82
        for s, col, wt in parts:
            f_ = F(28, wt); d.text((x, y), s, font=f_, fill=col); x += d.textlength(s, font=f_)
    runs(by + 16, [('두 단지 가격 차이: ', INK, 'Bold'), (f'{eok1(abs(g0))} → {eok1(abs(g1))}', RED if lead == NA else NAVY, 'Black'),
                   (f' ({lead} 우위 · {lab(k0)}→{lab(k1)[:-1] if yearly else lab(k1)} 중앙값)', INK2, 'Medium')])
    fast, slow = (NA, NB) if ra > rb else (NB, NA); rf, rs_ = max(ra, rb), min(ra, rb)
    runs(by + 60, [(f'{y1 - y0}년 상승률: ' if yearly else '상승률: ', INK, 'Bold'), (f'{fast} {rf:+.1f}%', RED if fast == NA else NAVY, 'Black'),
                   (f' vs {slow} {rs_:+.1f}%', INK, 'Medium'), (f' ({rf - rs_:+.1f}%p)', INK2, 'Medium')])
    d.line((82, by + 108, W - 82, by + 108), fill=(226, 212, 184), width=2)
    medal(im, 104, by + 136, 20); d = ImageDraw.Draw(im)
    if abs(rf - rs_) < 3: msg = f'두 단지가 {y1 - y0}년간 거의 비슷하게 올랐어요'
    elif fast != lead: msg = f'비싼 {lead}보다 {fast}{josa(fast)} 더 많이 올라 격차가 {"줄었" if abs(g1) < abs(g0) else "벌어졌"}어요'
    else: msg = f'{fast}{josa(fast)} 더 비싸고, 더 많이 올랐어요'
    d.text((140, by + 118), msg, font=F(29), fill=GOLD)

    watermark(im)
    d = ImageDraw.Draw(im)
    d.line((50, H - 62, W - 50, H - 62), fill=(214, 204, 186), width=2)
    d.text((52, H - 48), f"{BRAND} · {spec['source']}", font=F(22, 'Regular'), fill=INK2)
    fw = d.textlength(IG, font=F(24)); d.rounded_rectangle((W - 50 - fw - 36, H - 52, W - 50, H - 14), 19, fill=(236, 222, 190))
    d.text((W - 50 - fw - 18, H - 50), IG, font=F(24), fill=BROWN)
    im.save(out)
    return dict(k0=lab(k0), k1=lab(k1), gap0=g0, gap1=g1, rate_a=round(ra, 1), rate_b=round(rb, 1))


if __name__ == '__main__':
    print(main(json.load(open(sys.argv[1], encoding='utf-8')), sys.argv[2]))

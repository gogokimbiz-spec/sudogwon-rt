"""카드 이미지 공통 디자인. make_cards.py / make_cards_cy.py / make_cards_fin.py 가 함께 씁니다.
THEME 값만 바꾸면 세 카드 색이 함께 바뀝니다. (환경변수 CARD_THEME 로도 바꿀 수 있음)
"""
import os
from PIL import Image, ImageDraw

W, SH = 1080, 1350
THEMES = {
    # 이름: 배경, 머리배경, 장식, 포인트, 칩글씨, 날짜칩, 칩배경, 글씨, 보조글씨, 테두리, 머리글씨, 머리보조, 큰숫자
    'orange':   dict(bg=(255, 255, 255), head=(255, 245, 236), deco=(255, 228, 205), accent=(255, 122, 26), chip_t=(226, 98, 8),
                     pill=(18, 184, 166), chip=(255, 239, 225), ink=(25, 31, 40), ink2=(139, 149, 161), line=(240, 230, 220),
                     h_ink=(25, 31, 40), h_ink2=(139, 149, 161), big=(255, 122, 26)),
    'mint':     dict(bg=(246, 250, 249), head=(14, 165, 145), deco=(52, 196, 176), accent=(14, 165, 145), chip_t=(10, 120, 106),
                     pill=(255, 255, 255), chip=(224, 245, 241), ink=(22, 34, 46), ink2=(128, 142, 152), line=(222, 236, 233),
                     h_ink=(255, 255, 255), h_ink2=(214, 246, 240), big=(255, 236, 140), pill_t=(10, 120, 106)),
    'lavender': dict(bg=(250, 249, 255), head=(238, 234, 255), deco=(221, 213, 255), accent=(108, 76, 230), chip_t=(96, 64, 214),
                     pill=(255, 168, 76), chip=(236, 231, 255), ink=(30, 27, 52), ink2=(140, 136, 160), line=(229, 225, 245),
                     h_ink=(30, 27, 52), h_ink2=(140, 136, 160), big=(108, 76, 230)),
    'slate':    dict(bg=(52, 58, 66), head=(52, 58, 66), deco=None, accent=(255, 196, 0), chip_t=(52, 58, 66),
                     pill=(255, 196, 0), chip=(232, 234, 236), ink=(255, 255, 255), ink2=(176, 184, 194), line=(84, 92, 102),
                     h_ink=(255, 255, 255), h_ink2=(176, 184, 194), big=(255, 196, 0), card=(62, 69, 78), pill_t=(52, 58, 66),
                     up=(255, 120, 110), down=(120, 180, 255), flat=True),   # 실거래 카드용 (슬레이트 + 흰 글씨 + 노랑, 2026-11-11)
    'light':    dict(bg=(246, 247, 249), head=(246, 247, 249), deco=None, accent=(255, 196, 0), chip_t=(52, 58, 66),
                     pill=(255, 196, 0), chip=(230, 233, 237), ink=(25, 31, 40), ink2=(112, 120, 130), line=(214, 219, 226),
                     h_ink=(25, 31, 40), h_ink2=(112, 120, 130), big=(226, 60, 40), card=(255, 255, 255), pill_t=(25, 31, 40),
                     cta_t=(25, 31, 40), up=(226, 60, 40), down=(40, 110, 230), flat=True),   # 국평·소형 TOP 16 (밝은 바탕 + 노란 버튼, 2026-12-03)
    'paper':    dict(bg=(246, 241, 232), head=(246, 241, 232), deco=None, accent=(214, 69, 36), chip_t=(246, 241, 232),
                     pill=(28, 26, 23), chip=(28, 26, 23), ink=(28, 26, 23), ink2=(120, 112, 100), line=(28, 26, 23),
                     h_ink=(28, 26, 23), h_ink2=(120, 112, 100), big=(214, 69, 36), flat=True),
    'dark':     dict(bg=(17, 17, 17), head=(17, 17, 17), deco=(32, 32, 32), accent=(198, 244, 50), chip_t=(198, 244, 50),
                     pill=(198, 244, 50), chip=(38, 44, 22), ink=(245, 245, 245), ink2=(150, 150, 150), line=(48, 48, 48),
                     h_ink=(255, 255, 255), h_ink2=(150, 150, 150), big=(198, 244, 50), pill_t=(17, 17, 17), card=(28, 28, 28),
                     up=(255, 90, 95), down=(77, 163, 255)),
}
THEME = os.environ.get('CARD_THEME') or 'paper'   # 실거래(make_cards.py)는 slate, 청약·재무는 paper   # orange / mint / lavender / paper / dark
T = THEMES.get(THEME, THEMES['orange'])
WHITE = (255, 255, 255)
INK, INK2, LINE, ORANGE = T['ink'], T['ink2'], T['line'], T['accent']
UP, DOWN = T.get('up', (240, 68, 82)), T.get('down', (49, 130, 246))
BRAND = '데이터로 보는 재테크'
IG = '@data_jaetech'   # 모든 카드 하단 오른쪽에 들어가는 인스타 아이디


def canvas():
    im = Image.new('RGB', (W, SH), T['bg'])
    return im, ImageDraw.Draw(im)


def header(d, F, pill, title, big='', sub='', gap=0):
    # gap: 날짜칩 아래 제목·부제·아래 선을 그만큼 위로 당김 (실거래 요약 카드는 10줄을 넣으려고 gap 사용, 다른 카드는 0)
    hb = 312 - gap
    d.rectangle((0, 0, W, hb), fill=T['head'])
    if T.get('deco'): d.ellipse((W - 350, -160, W + 110, 300), fill=T['deco'])
    if T.get('flat'):
        d.rectangle((40, 30, W - 40, 36), fill=T['ink']); d.rectangle((40, hb - 10, W - 40, hb), fill=T['ink'])
    else:
        d.rectangle((0, hb - 4, W, hb), fill=T['accent'])
    pf = F(30); pw = d.textlength(pill, font=pf)
    d.rounded_rectangle((64, 58, 64 + pw + 44, 110), 8 if T.get('flat') else 26, fill=T['pill'])
    d.text((86, 63), pill, font=pf, fill=T.get('pill_t', WHITE))
    ts = 76
    while ts > 56 and not big and d.textlength(title, font=F(ts, 'Black')) > W - 124: ts -= 2   # 긴 제목('인천·경기 남서부 …')은 글씨를 줄임
    tf = F(ts, 'Black'); d.text((62, 134 - gap + (76 - ts) * 0.5), title, font=tf, fill=T['h_ink'])
    if big:
        room = W - 76 - (62 + d.textlength(title, font=tf) + 28)
        size = 120 if len(big) <= 3 else 72
        while size > 56 and d.textlength(big, font=F(size, 'Black')) > room: size -= 4
        bf = F(size, 'Black')
        d.text((W - 76 - d.textlength(big, font=bf), 112 - gap + (120 - size) * 0.45), big, font=bf, fill=T['big'])
    if sub:
        d.text((64, 244 - gap), sub, font=F(28, 'Medium'), fill=T['h_ink2'])


def row_box(d, y, h):
    if T.get('flat'):
        d.line((40, y + h + 4, W - 40, y + h + 4), fill=T['line'], width=2)
    else:
        d.rounded_rectangle((40, y, W - 40, y + h), 24, fill=T.get('card', WHITE), outline=T['line'], width=3)


def chip(d, F, x, y, text, size=26):
    f = F(size); w = d.textlength(text, font=f)
    d.rounded_rectangle((x, y, x + w + 28, y + size + 14), 6 if T.get('flat') else (size + 14) // 2, fill=T['chip'])
    d.text((x + 14, y + 3), text, font=f, fill=T['chip_t'])
    return w + 28


def badge(d, F, x, cy, n, size, hot):
    col = T['accent'] if hot else T['pill'] if T['pill'] != WHITE else T['ink2']
    d.ellipse((x, cy - size, x + 2 * size, cy + size), fill=col)
    nf = F(int(size * 1.15), 'Black'); s = str(n)
    d.text((x + size - d.textlength(s, font=nf) / 2, cy - size * 0.9), s, font=nf, fill=T.get('pill_t', WHITE) if col == T['pill'] else WHITE)


def cta(d, F, msg):
    d.rounded_rectangle((40, SH - 156, W - 40, SH - 66), 10 if T.get('flat') else 45, fill=T['accent'])
    d.text(((W - d.textlength(msg, font=F(38))) / 2, SH - 142), msg, font=F(38), fill=T.get('cta_t', T.get('pill_t', WHITE) if T['accent'] == T['pill'] else WHITE))


# 반투명 아이디 위치 (가운데 좌표 3곳). 왼쪽 위 것을 오른쪽으로 옮긴 배치(WM_RIGHT)는 전세 카드와 같음.
WM_LEFT = ((290, 560), (790, 820), (290, 1080))
WM_RIGHT = ((600, 520), (790, 820), (290, 1080))
WM_POS = WM_LEFT          # 카드 스크립트에서 C.WM_POS = C.WM_RIGHT 로 바꿔 씀


def watermark(d, F, text=None, alpha=40, size=66):
    """내용 중간에 반투명 아이디 3개(비스듬히) – 캡처·퍼가기에도 아이디가 남게. 글씨 읽기를 방해하지 않을 만큼만 옅게"""
    im = getattr(d, '_image', None)
    if im is None: return
    text = text or IG; f = F(size, 'Black'); tw = int(d.textlength(text, font=f)) + 30
    tile = Image.new('RGBA', (tw, size + 36), (0, 0, 0, 0)); col = tuple(T['ink'][:3]) + (alpha,)
    ImageDraw.Draw(tile).text((15, 6), text, font=f, fill=col)
    tile = tile.rotate(24, expand=True, resample=Image.BICUBIC)
    for cx, cy in WM_POS:
        im.paste(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)), tile)


def footer(d, F, text):
    """하단 한 줄: 왼쪽 '브랜드 · 출처', 오른쪽 인스타 아이디(큰 알약 배지). 겹치면 왼쪽 글씨를 줄임. 내용 중간에 반투명 아이디도 넣음"""
    watermark(d, F)
    hf = F(34, 'Black'); hw = d.textlength(IG, font=hf)
    pad = 22; bh = 48; bx1 = W - 40; bx0 = bx1 - hw - pad * 2; by0 = SH - 56
    on_accent = T.get('cta_t', T.get('pill_t', WHITE) if T['accent'] == T['pill'] else WHITE)
    d.rounded_rectangle((bx0, by0, bx1, by0 + bh), 10 if T.get('flat') else 24, fill=T['accent'])
    d.text((bx0 + pad, by0 + (bh - 34) / 2 - 6), IG, font=hf, fill=on_accent)
    left = f'{BRAND} · {text}'; room = bx0 - 64 - 20; size = 22
    while size > 16 and d.textlength(left, font=F(size, 'Regular')) > room: size -= 1
    if d.textlength(left, font=F(size, 'Regular')) > room: left = text; size = 18
    while size > 14 and d.textlength(left, font=F(size, 'Regular')) > room: size -= 1
    d.text((64, SH - 46 + (22 - size) // 2 + 4), left, font=F(size, 'Regular'), fill=T['ink2'])

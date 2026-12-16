"""단지 맞대결 – 자동 조합 고르기 (GitHub Actions 'compare_auto.yml').
대상 지역: 서울 25개 구 · 과천 · 성남(수정·중원·분당) · 화성 동탄구 · 용인 수지·기흥 · 안양(만안·동안)
규칙 (12-16 사용자): 10년 전 가격 차이가 10% 이내인 두 단지를 임의로 고름.
  - 전용 83~86㎡(국평) 매매만, 해제·직거래 제외
  - 10년 전 해(올해-10) 거래 3건 이상 + 최근 12개월 거래 3건 이상인 단지만 (대표성)
  - 두 단지 10년 전 중앙값 차이 ≤ 10%, 서로 다른 단지(같은 법정동 안 짝은 뺌), 이미 쓴 조합(compare/used.json) 제외
  - 지금 가격이 많이 갈라진 짝일수록 뽑힐 확률↑(반전·격차 드라마), 위 20개 중 날짜 seed 로 무작위
결과: compare/pick.json  (a·b: code, dong, apt, name, base, recent, n_base, n_recent, build)
캐시: compare/scan/<시군구코드>/<YYYYMM>.json  = [[계약일, 법정동, 단지, 전용㎡, 층, 거래가, 준공], ...] (최근 3개월은 매번 다시)
필요: 환경변수 DATA_GO_KR_KEY.  PICK_SEED(선택) 로 다른 짝, PICK_FORCE='코드:동:단지|코드:동:단지' 로 직접 지정.
"""
import os, sys, json, time, random, datetime, statistics as st, urllib.request, urllib.parse, re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
SEOUL = ['11110', '11140', '11170', '11200', '11215', '11230', '11260', '11290', '11305', '11320', '11350', '11380', '11410',
         '11440', '11470', '11500', '11530', '11545', '11560', '11590', '11620', '11650', '11680', '11710', '11740']
CODES = SEOUL + ['41290', '41131', '41133', '41135', '41597', '41465', '41463', '41171', '41173']
ALIAS = {'41597': ['41597', '41590']}     # 화성 동탄구는 2026년에 생긴 구 → 예전 자료는 화성시(41590)에서 동탄 동만 골라 씀
NAMES = {}
try: NAMES = json.load(open('names.json', encoding='utf-8'))
except Exception: pass
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()
BASE_Y = today.year - 10
OUT = 'compare'; SCAN = os.path.join(OUT, 'scan')
URL = 'https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev'
num = lambda s: float((s or '0').replace(',', '').strip() or 0)


def ym_back(k):
    y, m = today.year, today.month - k
    while m <= 0: y, m = y - 1, m + 12
    return f'{y}{m:02d}'
RECENT = [ym_back(k) for k in range(0, 12)]
BASE = [f'{BASE_Y}{m:02d}' for m in range(1, 13)]
FRESH = set(RECENT[:3])


def get(code, ym, page):
    q = urllib.parse.urlencode({'serviceKey': KEY, 'LAWD_CD': code, 'DEAL_YMD': ym, 'numOfRows': 1000, 'pageNo': page})
    for a in range(6):
        try:
            with urllib.request.urlopen(URL + '?' + q, timeout=60) as r:
                root = ET.fromstring(r.read())
            if root.findtext('.//resultCode') in ('000', '00'): return root
        except Exception:
            pass
        time.sleep(1 + a)
    return None


def fetch(code, ym):
    rows, page, seen = [], 1, 0
    while True:
        root = get(code, ym, page)
        if root is None: return None
        total = int(root.findtext('.//totalCount') or 0); its = root.findall('.//item'); seen += len(its)
        for it in its:
            t = lambda tag: (it.findtext(tag) or '').strip()
            ar = num(t('excluUseAr'))
            if not 83 <= ar <= 86 or t('cdealType') == 'O' or t('dealingGbn') == '직거래': continue
            rows.append([f"{t('dealYear')}-{t('dealMonth').zfill(2)}-{t('dealDay').zfill(2)}", t('umdNm'), t('aptNm'), ar,
                         int(num(t('floor'))), int(num(t('dealAmount'))), int(num(t('buildYear')))])
        if seen >= total or not its: break
        page += 1
    return rows


def job(args):
    code, ym = args
    fp = os.path.join(SCAN, code, f'{ym}.json')
    if ym not in FRESH and os.path.exists(fp): return args, json.load(open(fp, encoding='utf-8')), False
    allrows = []
    for c in ALIAS.get(code, [code]):
        r = fetch(c, ym)
        if r is None: return args, None, False
        allrows += r
    uniq = [list(x) for x in dict.fromkeys(tuple(r) for r in allrows)]
    return args, uniq, True


def clean_name(apt):
    s = re.sub(r'\(([^)]*)\)', r'\1', apt)        # 상록마을(우성)1 → 상록마을우성1
    s = re.sub(r'(?<=[가-힣])\d+$', '', s)          # 끝 숫자(1·2차 구분 아닌 번호) 정리
    return s.strip() or apt


def main():
    os.makedirs(SCAN, exist_ok=True)
    used = []
    try: used = json.load(open(os.path.join(OUT, 'used.json'), encoding='utf-8'))
    except Exception: pass
    jobs = [(c, ym) for c in CODES for ym in BASE + RECENT]
    if not KEY:
        sys.exit('DATA_GO_KR_KEY 가 없습니다')
    data, fail, new = {}, 0, 0
    with ThreadPoolExecutor(3) as ex:
        for (code, ym), rows, fresh in ex.map(job, jobs):
            if rows is None: fail += 1; continue
            if fresh:
                os.makedirs(os.path.join(SCAN, code), exist_ok=True); new += 1
                json.dump(rows, open(os.path.join(SCAN, code, f'{ym}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            data[(code, ym)] = rows
    print(f'조사: 지역 {len(CODES)}곳 × 달 {len(BASE) + len(RECENT)}개, 새로 받음 {new}, 실패 {fail}')
    # 동탄: 화성시(41590) 예전 자료에서 동탄구 동만
    dt_dongs = {r[1] for ym in RECENT for r in data.get(('41597', ym), [])}
    stat = {}
    for (code, ym), rows in data.items():
        for r in rows:
            if code == '41597' and dt_dongs and r[1] not in dt_dongs: continue
            k = (code, r[1], r[2]); s = stat.setdefault(k, {'base': [], 'recent': [], 'build': r[6]})
            if ym in BASE: s['base'].append(r[5])
            else: s['recent'].append(r[5])
    cand = []
    for (code, dong, apt), s in stat.items():
        if len(s['base']) >= 3 and len(s['recent']) >= 3:
            cand.append(dict(code=code, dong=dong, apt=apt, name=clean_name(apt), region=NAMES.get(code, code),
                             base=st.median(s['base']), recent=st.median(s['recent']), n_base=len(s['base']), n_recent=len(s['recent']), build=s['build']))
    cand.sort(key=lambda c: -(c['n_base'] + c['n_recent']))
    cand = cand[:300]                                  # 거래 많은 단지(대표 단지) 위주
    print('후보 단지', len(cand))
    usedset = {tuple(sorted(u)) for u in used}
    force = os.environ.get('PICK_FORCE', '').strip()
    pairs = []
    for i, a in enumerate(cand):
        for b in cand[i + 1:]:
            if (a['code'], a['dong']) == (b['code'], b['dong']): continue
            lo, hi = sorted((a['base'], b['base']))
            if hi / lo - 1 > 0.10: continue
            key = tuple(sorted((f"{a['code']}:{a['dong']}:{a['apt']}", f"{b['code']}:{b['dong']}:{b['apt']}")))
            if key in usedset: continue
            div = abs(a['recent'] / a['base'] - b['recent'] / b['base'])   # 10년 상승률 차이
            pairs.append((div, a, b, key))
    if force:
        want = set(force.split('|'))
        pairs = [p for p in pairs if set(p[3]) == want] or pairs
    if not pairs: sys.exit('조건에 맞는 짝이 없습니다')
    pairs.sort(key=lambda p: -p[0])
    top = pairs[:20]
    rnd = random.Random(os.environ.get('PICK_SEED') or today.isoformat())
    div, a, b, key = top[0] if force else rnd.choice(top)
    if a['base'] < b['base']: a, b = b, a            # A = 10년 전 조금 더 비쌌던 쪽
    out = dict(asof=today.isoformat(), base_year=BASE_Y, a=a, b=b, rate_gap=round(div * 100, 1), key=list(key),
               top=[dict(a=f"{x[1]['region']} {x[1]['name']}", b=f"{x[2]['region']} {x[2]['name']}", gap=round(x[0] * 100, 1)) for x in top])
    json.dump(out, open(os.path.join(OUT, 'pick.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"선택: {a['region']} {a['apt']}({a['base']:,.0f}→{a['recent']:,.0f}) vs {b['region']} {b['apt']}({b['base']:,.0f}→{b['recent']:,.0f}), 상승률 차이 {div * 100:.1f}%p")
    print(f"COMPARE_TARGETS={a['code']}:{a['dong']},{b['code']}:{b['dong']}")


if __name__ == '__main__':
    main()

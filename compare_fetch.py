"""단지 장기 비교용 실거래 모으기 (GitHub Actions 'compare.yml', 수동 실행).
예) COMPARE_TARGETS='41135:정자동'  COMPARE_START='2016-01'
결과: compare/<시군구코드>_<법정동>/trade_<YYYYMM>.json, rent_<YYYYMM>.json  (그 법정동 거래만)
      compare/<시군구코드>_<법정동>/names.json  (단지명별 거래 건수 – 정확한 단지명 확인용)
- 여러 곳은 쉼표로: '41135:정자동,41135:수내동'
- 한 번 받은 달은 다시 받지 않습니다(지난 거래는 거의 안 바뀜). 다만 최근 3개월은 늦은 신고가 있어 매번 다시 받습니다.
- 매매 행: [계약일, 단지명, 전용㎡, 층, 거래가(만원), 해제여부, 준공년도, 거래구분(중개거래/직거래)]  (12-16 거래구분 추가)
- COMPARE_KINDS='trade' 면 매매만 (자동 조합용). 화성 동탄구(41597)는 예전 달을 화성시(41590)에서 같은 동으로 받음
- 전월세 행: [계약일, 단지명, 전용㎡, 층, 보증금(만원), 월세(만원), 계약구분, 준공년도]   (전월세 API 는 2011년부터)
필요: 환경변수 DATA_GO_KR_KEY (fetch.py 와 같은 키)
"""
import os, sys, json, time, datetime, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get('DATA_GO_KR_KEY', '').strip()
if not KEY:
    sys.exit('DATA_GO_KR_KEY 가 없습니다')
TARGETS = [t.strip().split(':') for t in (os.environ.get('COMPARE_TARGETS') or '41135:정자동').split(',') if ':' in t]
START = (os.environ.get('COMPARE_START') or '2016-01').strip()
KINDS = [k for k in (os.environ.get('COMPARE_KINDS') or 'trade,rent').split(',') if k in ('trade', 'rent')]
ALIAS = {'41597': ['41597', '41590']}   # 2026년에 생긴 화성 동탄구 – 예전 자료는 화성시 코드
OUT = 'compare'
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()

months = []
y, m = int(START[:4]), int(START[5:7])
while (y, m) <= (today.year, today.month):
    months.append(f'{y}{m:02d}')
    m += 1
    if m > 12: y, m = y + 1, 1
recent = set(months[-3:])

BASE = 'https://apis.data.go.kr/1613000/'
PATH = {'trade': 'RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev', 'rent': 'RTMSDataSvcAptRent/getRTMSDataSvcAptRent'}
num = lambda s: float((s or '0').replace(',', '').strip() or 0)


def get(kind, code, ym, page):
    q = urllib.parse.urlencode({'serviceKey': KEY, 'LAWD_CD': code, 'DEAL_YMD': ym, 'numOfRows': 1000, 'pageNo': page})
    for a in range(6):
        try:
            with urllib.request.urlopen(BASE + PATH[kind] + '?' + q, timeout=60) as r:
                root = ET.fromstring(r.read())
            if root.findtext('.//resultCode') in ('000', '00'): return root
        except Exception:
            pass
        time.sleep(1 + a)
    return None


def job(args):
    kind, code0, dong, ym = args
    allrows = []
    for code in ALIAS.get(code0, [code0]):
        r = job1(kind, code, dong, ym)
        if r is None: return args, None
        allrows += r
    return args, [list(x) for x in dict.fromkeys(tuple(r) for r in allrows)]


def job1(kind, code, dong, ym):
    rows, page, seen = [], 1, 0
    while True:
        root = get(kind, code, ym, page)
        if root is None: return None
        total = int(root.findtext('.//totalCount') or 0)
        its = root.findall('.//item')
        seen += len(its)
        for it in its:
            t = lambda tag: (it.findtext(tag) or '').strip()
            if t('umdNm') != dong: continue
            d = f"{t('dealYear')}-{t('dealMonth').zfill(2)}-{t('dealDay').zfill(2)}"
            if kind == 'trade':
                rows.append([d, t('aptNm'), num(t('excluUseAr')), int(num(t('floor'))), int(num(t('dealAmount'))),
                             t('cdealType'), int(num(t('buildYear'))), t('dealingGbn')])
            else:
                rows.append([d, t('aptNm'), num(t('excluUseAr')), int(num(t('floor'))), int(num(t('deposit'))),
                             int(num(t('monthlyRent'))), t('contractType'), int(num(t('buildYear')))])
        if seen >= total or not its: break
        page += 1
    return rows


jobs = []
for code, dong in TARGETS:
    d = os.path.join(OUT, f'{code}_{dong}')
    os.makedirs(d, exist_ok=True)
    for ym in months:
        for kind in KINDS:
            if ym in recent or not os.path.exists(os.path.join(d, f'{kind}_{ym}.json')):
                jobs.append((kind, code, dong, ym))
print(f'대상 {TARGETS}, 기간 {months[0]}~{months[-1]}, 받을 (종류·달) {len(jobs)}개')

ok = fail = 0
with ThreadPoolExecutor(3) as ex:
    for (kind, code, dong, ym), rows in ex.map(job, jobs):
        if rows is None: fail += 1; print('  실패', kind, code, ym); continue
        json.dump(rows, open(os.path.join(OUT, f'{code}_{dong}', f'{kind}_{ym}.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, separators=(',', ':'))
        ok += 1
print(f'저장 {ok}개, 실패 {fail}개 (실패한 달은 다시 실행하면 받음)')

# 단지명 목록 (정확한 이름 확인용)
for code, dong in TARGETS:
    d = os.path.join(OUT, f'{code}_{dong}')
    cnt = {'trade': Counter(), 'rent': Counter()}
    for f in os.listdir(d):
        if f.endswith('.json') and f != 'names.json':
            kind = f.split('_')[0]
            for r in json.load(open(os.path.join(d, f), encoding='utf-8')):
                cnt[kind][r[1]] += 1
    json.dump({'asof': today.isoformat(), 'start': START,
               'trade': dict(cnt['trade'].most_common()), 'rent': dict(cnt['rent'].most_common())},
              open(os.path.join(d, 'names.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(code, dong, '매매 단지', len(cnt['trade']), '곳:', ', '.join(f'{k}({v})' for k, v in cnt['trade'].most_common(15)))
if fail > len(jobs) * 0.1:
    sys.exit('실패가 많습니다 – 다시 실행해 주세요')

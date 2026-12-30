"""국토교통부 아파트 매매·전월세 실거래 수집 (GitHub Actions 용).
환경변수 DATA_GO_KR_KEY 에 공공데이터포털 일반 인증키(Decoding)를 넣어 실행합니다.
결과: rt_data.json (build.py 입력 형식)
"""
import os, sys, json, time, datetime, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ['DATA_GO_KR_KEY'].strip()
CODES = ['11110','11140','11170','11200','11215','11230','11260','11290','11305','11320','11350','11380','11410','11440','11470','11500','11530','11545','11560','11590','11620','11650','11680','11710','11740',
 '28125','28155','28177','28185','28200','28237','28245','28275','28290',
 '41111','41113','41115','41117','41131','41133','41135','41150','41171','41173','41192','41194','41196','41210','41220','41250','41271','41273','41281','41285','41287','41290','41310','41360','41370','41390','41410','41430','41450','41461','41463','41465','41480','41500','41550','41570','41591','41593','41595','41597','41610','41630']
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()
MONTHS = []
for k in range(6, -1, -1):
    y, m = today.year, today.month - k
    while m <= 0: y, m = y - 1, m + 12
    MONTHS.append(f'{y}{m:02d}')
BASE = 'https://apis.data.go.kr/1613000/'
PATH = {'trade': 'RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev', 'rent': 'RTMSDataSvcAptRent/getRTMSDataSvcAptRent'}
num = lambda s: float((s or '0').replace(',', '').strip() or 0)

from collections import Counter
FAILS = Counter()   # 12-30: 실패 이유 집계 (코드 22 = 요청 한도 초과, TimeoutError/URLError = 연결 문제)

def get(kind, code, ym, page):
    q = urllib.parse.urlencode({'serviceKey': KEY, 'LAWD_CD': code, 'DEAL_YMD': ym, 'numOfRows': 1000, 'pageNo': page})
    for a in range(8):
        try:
            with urllib.request.urlopen(BASE + PATH[kind] + '?' + q, timeout=60) as r:
                root = ET.fromstring(r.read())
            rc = root.findtext('.//resultCode')
            if rc in ('000', '00'):
                return root
            FAILS['code ' + str(rc)] += 1
        except Exception as e:
            err = e
            FAILS[type(e).__name__] += 1
        time.sleep(1 + a)
    return None

def job(args):
    kind, code, ym = args
    recs, page = [], 1
    while True:
        root = get(kind, code, ym, page)
        if root is None: return args, None
        total = int(root.findtext('.//totalCount') or 0)
        items = root.findall('.//item')
        for it in items:
            t = lambda tag: (it.findtext(tag) or '').strip()
            date = f"{t('dealYear')}-{t('dealMonth').zfill(2)}-{t('dealDay').zfill(2)}"
            if kind == 'trade':
                recs.append([code, date, t('aptNm'), t('umdNm'), num(t('excluUseAr')), int(num(t('floor'))), int(num(t('dealAmount'))), int(num(t('buildYear'))), t('cdealType')])
            else:
                # 7번째 칸 뒤: 층, 계약구분(신규/갱신), 종전 보증금, 종전 월세, 갱신요구권 사용, 준공 (2026-11-25 전세 카드용)
                recs.append([code, date, t('aptNm'), t('umdNm'), num(t('excluUseAr')), int(num(t('deposit'))), int(num(t('monthlyRent'))),
                             int(num(t('floor'))), t('contractType'), int(num(t('preDeposit'))), int(num(t('preMonthlyRent'))), t('useRRRight'), int(num(t('buildYear')))])
        if len(recs) >= total or not items: break
        page += 1
    return args, recs

# 2026-12-30: 매일은 최근 3개월만 새로 받고, 나머지 달은 지난 실행 저장본(rt_cache.json.gz, daily.yml 의 actions/cache)을 재사용.
#   국토부 서버가 느린 날 7개월치(약 1,100번 요청)를 못 버티고 40분 제한에 걸리던 문제 대비.
#   일요일·저장본 없음·저장본이 7일 넘게 오래됨·FETCH_FULL=1 이면 예전처럼 7개월 전체.
import gzip
CACHE = 'rt_cache.json.gz'
cache = None
try:
    _c = json.load(gzip.open(CACHE, 'rt', encoding='utf-8'))
    if (today - datetime.date.fromisoformat(_c['asof'])).days <= 7:
        cache = _c
except Exception as e:
    print('저장본 없음(또는 읽기 실패) – 7개월 전체 수집:', e)
FULL = cache is None or today.weekday() == 6 or os.environ.get('FETCH_FULL') == '1'
FETCH = MONTHS if FULL else MONTHS[-3:]
OLD = [m for m in MONTHS if m not in FETCH]
OLDS = {f'{m[:4]}-{m[4:]}' for m in OLD}
print('수집 방식:', '7개월 전체' if FULL else f'최근 3개월({FETCH[0]}~{FETCH[-1]}) 새로 + 저장본 {len(OLD)}개월 재사용', flush=True)
# 12-30: 시작 전 1번 점검 – 키 한도 초과(22)·서비스 오류면 40분 동안 헛돌지 말고 바로 멈추고 이유를 남김
_t0 = time.time()
try:
    _q = urllib.parse.urlencode({'serviceKey': KEY, 'LAWD_CD': '11110', 'DEAL_YMD': MONTHS[-1], 'numOfRows': 1, 'pageNo': 1})
    with urllib.request.urlopen(BASE + PATH['trade'] + '?' + _q, timeout=60) as _r:
        _root = ET.fromstring(_r.read())
    _rc = _root.findtext('.//resultCode') or _root.findtext('.//returnReasonCode')
    _msg = (_root.findtext('.//resultMsg') or _root.findtext('.//returnAuthMsg') or _root.findtext('.//errMsg') or '')[:100]
    print(f'국토부 점검: 코드 {_rc} {_msg} ({time.time() - _t0:.1f}초)', flush=True)
    if _rc not in ('000', '00'):
        sys.exit(f'국토부 API 응답 이상(코드 {_rc} {_msg}) – 22 이면 오늘 요청 한도 초과')
except SystemExit:
    raise
except Exception as e:
    print(f'국토부 점검 연결 실패 ({time.time() - _t0:.1f}초): {e}', flush=True)
jobs = [(k, c, m) for c in CODES for m in FETCH for k in ('trade', 'rent')]
raw, failed = {'trade': [], 'rent': []}, []
with ThreadPoolExecutor(3) as ex:
    for (args, recs) in ex.map(job, jobs):
        if recs is None: failed.append(args)
        else: raw[args[0]].extend(recs)
if failed:  # 한 번 더, 천천히
    for args in list(failed):
        a, recs = job(args)
        if recs is not None:
            raw[a[0]].extend(recs); failed.remove(args)
if not FULL:   # 저장본에서 오래된 달 거래를 가져옴 (날짜 r[1] 의 'YYYY-MM' 기준)
    for _k in ('trade', 'rent'):
        raw[_k].extend(r for r in cache['raw'][_k] if r[1][:7] in OLDS)
print('실패 이유(누적):', dict(FAILS.most_common(5)), flush=True)
print(f'months {MONTHS[0]}~{MONTHS[-1]} jobs {len(jobs)} failed {len(failed)} trade {len(raw["trade"])} rent {len(raw["rent"])}')
if len(failed) > len(jobs) * 0.05 or not raw['trade']:
    sys.exit('too many failures: ' + str(failed[:5]))
# 성공한 (종류, 지역, 달) 목록 – build.py 가 어제 자료와 비교해 '새로 신고된 거래'를 찾을 때, 실패해서 빠진 달을 새 거래로 착각하지 않게
ok = {'trade': [], 'rent': []}
for k, c, m in jobs:
    if (k, c, m) not in failed: ok[k].append(f'{c}|{m[:4]}-{m[4:]}')
if not FULL:
    for _k in ('trade', 'rent'):
        ok[_k] += [x for x in cache['ok'][_k] if x.split('|')[1] in OLDS]
out = {'asof': today.isoformat(), 'ok': ok, 'trade': raw['trade'],
       'jeonse': [[r[0], r[1], r[3], r[4], r[5]] for r in raw['rent'] if r[6] == 0],
       # 2026-11-23: 전세 단지명 – jeonse 와 같은 순서·같은 길이 (매매·전세 갭 카드 build_gap.py 용. 다른 스크립트는 jeonse 5칸을 그대로 씀)
       'jeonse_apt': [r[2] for r in raw['rent'] if r[6] == 0],
       # 2026-11-25: 전세 추가 정보 – jeonse 와 같은 순서·같은 길이 [층, 계약구분, 종전보증금, 종전월세, 갱신요구권, 준공] (전세 카드 make_cards_jeonse.py 용)
       'jeonse_x': [r[7:13] for r in raw['rent'] if r[6] == 0],
       'wolse': sum(1 for r in raw['rent'] if r[6] > 0)}
json.dump(out, open('rt_data.json', 'w', encoding='utf-8'), ensure_ascii=False)
with gzip.open(CACHE, 'wt', encoding='utf-8') as _f:   # 다음 실행이 재사용할 저장본
    json.dump({'asof': today.isoformat(), 'raw': raw, 'ok': ok}, _f, ensure_ascii=False)

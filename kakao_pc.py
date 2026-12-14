"""GitHub 서버에서 카카오 연결이 안 된 날, 사장님 PC(한국 IP)에서 오늘 카톡을 대신 보냄 (2026-12-14)
- daily.yml 의 notify_pc 잡이 notify(카톡) 실패 때만 실행 / kakao_pc.yml 로 손으로도 실행 가능
- 매일: 실거래 요약(kakao_send.py) · 전세(kakao_send_jeonse.py)
- 요일·날짜별(각 스크립트가 '오늘 만든 자료'인지 스스로 확인): 구별 상승률(월) · 국평·소형 TOP16(3일) · 갭(화) · 기업재무(토) · 청약(월화수금)
- --extra-only: 매일 카톡(실거래·전세)은 빼고 요일별 카톡만 보냄
- PC 에는 gh 가 없을 수 있어 GH_TOKEN 을 빼고 돌린 뒤, 새 refresh_token 이 나오면 save_rt.py 가 Secret 에 저장
"""
import os, sys, time, datetime, subprocess, urllib.request

SITE = 'https://gogokimbiz-spec.github.io/sudogwon-rt/'
EXTRA_ONLY = '--extra-only' in sys.argv


def get(path, out):
    try:
        data = urllib.request.urlopen(f'{SITE}{path}?t={int(time.time())}', timeout=60).read()
        open(out, 'wb').write(data)
        return True
    except Exception as e:
        print(path, '받기 실패:', e)
        return False


env = dict(os.environ)
env.pop('GH_TOKEN', None)


def run(name, *args):
    r = subprocess.run([sys.executable, *args], env=env).returncode
    print(f'{name} 카톡:', '성공' if r == 0 else f'실패({r})', flush=True)
    return r


rc = 0
if not EXTRA_ONLY:
    rc = run('실거래', 'kakao_send.py', 'summary.json') if get('summary.json', 'summary.json') else 1
    if get('jeonse/summary.json', 'jeonse_summary.json'):
        run('전세', 'kakao_send_jeonse.py', 'jeonse_summary.json')
for name, path, out, script in [('구별 상승률', 'trend/summary.json', 'trend_summary.json', 'kakao_send_trend.py'),
                                ('국평·소형 TOP16', 'top84/summary.json', 'top_summary.json', 'kakao_send_top.py'),
                                ('갭', 'gap/summary.json', 'gap_summary.json', 'kakao_send_gap.py'),
                                ('기업재무', 'fin/summary.json', 'fin_summary.json', 'kakao_send_fin.py')]:
    if get(path, out):
        run(name, script, out)
M = {0: 'mon', 1: 'tue', 2: 'wed', 4: 'fri'}.get((datetime.datetime.utcnow() + datetime.timedelta(hours=9)).weekday())
if M and get('cheongyak/summary.json', 'cy_summary.json'):
    run('청약', 'kakao_send_cy.py', 'cy_summary.json', f'--mode={M}')
subprocess.run([sys.executable, 'save_rt.py'])
sys.exit(rc)

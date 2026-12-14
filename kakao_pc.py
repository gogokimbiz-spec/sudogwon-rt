"""GitHub 서버에서 카카오 연결이 안 된 날, 사장님 PC(한국 IP)에서 오늘 카톡을 대신 보냄 (2026-12-14)
- daily.yml 의 notify_pc 잡이 notify(카톡) 실패 때만 실행 / kakao_pc.yml 로 손으로도 실행 가능
- 오늘 요약(summary.json)·전세 요약을 사이트에서 받아 kakao_send.py · kakao_send_jeonse.py 실행
- PC 에는 gh 가 없을 수 있어 GH_TOKEN 을 빼고 돌린 뒤, 새 refresh_token 이 나오면 save_rt.py 가 Secret 에 저장
"""
import os, sys, time, subprocess, urllib.request

SITE = 'https://gogokimbiz-spec.github.io/sudogwon-rt/'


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
rc = 1
if get('summary.json', 'summary.json'):
    rc = subprocess.run([sys.executable, 'kakao_send.py', 'summary.json'], env=env).returncode
    print('실거래 카톡:', '성공' if rc == 0 else f'실패({rc})')
if '--main-only' not in sys.argv and get('jeonse/summary.json', 'jeonse_summary.json'):
    r2 = subprocess.run([sys.executable, 'kakao_send_jeonse.py', 'jeonse_summary.json'], env=env).returncode
    print('전세 카톡:', '성공' if r2 == 0 else f'실패({r2})')
subprocess.run([sys.executable, 'save_rt.py'])
sys.exit(rc)

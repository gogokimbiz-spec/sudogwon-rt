# 카카오 서버 연결이 잠깐 안 될 때(연결 시간 초과 등) 다시 시도 – 2026-12-14
# 12-14 새벽 GitHub 서버에서 kauth.kakao.com 연결이 두 번(05:32·06:32) 시간 초과로 실패해 카톡이 안 감.
# daily.yml·insta.yml 의 카톡 단계가 PYTHONPATH 로 이 폴더를 넣어 두면 파이썬이 시작할 때 자동으로 읽음 (각 카톡 스크립트는 고칠 필요 없음)
# 카카오 주소만 해당: 연결 실패는 20초 제한으로 최대 6번(약 7분) 다시 시도 – 그래도 안 되면 daily.yml notify_pc 잡이 PC(한국 IP)에서 대신 보냄, 카카오가 보낸 오류 응답(HTTP 400 등)은 그대로 둠
import socket, time, urllib.error, urllib.request

_orig = urllib.request.urlopen


def _urlopen(url, data=None, timeout=None, *a, **k):
    full = url if isinstance(url, str) else getattr(url, 'full_url', '')
    if 'kakao.com' not in full:
        return _orig(url, data, timeout, *a, **k) if timeout is not None else _orig(url, data, *a, **k)
    tries = 6
    for i in range(tries):
        try:
            return _orig(url, data, timeout or 20, *a, **k)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
            if i == tries - 1:
                raise
            print(f'카카오 연결 실패({e}) – 60초 뒤 다시 시도 ({i + 1}/{tries - 1})', flush=True)
            time.sleep(60)


urllib.request.urlopen = _urlopen

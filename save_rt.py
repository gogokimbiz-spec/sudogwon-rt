"""카카오가 새 refresh_token 을 주면(.kakao_rt 파일) GitHub Secret KAKAO_REFRESH_TOKEN 에 저장 – PC 실행기용, gh 없이 (2026-12-14)
필요: GH_PAT(Secret 쓰기 권한), GITHUB_REPOSITORY, pynacl
"""
import os, sys, json, base64, urllib.request

p = '.kakao_rt'
if not os.path.exists(p):
    print('새 refresh_token 없음'); sys.exit(0)
rt = open(p).read().strip()
if not rt or rt == os.environ.get('KAKAO_REFRESH_TOKEN', '').strip():
    print('refresh_token 변화 없음'); sys.exit(0)
tok, repo = os.environ.get('GH_PAT', '').strip(), os.environ.get('GITHUB_REPOSITORY', 'gogokimbiz-spec/sudogwon-rt')
if not tok:
    print('::warning::새 refresh_token 을 받았지만 GH_PAT 가 없어 저장하지 못했습니다.'); sys.exit(0)
from nacl import encoding, public
H = {'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json', 'User-Agent': 'save-rt'}
k = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/{repo}/actions/secrets/public-key', headers=H), timeout=30))
box = public.SealedBox(public.PublicKey(k['key'].encode(), encoding.Base64Encoder()))
enc = base64.b64encode(box.encrypt(rt.encode())).decode()
urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/{repo}/actions/secrets/KAKAO_REFRESH_TOKEN',
                       data=json.dumps({'encrypted_value': enc, 'key_id': k['key_id']}).encode(), headers=H, method='PUT'), timeout=30)
print('새 refresh_token 을 Secret 에 저장했습니다.')

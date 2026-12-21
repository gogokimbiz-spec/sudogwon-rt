"""단지 맞대결 게시 (compare_auto.yml, 매주 수요일 12시쯤) – 2026-12-16
사용법:
  python compare_post.py stats <폴더>   → <폴더>/summary.json (숫자 정리) + caption.txt (인스타 릴스 캡션)
  python compare_post.py blog  <폴더>   → 블로그 글 (카드 이미지 = SITE_URL/card.png), summary.json 에 blog_url 저장
  python compare_post.py kakao <폴더>   → 카톡 '나에게 보내기' (카드 이미지 + 블로그 버튼)
<폴더> = compare/out/<날짜> (spec.json, card.png, reel.mp4, reel_thumb.png 가 있는 곳)
필요한 환경변수: blog – BLOGGER_BLOG_ID/CLIENT_ID/CLIENT_SECRET/REFRESH_TOKEN, kakao – KAKAO_REST_KEY/CLIENT_SECRET/REFRESH_TOKEN (+GH_TOKEN),
                 SITE_URL = raw.githubusercontent.com/<저장소>/<커밋>/compare/out/<날짜>/
"""
import os, sys, json, html, subprocess, statistics as st, urllib.request, urllib.parse, urllib.error

MODE, D = sys.argv[1], sys.argv[2].rstrip('/')
S = json.load(open(os.path.join(D, 'spec.json'), encoding='utf-8'))
SITE = (os.environ.get('SITE_URL', '').strip()).rstrip('/') + '/'
esc = html.escape
MAP = 'https://gogokimbiz-spec.github.io/sudogwon-rt/'


def eok(man):
    e, r = divmod(int(round(man)), 10000)
    return f'{e}억 {r:,}' if e and r else f'{e}억' if e else f'{r:,}만'
def won(man): return eok(man) + ('원' if int(round(man)) % 10000 == 0 else '만 원')
def josa(w, a='이', b='가'):
    c = ord(w[-1]) - 0xAC00
    return w + (a if 0 <= c < 11172 and c % 28 else b)


def stats():
    NA, NB = S['title_a'], S['title_b']; A, B = sorted(S['a']), sorted(S['b'])
    y0, y1 = int(min(A[0][0], B[0][0])[:4]), int(max(A[-1][0], B[-1][0])[:4])
    def ymax(rows):
        g = {}
        for r in rows:
            y = int(r[0][:4])
            if y not in g or r[1] > g[y][1]: g[y] = r
        return g
    def ymed(rows):
        g = {}
        for r in rows: g.setdefault(int(r[0][:4]), []).append(r[1])
        return {y: st.median(v) for y, v in g.items()}
    xa, xb, ma, mb = ymax(A), ymax(B), ymed(A), ymed(B)
    years = sorted(set(xa) & set(xb)); common = sorted(set(ma) & set(mb)); k0, k1 = common[0], common[-1]
    picks = [(y1 - 10, '10년 전'), (y1 - 5, '5년 전'), (y1, '지금')] if y1 - y0 >= 10 else [(years[0], ''), (years[len(years) // 2], ''), (years[-1], '지금')]
    picks = [(y if y in years else min(years, key=lambda v: abs(v - y)), lab) for y, lab in picks]
    rounds = []
    for y, lab in picks:
        a, b = xa[y], xb[y]
        rounds.append(dict(year=y, label=lab, a=a[1], b=b[1], a_date=a[0], b_date=b[0], a_floor=a[2], b_floor=b[2],
                           win=NA if a[1] > b[1] else NB if b[1] > a[1] else None))
    ra, rb = (ma[k1] / ma[k0] - 1) * 100, (mb[k1] / mb[k0] - 1) * 100
    sa, sb = sum(r['win'] == NA for r in rounds), sum(r['win'] == NB for r in rounds)
    price_win = NA if sa > sb else NB if sb > sa else None; rate_win = NA if ra > rb else NB
    out = dict(no=S.get('no'), a=NA, b=NB, where=S.get('where', ''), area=S.get('area', '전용 84㎡'), build_a=S.get('build_a'), build_b=S.get('build_b'),
               y0=k0, y1=k1, n_a=len(A), n_b=len(B), rounds=rounds, score=[sa, sb], price_win=price_win, rate_win=rate_win,
               rate_a=round(ra, 1), rate_b=round(rb, 1), med0=[ma[k0], mb[k0]], med1=[ma[k1], mb[k1]],
               gap0=ma[k0] - mb[k0], gap1=ma[k1] - mb[k1], twist=price_win is not None and price_win != rate_win)
    tag = f"#{out['no']:02d} " if out['no'] else ''
    title = f"[단지 맞대결 {tag.strip()}] {NA} vs {NB} | {k1 - k0}년간 어디가 더 올랐을까?".replace('[단지 맞대결 ]', '[단지 맞대결]')
    out['title'] = title
    r0, r2 = rounds[0], rounds[-1]
    lines = [f"🗳️ 앞으로 {k1 - k0}년, 어디가 더 오를까요? 투표해 주세요!", '', f"🥊 단지 맞대결 {tag}| {k1 - k0}년간 어디가 더 올랐을까?", '', f"{NA} vs {NB} ({out['area']})", out['where'], '',
             f"• {r0['label'] or r0['year']}({r0['year']}) 최고가: {NA} {eok(r0['a'])} / {NB} {eok(r0['b'])}",
             f"• {r2['label'] or r2['year']}({r2['year']}) 최고가: {NA} {eok(r2['a'])} / {NB} {eok(r2['b'])}",
             f"• 가격 대결 {sa}:{sb}" + (f" → {price_win} 승" if price_win else ''),
             f"• {k1 - k0}년 상승률(연도별 중앙값): {NA} {ra:+.1f}% vs {NB} {rb:+.1f}%",
             f"• 가격 차이 {eok(abs(out['gap0']))} → {eok(abs(out['gap1']))}", '',
             ('반전! ' if out['twist'] else '') + f"상승률은 {rate_win} 승", '',
             '다음 맞대결 원하는 단지를 댓글로 남겨주세요 👇', '', '자료: ' + S.get('source', '국토교통부 실거래가'),
             '#단지맞대결 #아파트 #실거래가 #부동산 #국평 #아파트값 ' + ' '.join('#' + w.replace(' ', '') for w in dict.fromkeys([NA, NB]))]
    open(os.path.join(D, 'caption.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    json.dump({'option_a': NA[:25], 'option_b': NB[:25]}, open(os.path.join(D, 'poll.json'), 'w', encoding='utf-8'), ensure_ascii=False)   # 인스타 투표 선택지 (12-20)
    json.dump(out, open(os.path.join(D, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(title)


def blog():
    env = {k: os.environ.get(k, '').strip() for k in ['BLOGGER_BLOG_ID', 'BLOGGER_CLIENT_ID', 'BLOGGER_CLIENT_SECRET', 'BLOGGER_REFRESH_TOKEN']}
    if not all(env.values()): print('블로거 설정값이 없어 게시를 건너뜁니다.'); return
    M = json.load(open(os.path.join(D, 'summary.json'), encoding='utf-8')); NA, NB = M['a'], M['b']
    span = M['y1'] - M['y0']; img = SITE + 'card.png'
    P = '<p style="font-size:16px;line-height:1.75">'
    rows = ''.join(f"<tr><td style='padding:8px;border-bottom:1px solid #eee'>{esc(r['label'] or str(r['year']))} ({r['year']})</td>"
                   f"<td style='padding:8px;border-bottom:1px solid #eee;text-align:right;{'font-weight:bold;color:#B43E2B' if r['win'] == NA else ''}'>{esc(won(r['a']))}</td>"
                   f"<td style='padding:8px;border-bottom:1px solid #eee;text-align:right;{'font-weight:bold;color:#284B63' if r['win'] == NB else ''}'>{esc(won(r['b']))}</td>"
                   f"<td style='padding:8px;border-bottom:1px solid #eee;text-align:center'>{esc(r['win'] or '-')}</td></tr>" for r in M['rounds'])
    fast = M['rate_win']; slow = NB if fast == NA else NA
    concl = (f"가격은 {M['score'][0]}:{M['score'][1]}로 {josa(M['price_win'])} 앞섰지만, {span}년 상승률은 {josa(fast)} 더 높았어요. "
             "비싼 단지가 꼭 더 많이 오르는 건 아니라는 걸 보여 주는 사례예요." if M['twist'] else f"{josa(fast)} 가격과 상승률 모두 앞섰어요.")
    parts = [f'<div style="margin:0 0 16px;text-align:center"><img src="{img}" alt="{esc(NA)} vs {esc(NB)} {span}년 실거래 비교" style="width:100%;max-width:540px;height:auto;border-radius:12px"></div>',
             f"{P}{esc(M['where'])}의 {esc(NA)}({M.get('build_a') or '-'}년 준공)와 {esc(NB)}({M.get('build_b') or '-'}년 준공), {esc(M['area'])} 아파트의 "
             f"{span}년 실거래를 비교했어요. {span}년 전에는 가격 차이가 10% 안쪽이던 두 단지예요.</p>",
             '<h3>라운드별 그해 최고가</h3>',
             f'<table style="width:100%;border-collapse:collapse;font-size:15px"><tr style="background:#F4F1EA"><th style="padding:8px;text-align:left">해</th>'
             f'<th style="padding:8px;text-align:right">{esc(NA)}</th><th style="padding:8px;text-align:right">{esc(NB)}</th><th style="padding:8px">승자</th></tr>{rows}</table>',
             f'<h3>{span}년 상승률</h3>',
             f"{P}연도별 중앙값으로 보면 {esc(NA)}는 {esc(won(M['med0'][0]))}에서 {esc(won(M['med1'][0]))}로 <b>{M['rate_a']:+.1f}%</b>, "
             f"{esc(NB)}는 {esc(won(M['med0'][1]))}에서 {esc(won(M['med1'][1]))}로 <b>{M['rate_b']:+.1f}%</b> 올랐어요. "
             f"두 단지 가격 차이는 {esc(eok(abs(M['gap0'])))}에서 {esc(eok(abs(M['gap1'])))}로 {'줄었' if abs(M['gap1']) < abs(M['gap0']) else '벌어졌'}어요.</p>",
             f"<h3>결론</h3>{P}{esc(concl)}</p>",
             '<h3>이렇게 비교했어요</h3>',
             f"{P}국토교통부 아파트 매매 실거래가에서 두 단지의 전용 83~86㎡ 거래만 모았어요({'해제·직거래' if '직거래' in S.get('source', '') else '해제 거래'} 제외, {esc(NA)} {M['n_a']}건 · {esc(NB)} {M['n_b']}건). "
             "그해 최고가는 그해 가장 비싸게 계약된 한 건이고, 상승률은 한 해 거래의 중앙값끼리 비교해서 튀는 거래의 영향을 줄였어요. "
             "거래가 적은 해는 숫자가 크게 흔들릴 수 있으니 흐름으로 봐 주세요.</p>",
             f'<p style="margin:20px 0"><a href="{MAP}" style="display:inline-block;padding:12px 18px;border-radius:12px;background:#284B63;color:#fff;font-weight:bold;text-decoration:none">🏠 수도권 아파트 실거래가 지도 ›</a></p>',
             '<p style="font-size:15px">다음에 비교해 보고 싶은 단지가 있으면 댓글로 남겨 주세요.</p>',
             '<hr><p><small>자료: 국토교통부 실거래가 공개시스템(공공데이터포털 API). 계약 후 30일 안에 신고되므로 최근 거래는 바뀔 수 있어요. 투자 권유가 아닌 참고 자료예요.</small></p>']
    ad_client, ad_slot = os.environ.get('ADSENSE_CLIENT', '').strip(), os.environ.get('ADSENSE_SLOT', '').strip()
    if ad_client and ad_slot:
        parts.insert(4, f'<div style="margin:24px 0"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ad_client}" crossorigin="anonymous"></script>'
                        f'<ins class="adsbygoogle" style="display:block" data-ad-client="{ad_client}" data-ad-slot="{ad_slot}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
                        '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div>')
    tok = json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', urllib.parse.urlencode({
        'client_id': env['BLOGGER_CLIENT_ID'], 'client_secret': env['BLOGGER_CLIENT_SECRET'],
        'refresh_token': env['BLOGGER_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()))['access_token']
    H = {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json; charset=utf-8'}
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'BLOG_OFF')): print('BLOG_OFF 파일이 있어 블로그 자동 글을 건너뜁니다 (12-21, 애드센스 대비)'); sys.exit(0)
    API = f"https://www.googleapis.com/blogger/v3/blogs/{env['BLOGGER_BLOG_ID']}/posts"
    items = json.load(urllib.request.urlopen(urllib.request.Request(API + '/search?' + urllib.parse.urlencode({'q': f'{NA} {NB}', 'fetchBodies': 'false'}), headers=H))).get('items', [])
    same = [p for p in items if p.get('title', '') == M['title']]
    body = json.dumps({'title': M['title'], 'content': ''.join(parts), 'labels': ['단지 맞대결', '아파트 실거래가', '부동산']}).encode()
    if same: r = urllib.request.urlopen(urllib.request.Request(f"{API}/{same[0]['id']}", data=body, headers=H, method='PUT'))
    else: r = urllib.request.urlopen(urllib.request.Request(API, data=body, headers=H, method='POST'))
    post = json.load(r); print('블로그 게시 완료:', post.get('url'))
    M['blog_url'] = post.get('url'); json.dump(M, open(os.path.join(D, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def kakao():
    K = {k: os.environ.get(k, '').strip() for k in ['KAKAO_REST_KEY', 'KAKAO_CLIENT_SECRET', 'KAKAO_REFRESH_TOKEN']}
    if os.path.exists('.kakao_rt'): K['KAKAO_REFRESH_TOKEN'] = open('.kakao_rt').read().strip() or K['KAKAO_REFRESH_TOKEN']
    if not all(K.values()): print('카카오 설정값이 없어 전송을 건너뜁니다.'); return
    M = json.load(open(os.path.join(D, 'summary.json'), encoding='utf-8'))
    link = M.get('blog_url') or 'https://sudogwon-rt.blogspot.com/'
    VER = f"{os.environ.get('GITHUB_RUN_ID', '')}{os.environ.get('GITHUB_RUN_ATTEMPT', '')}"
    tag = f"#{M['no']:02d} " if M.get('no') else ''
    desc = (f"{M['a']} vs {M['b']} · {M['area']}\n가격 {M['score'][0]}:{M['score'][1]} / {M['y1'] - M['y0']}년 상승률 {M['rate_a']:+.0f}% vs {M['rate_b']:+.0f}%"
            + ('\n반전! 상승률은 ' + M['rate_win'] + ' 승' if M['twist'] else ''))
    tpl = {'object_type': 'feed',
           'content': {'title': f"🥊 단지 맞대결 {tag}| {M['y1'] - M['y0']}년간 어디가 더 올랐을까?", 'description': desc[:200],
                       'image_url': f'{SITE}card.png?v={VER}', 'image_width': 1080, 'image_height': 1350,
                       'link': {'web_url': link, 'mobile_web_url': link}},
           'buttons': [{'title': '자세히 보기', 'link': {'web_url': link, 'mobile_web_url': link}}]}
    tok = json.load(urllib.request.urlopen('https://kauth.kakao.com/oauth/token', urllib.parse.urlencode({
        'grant_type': 'refresh_token', 'client_id': K['KAKAO_REST_KEY'], 'client_secret': K['KAKAO_CLIENT_SECRET'],
        'refresh_token': K['KAKAO_REFRESH_TOKEN']}).encode()))
    try:
        res = json.load(urllib.request.urlopen(urllib.request.Request('https://kapi.kakao.com/v2/api/talk/memo/default/send',
              data=urllib.parse.urlencode({'template_object': json.dumps(tpl, ensure_ascii=False)}).encode(),
              headers={'Authorization': 'Bearer ' + tok['access_token']})))
        print('단지 맞대결 카톡:', res)
    except urllib.error.HTTPError as err:
        print('::warning::단지 맞대결 카톡 실패:', err.read().decode('utf-8', 'replace')[:300])
    new_rt = tok.get('refresh_token')
    if new_rt:
        open('.kakao_rt', 'w').write(new_rt)
        if os.environ.get('GH_TOKEN'):
            subprocess.run(['gh', 'secret', 'set', 'KAKAO_REFRESH_TOKEN', '--body', new_rt], check=True)
            print('새 refresh_token 을 Secret 에 저장했습니다.')


{'stats': stats, 'blog': blog, 'kakao': kakao}[MODE]()

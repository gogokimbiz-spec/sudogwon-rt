"""판례 카드 문장 끝을 '~습니다'체로 (12-04 사용자: '있었음·부과함' 말고 '있었습니다·부과했습니다')
기·승·전·결 문장은 polite(), TIP 은 polite_tip(). 이미 '~니다/~요'로 끝나면 그대로 둠.
make_law_story.py(카드 이미지)와 reel/make_reel.py(릴스 글씨·목소리)가 함께 씀.
"""
import re
NOUN_DID = ('기각', '환송', '부정', '배상', '인정', '거절', '확정', '승소', '패소', '판단', '통보', '신청', '청구', '소송', '취소', '과세', '부과', '주장', '반박', '판결', '선고', '항소', '상고',
            '신고', '납부', '제기', '요구', '계약', '매도', '매수', '양도', '등기', '낙찰', '해지', '해제', '반환', '지급', '설정', '요청')   # 12-07 추가
def polite_one(s):
    s = s.rstrip(); end = '.' if s.endswith('.') else ''; s = s.rstrip('.').rstrip()
    rules = [
        (r'([었았였했섰됐겼켰셨혔])음$', r'\1습니다'), (r'있음$', '있습니다'), (r'없음$', '없습니다'),
        (r'들임$', '들였습니다'), (r'힘$', '혔습니다'), (r'됨$', '됐습니다'), (r'함$', '했습니다'), (r'임$', '입니다'),
        (r'([었았였했섰됐겼켰셨혔])다$', r'\1습니다'), (r'한다$', '합니다'), (r'된다$', '됩니다'), (r'이다$', '입니다'),
        (r'있다$', '있습니다'), (r'없다$', '없습니다'),
        (r' 편$', ' 편을 들었습니다'), (r'위험$', '위험이 있습니다'), (r'여지$', '여지가 있습니다'), (r'기준$', '기준입니다'),
    ]
    if re.search(r'(습니다|니다|세요|요)$', s): return s + end
    for a, b in rules:
        if re.search(a, s): return re.sub(a, b, s) + '.'
    if s.endswith(NOUN_DID): return s + '했습니다.'
    return s + end

def polite(text):
    parts = re.split(r'(?<=\.)\s+', str(text or '').strip())
    out = []
    for p in parts:
        if not p: continue
        # 'A 들임 → B' 처럼 화살표 앞 '~음/함/됨/임'도 바꿈
        p = re.sub(r'(\S*(?:음|함|됨|임|힘))(\s*→)', lambda m: polite_one(m.group(1)).rstrip('.') + m.group(2), p)
        out.append(polite_one(p))
    return ' '.join(out)

def polite_tip(t):
    t = str(t or '').strip().rstrip('.')
    for a, b in ((r'(확인|체크|점검|주의|검토|대비|보관|확보|기록|준비)$', r'\1하세요'), (r'위험$', '위험이 있습니다'), (r'여지$', '여지가 있습니다'), (r'기준$', '기준입니다')):
        if re.search(a, t): return re.sub(a, b, t)
    return t

"""자동 조합(compare/pick.json) + 받은 10년 실거래(compare/<코드>_<동>/trade_*.json) → 카드·릴스 입력 spec.json
사용법: python build_compare_spec.py <out_dir>    → <out_dir>/spec.json, compare/used.json 에 이번 짝 추가
- 전용 83~86㎡(국평) · 해제 제외 · 직거래 제외(거래구분이 있는 행만)
- 회차 번호(no) = used.json 에 들어간 순서 (#01 = 분당파크뷰 vs 상록우성)
"""
import os, sys, json, glob

OUT = sys.argv[1] if len(sys.argv) > 1 else 'compare/out'
P = json.load(open('compare/pick.json', encoding='utf-8'))
used = []
try: used = json.load(open('compare/used.json', encoding='utf-8'))
except Exception: pass


def rows_of(side):
    c = P[side]; out = []
    for f in sorted(glob.glob(f"compare/{c['code']}_{c['dong']}/trade_*.json")):
        for r in json.load(open(f, encoding='utf-8')):
            if r[1] != c['apt'] or not 83 <= r[2] <= 86 or r[5] == 'O': continue
            if len(r) > 7 and r[7] == '직거래': continue
            out.append([r[0], r[4], r[3]])
    return sorted(out)


A, B = rows_of('a'), rows_of('b')
if len(A) < 5 or len(B) < 5: sys.exit(f'거래가 너무 적습니다: {len(A)} / {len(B)}')
a, b = P['a'], P['b']
same = a['region'] == b['region']
where = f"{a['region']} {a['dong']}" + ('' if a['dong'] == b['dong'] else f"·{b['dong']}") if same else f"{a['region']} {a['dong']} · {b['region']} {b['dong']}"
key = P['key']
if key not in used: used.append(key)
spec = dict(title_a=a['name'], title_b=b['name'], build_a=a['build'], build_b=b['build'], where=where, area='전용 84㎡',
            pill='단지 맞대결 · 전용 84㎡', sub2=f'{where} · 전용 84㎡', sub=f'{where} · 전용 84㎡', no=used.index(key) + 1,
            a=A, b=B, source='국토교통부 실거래가 · 해제·직거래 제외')
os.makedirs(OUT, exist_ok=True)
json.dump(spec, open(os.path.join(OUT, 'spec.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(used, open('compare/used.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"#{spec['no']:02d} {a['name']} ({len(A)}건) vs {b['name']} ({len(B)}건) – {where}")

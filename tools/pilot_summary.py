"""先行册沙箱首跑汇总（WYG 账号 B 2026-12-07）：整册／正文放行率、待审原因、放行低的正文页、对位失败页。
用法：python3 pilot_summary.py <产物目录> <数据目录 books/> <册>"""
import json, sys, glob, os, collections, re, yaml
prod, books, v = sys.argv[1:4]
y = yaml.safe_load(open(f'{books}/{v}.yaml'))
def expand(rs):
    s = set()
    for r in rs or []:
        for part in str(r).split(','):
            a, _, b = part.partition('-'); s.update(range(int(a), int(b or a) + 1))
    return s
pk = y.get('page_kinds') or {}
special = {k: expand(r) for k, r in pk.items() if isinstance(r, list)}
spec_all = set().union(*special.values()) if special else set()
tot = collections.Counter(); body = collections.Counter(); reasons = collections.Counter(); kinds = collections.Counter()
low = []; pages = 0
for f in sorted(glob.glob(f'{prod}/{v}/decide_gate/p*.json')):
    p = int(os.path.basename(f)[1:5]); m = json.load(open(f))['decide_gate']['metrics']
    pages += 1
    tot['cells'] += m['n_cells']; tot['admit'] += m['n_admit']
    k = next((k for k, s in special.items() if p in s), 'body')
    kinds[k] += m['n_cells']
    if k == 'body':
        body['cells'] += m['n_cells']; body['admit'] += m['n_admit']
        if m['n_cells'] >= 20 and m['admit_rate'] < 0.8: low.append((p, m['n_admit'], m['n_cells']))
    cd = f'{prod}/{v}/char_decide/p{p:04d}.json'
    if os.path.exists(cd):
        for c in json.load(open(cd))['char_decide']['columns']:
            for ch in c.get('chars', []):
                if not ch.get('admit'): reasons[(k, ch.get('pending_reason'))] += 1
n_pages_dir = len(glob.glob(f'{prod}/{v}/border_detect/p*.json'))
r = lambda c: round(c['admit'] / c['cells'] * 100, 2) if c['cells'] else None
print(json.dumps({'vol': v, 'pages_gated': pages, 'pages_border': n_pages_dir, 'cells': tot['cells'], 'admit_pct': r(tot),
  'body_cells': body['cells'], 'body_admit_pct': r(body), 'pending': tot['cells'] - tot['admit'],
  'cells_by_kind': dict(kinds), 'pending_by_reason': {f'{a}/{b}': n for (a, b), n in reasons.most_common(15)},
  'low_body_pages(<80%)': low[:40], 'n_low_body_pages': len(low)}, ensure_ascii=False, indent=1))
fail = []
for f in sorted(glob.glob(f'{prod}/{v}/align_ref/p*.json')):
    p = int(os.path.basename(f)[1:5]); a = json.load(open(f))['align_ref']
    k = next((k for k, s in special.items() if p in s), 'body')
    if k != 'body': continue
    if not a.get('anchored') or not any(c.get('align_op') == 'equal' for c in a.get('chars', [])): fail.append(p)
print('align_fail_body_pages', fail)

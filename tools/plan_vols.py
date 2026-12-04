#!/usr/bin/env python3
"""按卷边界把一部书的正文 djvu 页切成「册」草稿（WYG 2026-12-04）。
用法：python3 plan_vols.py <书名(参校本 book.name)> <册号列表,逗号> [--target 50] [--dz DIR] [--out out.json]
输入：殆知阁 NNNN.jsonl（https://sikuquanshu.daizhige.org/data/NNNN.jsonl）。
规则：只取 book.name==书名 的记录；一个 djvu 页＝Commons 一页；按 roll（卷）起点切，累计页数 ≥ target 后在下一个卷起点切；
不跨 Commons 册。输出每册：Commons 册、djvu 起止、页数、含卷名首尾、卷数。
"""
import json, sys, argparse, collections
ap = argparse.ArgumentParser()
ap.add_argument('name'); ap.add_argument('vols')
ap.add_argument('--target', type=int, default=50)
ap.add_argument('--dz', default='/tmp/claude-0/dzg')
ap.add_argument('--out')
a = ap.parse_args()
plan = []
for v in a.vols.split(','):
    recs = [json.loads(l) for l in open(f'{a.dz}/{v}.jsonl', encoding='utf-8')]
    recs = [r for r in recs if r['book']['name'] == a.name]
    if not recs: continue
    pages = collections.OrderedDict()  # djvu -> {rolls:[name in order]}
    for r in recs:
        p = pages.setdefault(r['djvu'], {'rolls': [], 'cover': 0})
        if r.get('cover'): p['cover'] += 1
        rn = (r.get('roll') or {}).get('name')
        if rn and (not p['rolls'] or p['rolls'][-1] != rn): p['rolls'].append(rn)
    # 每页的"新卷起点"：该页里出现了与上一页末尾不同的卷名
    last = None; starts = set()
    for d, p in pages.items():
        for i, rn in enumerate(p['rolls']):
            if rn != last: starts.add(d) if True else None; break
        if p['rolls']: last = p['rolls'][-1]
    ds = list(pages)
    cur = []; vols = []
    def flush():
        if cur: vols.append(list(cur)); cur.clear()
    for d in ds:
        if len(cur) >= a.target and d in starts: flush()
        cur.append(d)
    flush()
    for g in vols:
        rolls = []
        for d in g:
            for rn in pages[d]['rolls']:
                if not rolls or rolls[-1] != rn: rolls.append(rn)
        plan.append({'vol': v, 'start': g[0], 'end': g[-1], 'pages': g[-1] - g[0] + 1, 'dpages': len(g),
                     'rolls_n': len(rolls), 'first': rolls[0] if rolls else '', 'last': rolls[-1] if rolls else ''})
for i, p in enumerate(plan, 1): p['no'] = i
if a.out: json.dump(plan, open(a.out, 'w'), ensure_ascii=False, indent=1)
for p in plan: print(p['no'], p['vol'], p['start'], p['end'], p['pages'], p['rolls_n'], p['first'], '…', p['last'])
print('册数', len(plan), '页数', sum(p['dpages'] for p in plan))

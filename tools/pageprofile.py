#!/usr/bin/env python3
"""每部书的页型预判：表卷（roll 名含「表」）djvu 页段、目录页、御制页、无文字页、版式分布（cap/ncol）、小注占比（WYG 2026-12-04）。
用法：python3 pageprofile.py <书名> <册号,…> [--dz DIR] [--json out]"""
import json, sys, re, collections, argparse
ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('vols')
ap.add_argument('--dz', default='/tmp/claude-0/dzg'); ap.add_argument('--json')
a = ap.parse_args()
def runs(ps):
    ps = sorted(set(ps)); out = []; s = p = None
    for x in ps:
        if s is None: s = p = x
        elif x == p + 1: p = x
        else: out.append((s, p)); s = p = x
    if s is not None: out.append((s, p))
    return out
res = {'name': a.name, 'vols': {}}
tot = collections.Counter()
for v in a.vols.split(','):
    recs = [json.loads(l) for l in open(f'{a.dz}/{v}.jsonl', encoding='utf-8')]
    recs = [r for r in recs if r['book']['name'] == a.name]
    geom = collections.Counter((r['geom'].get('cap'), r['geom'].get('ncol')) for r in recs if not r.get('cover'))
    table_pages = set(); mulu = set(); yuzhi = set(); empty = set(); kaozheng = set(); cover = set()
    for r in recs:
        rn = (r.get('roll') or {}).get('name') or ''
        d = r['djvu']
        if r.get('cover'): cover.add(d)
        if re.search(r'表$|表[上下]?$|年表|世表|世系', rn) and not rn.endswith('考證'): table_pages.add(d)
        if rn in ('目録', '目錄') or rn.startswith('目'): mulu.add(d)
        if rn.startswith('御製') or rn.startswith('御制'): yuzhi.add(d)
        if rn.endswith('考證'): kaozheng.add(d)
        if not r['cols'] and not r.get('cover'): empty.add(d)
    # 小注占比：runs 里 t != text
    nj = ntot = 0
    for r in recs:
        for c in r['cols']:
            for run in c['runs']:
                ntot += 1
                if run.get('t') != 'text': nj += 1
    res['vols'][v] = {'djvu_pages': len(set(r['djvu'] for r in recs)), 'records': len(recs), 'geom': {str(k): n for k, n in geom.most_common(6)},
        'table_runs': runs(table_pages), 'mulu_runs': runs(mulu), 'yuzhi_runs': runs(yuzhi), 'empty_runs': runs(empty), 'cover_runs': runs(cover),
        'kaozheng_pages': len(kaozheng), 'run_nontext_ratio': round(nj / max(ntot, 1), 3)}
    for k, n in geom.items(): tot[k] += n
res['geom_total'] = {str(k): n for k, n in tot.most_common(8)}
if a.json: json.dump(res, open(a.json, 'w'), ensure_ascii=False, indent=1)
print(a.name, '版式分布', res['geom_total'])
for v, x in res['vols'].items():
    print(v, {k: x[k] for k in ('djvu_pages', 'table_runs', 'mulu_runs', 'yuzhi_runs', 'empty_runs', 'cover_runs', 'kaozheng_pages', 'run_nontext_ratio')})

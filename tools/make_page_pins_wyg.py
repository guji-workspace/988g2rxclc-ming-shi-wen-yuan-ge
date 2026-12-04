# -*- coding: utf-8 -*-
"""文渊阁二十四史：生成 align_ref 的页钉位表 page_pins.jsonl（改自汉书 make_page_pins.py，WYG 2026-12-04）。
对应规则同汉书：殆知阁一条记录＝一个开：页码尾 a＝上开、b＝下开；一张图（djvu 一叶）分上开（a 右半 h0、b 左半 h1）、
下开（c 右 h0、d 左 h1）；册内第 k 页＝该册 djvu 范围内拆页表的第 k 行；没有对应整理本开的页不钉。
用法：make_page_pins_wyg.py <书名> <jsonl目录> <整理本txt> <plan.json> <splits目录> <out.jsonl> [--vols-num-width 2]
splits 目录里有 splits_<Commons 册>.json（mk_splits 输出）。"""
import json, sys, os
name, src, corpus, plan_p, spdir, out = sys.argv[1:7]
width = 3 if len(json.load(open(plan_p, encoding='utf-8'))) >= 100 else 2
heads = {}
for ln in open(corpus, encoding='utf-8'):
    if ln.startswith('#@'):
        h = ln[2:].strip(); rid, page, hh = h.split()
        heads[(rid, hh)] = h
plan = json.load(open(plan_p, encoding='utf-8'))
vols = sorted({p['vol'] for p in plan})
rec = {}
for n in vols:
    for l in open(os.path.join(src, f'{n}.jsonl'), encoding='utf-8'):
        d = json.loads(l)
        if (d.get('book') or {}).get('name') != name or d.get('cover') or not d.get('cols'): continue
        rec[(n, d['djvu'], d['page'][-1])] = d['id']
sp = {n: json.load(open(os.path.join(spdir, f'splits_{n}.json'), encoding='utf-8')) for n in vols if os.path.exists(os.path.join(spdir, f'splits_{n}.json'))}
n_pin = n_all = 0
with open(out, 'w', encoding='utf-8') as f:
    for p in plan:
        n = p['vol']
        if n not in sp: continue
        rows = [r for r in sp[n] if p['start'] <= r['ia_leaf'] <= p['end']]
        for k, r in enumerate(rows, 1):
            n_all += 1
            part = r['canvas_seq'][-1]
            rid = rec.get((n, r['ia_leaf'], 'b' if part in 'cd' else 'a'))
            head = heads.get((rid, 'h0' if part in 'ac' else 'h1')) if rid else None
            if head:
                f.write(json.dumps({'book': f"{p['no']:0{width}d}", 'page': k, 'head': head}, ensure_ascii=False) + '\n'); n_pin += 1
print(f'钉 {n_pin}/{n_all} 页 → {out}')

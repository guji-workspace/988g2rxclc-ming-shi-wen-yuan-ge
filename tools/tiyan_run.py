#!/usr/bin/env python3
"""先行册体检试跑（WYG 2026-12-04）：给册写最小册 yaml（在数据目录）、取图、抽页跑到 cell_shrink、汇总 cut_gate。
用法：tiyan_run.py <书仓目录> <book_id> <册号,…> [--n 12] [--pages 册:页,页;册:页…]
环境：PATH 含 guji；GUJI_DATA_TOKEN 读令牌即可（取图、拉语料）；产物落 /tmp/claude-0/prod_<id>。"""
import sys, os, json, subprocess, argparse, glob, collections
ap = argparse.ArgumentParser(); ap.add_argument('repo'); ap.add_argument('bid'); ap.add_argument('vols')
ap.add_argument('--n', type=int, default=12); ap.add_argument('--pages', default='')
a = ap.parse_args()
env = dict(os.environ, GUJI_PRODUCTS_DIR=f'/tmp/claude-0/prod_{a.bid}', GUJI_AUTO_BACKFILL='0')
os.makedirs(env['GUJI_PRODUCTS_DIR'], exist_ok=True)
data = f'/root/.guji-data/main/{a.bid}'
custom = {}
for seg in filter(None, a.pages.split(';')):
    v, ps = seg.split(':'); custom[v] = ps
summary = {}
for v in a.vols.split(','):
    y = f'{data}/books/{v}.yaml'
    if not os.path.exists(y):
        open(y, 'w', encoding='utf-8').write(f'id: "{v}"\ntitle: 体检册 {v}\nraw_dir: data_full/{v}\nraw_pattern: "{{page}}.png"\ncv_version: "0.10.31"\ndev_set: []\n')
    subprocess.run(['guji', 'start', 'source', 'pull', v, '-w', a.repo], env=env, check=True, capture_output=True)
    n = len(glob.glob(f'{a.repo}/data_full/{v}/*.png'))
    pages = custom.get(v) or ','.join(str(1 + round(i * (n - 1) / (a.n - 1))) for i in range(a.n))
    r = subprocess.run(['guji', 'pipeline', 'guji_default', v, '-w', a.repo, '--pages', pages, '--to', 'cell_shrink', '--no-pack'], env=env, capture_output=True, text=True)
    (open(f'/tmp/claude-0/tiyan_{a.bid}_{v}.log', 'w')).write(r.stdout + r.stderr)
    rows = []
    for f in sorted(glob.glob(f"{env['GUJI_PRODUCTS_DIR']}/{v}/cut_gate/p*.json")):
        g = json.load(open(f))['gate_manifest']; p = int(os.path.basename(f)[1:5])
        if str(p) not in pages.split(','): continue
        rej = collections.Counter(x for c in g['columns'] for x in c['reject'])
        rows.append({'page': p, 'admitted': g['admitted'], 'ncol': len(g['columns']), 'reject': dict(rej)})
    summary[v] = {'pages_run': pages, 'n_pages_in_vol': n, 'rows': rows, 'rc': r.returncode}
    ok = sum(1 for x in rows if x['admitted'])
    print(f'册{v}: 共 {n} 页，抽 {len(rows)} 页，闸放行 {ok}；rc={r.returncode}')
    for x in rows:
        if not x['admitted']: print('   未放行', x['page'], x['ncol'], '列', x['reject'])
json.dump(summary, open(f'/tmp/claude-0/tiyan_{a.bid}.json', 'w'), ensure_ascii=False, indent=1)

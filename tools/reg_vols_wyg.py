"""文渊阁二十四史：按册划分把 Commons 册 djvu 切成各书的册并登记页表（改自汉书 reg_vols.py，WYG 2026-12-04）。
用法: reg_vols_wyg.py <book_id> <src目录> <plan.json> [--dry-run] [--only 1,2,3] [--by WYG]
src 目录需有: djvu/<册>.djvu、commons_info.txt（INFO{json} 行，含 n/title/url/sha1/…）、splits_<册>.json（mk_splits 输出，vol 字段任意）。
plan.json 是 plan_vols.py 的输出：[{no, vol(Commons 册号), start, end, …}]；册号按册数定宽（<100 册 2 位，≥100 册 3 位）。
环境: 用 guji-manager 的 python；GUJI_DATA_TOKEN_PROD 在环境变量里。"""
import sys, json, os, argparse
from pathlib import Path
from guji_manager.datastore import sources as S
from guji_manager import cli_source as C
ap = argparse.ArgumentParser(); ap.add_argument('book_id'); ap.add_argument('src'); ap.add_argument('plan')
ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--only'); ap.add_argument('--by', default='WYG'); ap.add_argument('--why', default='')
ap.add_argument('--title', default='')
a = ap.parse_args()
BOOK = WS = a.book_id
SRC = Path(a.src)
plan = json.load(open(a.plan, encoding='utf-8'))
width = 3 if len(plan) >= 100 else 2
only = {int(x) for x in a.only.split(',')} if a.only else None
info = {}
for l in open(SRC / 'commons_info.txt'):
    if 'INFO' in l:
        d = json.loads(l[l.index('{'):]); info[d['n']] = d
src = C._src()
files = sorted({p['vol'] for p in plan if only is None or p['no'] in only})
rec_of, zips, rows_of = {}, {}, {}
for name in files:
    rec_of[name] = S.commons_source(SRC / 'djvu' / f'{name}.djvu', info[name])
    rows_of[name] = json.load(open(SRC / f'splits_{name}.json'))
def zip_of(name):
    if name not in zips:
        z = SRC / f'leaves_{name}.zip'
        if not z.exists(): S.djvu_to_zip(SRC / 'djvu' / f'{name}.djvu', z)
        zips[name] = z
    return zips[name]
first_of = {}
for p in plan: first_of.setdefault(p['vol'], p['no'])
for p in plan:
    no, name, lo, hi = p['no'], p['vol'], p['start'], p['end']
    if only and no not in only: continue
    vol = f'{no:0{width}d}'
    rec = dict(rec_of[name])
    if not a.dry_run:
        if name not in {k for k, v in rec_of.items() if v.get('r2')}:
            rec['r2'] = S.store_original(src, BOOK, f'{first_of[name]:0{width}d}', rec)
            rec_of[name]['r2'] = rec['r2']
        else:
            rec['r2'] = rec_of[name]['r2']
    rows = [dict(r, vol=vol) for r in rows_of[name] if lo <= r['ia_leaf'] <= hi]
    # 用源件真实页数，不用拆页表里最大的叶号：拆页表不收的末叶（封底照片等）不在 skip 里会被整页收进每一册（明史 0297 末叶 789，12-07 修）
    import subprocess
    nleaf = int(subprocess.run(['djvused', '-e', 'n', str(SRC / 'djvu' / f'{name}.djvu')], capture_output=True, text=True, check=True).stdout)
    skip = set(range(1, max(nleaf, hi) + 1)) - set(range(lo, hi + 1))
    pages, blobs = S.build_from_zip(zip_of(name), splits=C._load_splits(rows, vol), skip=skip)
    print(f'册{vol}: Commons {name} djvu {lo}–{hi}（{hi - lo + 1} 页）→ {len(pages)} 个半叶页，{sum(len(x) for x in blobs.values()) / 1e6:.1f} MB', flush=True)
    if a.dry_run: continue
    table = S.new_table(BOOK, vol, ws=WS, book=vol, sources=[{'key': 's1', **rec}], pages=pages, decoder='ddjvu')
    try:
        out = S.publish(src, table, blobs, by=a.by, why=a.why or f'{a.title}文淵閣本按卷分冊：第{no}册（Commons {name}冊.djvu 第{lo}–{hi}页，一页拆四个半叶）')
    except S.TableConflict:
        print(f'  册{vol} 已在 R2，沿用', flush=True)
        S.write_pointer(src, WS, vol, BOOK, vol)
        continue
    S.write_pointer(src, WS, vol, BOOK, vol)
    print(f'  ✓ 发布 {BOOK}/{vol} r{out["rev"]:03d}：{out["n_pages"]} 页', flush=True)

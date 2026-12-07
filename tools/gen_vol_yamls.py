"""为未建册 yaml 的册生成册配置（最小字段＋整理本＋页钉位＋页型草稿），写进数据目录 books/。
页型草稿同 tools/page_kinds_draft.py：参校本无文字页→table，目录页→roster；未看图核。
用法：gen_vol_yamls.py <书名> <key> <数据目录> <vols_plan.json> <pageprofile.json> <splits目录>"""
import json, sys, os
name, key, data, plan_p, prof_p, spdir = sys.argv[1:7]
plan = json.load(open(plan_p)); prof = json.load(open(prof_p))
w = 3 if len(plan) >= 100 else 2
def rng(ps):
    ps = sorted(ps); out = []; s = p = None
    for x in ps:
        if s is None: s = p = x
        elif x == p + 1: p = x
        else: out.append((s, p)); s = p = x
    if s is not None: out.append((s, p))
    return [f"{a}-{b}" if a != b else str(a) for a, b in out]
leaves = lambda runs: {d for s, e in runs for d in range(s, e + 1)}
made = 0
for p in plan:
    v = f"{p['no']:0{w}d}"; y = f'{data}/books/{v}.yaml'
    if os.path.exists(y): continue
    x = prof['vols'][p['vol']]; emp = leaves(x['empty_runs']); mulu = leaves(x['mulu_runs'])
    rows = [r for r in json.load(open(f"{spdir}/splits_{p['vol']}.json")) if p['start'] <= r['ia_leaf'] <= p['end']]
    table = [k for k, r in enumerate(rows, 1) if r['ia_leaf'] in emp]
    roster = [k for k, r in enumerate(rows, 1) if r['ia_leaf'] in mulu and r['ia_leaf'] not in emp]
    s = (f'id: "{v}"\ntitle: {name} 第{p["no"]}册\nraw_dir: data_full/{v}\nraw_pattern: "{{page}}.png"\ncv_version: "0.10.31"\ndev_set: []\n'
         f'notes: "Commons {p["vol"]} djvu {p["start"]}–{p["end"]}（{p["first"]}～{p["last"]}）；页型为草稿（参校本无文字页→table、目录页→roster），未看图核（账号 B 12-07）"\n'
         f'references:\n  - {{file: {key}_wyg_daizhige.txt, quality: best, line_is_column: true}}\nparams:\n  align_ref:\n    page_pins: page_pins.jsonl\n')
    kinds = {}
    if table: kinds['table'] = rng(table)
    if roster: kinds['roster'] = rng(roster)
    if kinds: s += 'page_kinds:\n' + ''.join(f'  {k}: {json.dumps(v2)}\n' for k, v2 in kinds.items())
    open(y, 'w', encoding='utf-8').write(s); made += 1
print(name, '新建册 yaml', made)

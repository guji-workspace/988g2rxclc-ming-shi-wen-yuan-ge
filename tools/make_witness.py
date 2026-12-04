# 殆知阁文渊阁 jsonl → 逐列整理本（改自汉书 make_witness.py，WYG 2026-12-04）
# 用法：python3 make_witness.py <cv 仓根> <jsonl 目录> <输出 txt> <书名> <册号,逗号分隔>
# 只收书名等于指定书名的记录（附书不录）；cover 与空 cols 跳过；缺字图占位码（缅甸文）一律记〓（同史记口径，cv #461）。
import json, re, sys
cv, src, out_path = sys.argv[1:4]
BOOK = sys.argv[4]
VOLS = sys.argv[5].split(',')
sys.path.insert(0, cv + '/scripts'); sys.path.insert(0, cv + '/src'); sys.path.insert(0, cv)
from dzg_import import column_line
GLYPH = re.compile(r'[က-႟]')
out = []; n_glyph = 0; n_rec = 0; skipped = {}
for f in VOLS:
    for l in open(f'{src}/{f}.jsonl', encoding='utf-8'):
        d = json.loads(l)
        if d['book']['name'] != BOOK:
            skipped[d['book']['name']] = skipped.get(d['book']['name'], 0) + 1; continue
        if d.get('cover') or not d['cols']: continue
        ncol = d['geom'].get('ncol', 8); by = {c['no']: c for c in d['cols']}
        declared = set(d.get('glyphs') or {})
        def fix(s):
            global n_glyph
            def one(m):
                global n_glyph
                code = f"U+{ord(m.group()):04X}"
                if code not in declared: raise SystemExit(f"{d['id']} 有缅甸文 {code} 但本叶 glyphs 没登记，先人看")
                n_glyph += 1; return '〓'
            return GLYPH.sub(one, s)
        n_rec += 1
        for h in (0, 1):
            out.append(f"#@ {d['id']} {d['page']} h{h}")
            for k in range(h * ncol, (h + 1) * ncol): out.append(fix(column_line(by[k])) if k in by else "")
open(out_path, 'w', encoding='utf-8').write("\n".join(out) + "\n")
print(json.dumps({"records": n_rec, "lines": len(out), "glyph_placeholders": n_glyph, "skipped_other_books": skipped}, ensure_ascii=False))

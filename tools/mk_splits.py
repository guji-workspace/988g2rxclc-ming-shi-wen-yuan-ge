"""diag（detect.py）→ 拆页表。框内：上开 a 右半、b 左半；下开 c 右、d 左；上开无版框的（题名叶等）按墨迹外框裁成一页 a；
下开没墨则不出页；整页无版框的（书衣、封面、目次等）不拆。
用法: mk_splits.py <djvu> <vol> <diag.json> <unsplit页,逗号> <out.json> <report.json>"""
import sys, json
import numpy as np
from detect import dec, SUB
M = 48  # 边距（源图像素）
djvu, vol, diag, unsplit, out, rep = sys.argv[1:7]
unsplit = {int(x) for x in unsplit.split(',') if x}
D = json.load(open(diag))
rows, notes = [], []
import statistics
_h = [b[3] - b[2] for r in D for b in r['blocks'] if b and 2300 <= b[3] - b[2] <= 2800]
MH = int(statistics.median(_h)) if _h else 2580
def add(p, part, x0, y0, x1, y1, W, H):
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    rows.append({'vol': vol, 'ia_leaf': p, 'canvas_seq': f'{p:04d}{part}', 'xywh': [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]})
for r in D:
    p, W, H, ys = r['page'], r['W'], r['H'], r['ysplit']
    if p in unsplit: notes.append({'page': p, 'kind': 'unsplit'}); continue
    top, bot = r['blocks']
    # 修正：版框高度塌缩（探到的只是一条框线，或 ysplit 落在字上）时，按本册版框高度中位数补齐（宋史 0282/0283/0286，WYG 12-04）
    if top and top[3] - top[2] < 0.8 * MH: top = [top[0], top[1], top[2], top[2] + MH]
    if bot and bot[3] - bot[2] < 0.8 * MH:
        bot = [bot[0], bot[1], bot[3] - MH, bot[3]] if bot[2] + MH > H - 100 else [bot[0], bot[1], bot[2], bot[2] + MH]
    d = None
    parts = []
    for name, blk, (y0, y1), pp in (('top', top, (0, ys), 'ab'), ('bot', bot, (ys, H), 'cd')):
        if blk:
            x0, x1, t, b = blk; xm = (x0 + x1) // 2
            add(p, pp[0], xm, t - M, x1 + M, b + M, W, H)
            add(p, pp[1], x0 - M, t - M, xm, b + M, W, H)
        else:
            if d is None: d = dec(djvu, p)
            seg = d[y0 // SUB:y1 // SUB]
            if name == 'bot': seg = seg[:max(0, seg.shape[0] - 40 // 1)]  # 去掉页脚标签（约 160px/4）
            ink = seg.mean(1) > 0.004 if seg.size else np.array([])
            cols = seg.mean(0) > 0.004 if seg.size else np.array([])
            if ink.sum() < 100 // 1 or not cols.any():
                notes.append({'page': p, 'kind': f'{name}-blank-omitted'}); continue
            yy = np.where(ink)[0]; xx = np.where(cols)[0]
            add(p, pp[0], xx.min() * SUB - M, (y0 // SUB + yy.min()) * SUB - M, xx.max() * SUB + M, (y0 // SUB + yy.max()) * SUB + M, W, H)
            notes.append({'page': p, 'kind': f'{name}-frameless-one-page'})
json.dump(rows, open(out, 'w'), ensure_ascii=False)
json.dump(notes, open(rep, 'w'), ensure_ascii=False)
import collections
print(len(rows), 'rows;', collections.Counter(n['kind'] for n in notes))

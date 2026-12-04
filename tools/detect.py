"""文淵閣影印页（一页上下两开、每开左右两半叶）→ 每页的两开版框位置。输出诊断 JSON，再由 mk_splits.py 出拆页表。
用法: detect.py <djvu> <diag.json>"""
import sys, io, json, subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
SUB = 4
def dec(djvu, p):
    out = subprocess.run(['ddjvu', '-format=pnm', f'-subsample={SUB}', f'-page={p}', djvu, '-'], capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(out)).convert('L')) < 128
def block(d, y0, y1):
    """[y0,y1) 里找版框：返回 (x0,x1,top,bot) 或 None（缩小图坐标）"""
    seg = d[y0:y1]
    if seg.shape[0] < 50: return None
    cf = seg.mean(0)
    ref = np.percentile(cf, 99.5)
    if ref < 0.25: return None
    cols = np.where(cf > 0.6 * ref)[0]
    x0, x1 = int(cols.min()), int(cols.max())
    if x1 - x0 < seg.shape[1] * 0.4: return None
    rf = seg[:, x0:x1 + 1].mean(1)
    rows = np.where(rf > 0.6 * np.percentile(rf, 99.5))[0]
    return x0, x1, int(rows.min()) + y0, int(rows.max()) + y0
def one(a):
    djvu, p = a
    d = dec(djvu, p); h, w = d.shape
    rows = d.mean(1)
    lo, hi = int(h * 0.40), int(h * 0.60)
    k = np.convolve(rows, np.ones(9) / 9, 'same')
    ys = lo + int(np.argmin(k[lo:hi]))
    res = {'page': p, 'W': w * SUB, 'H': h * SUB, 'ysplit': ys * SUB, 'ymin_ink': round(float(k[ys]), 4), 'blocks': []}
    for y0, y1 in ((0, ys), (ys, h)):
        b = block(d, y0, y1)
        res['blocks'].append(None if b is None else [v * SUB for v in b])
    return res
if __name__ == '__main__':
    djvu, out = sys.argv[1:3]
    n = int(subprocess.run(['djvused', '-e', 'n', djvu], capture_output=True, text=True).stdout)
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(one, [(djvu, p) for p in range(1, n + 1)]))
    json.dump(res, open(out, 'w'))
    print(n, 'pages;', sum(1 for r in res if all(r['blocks'])), 'both blocks found')

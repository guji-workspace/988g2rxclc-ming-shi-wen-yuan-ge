import sys, io, json, subprocess
from PIL import Image, ImageDraw
djvu, sp, out = sys.argv[1:4]; pages = [int(x) for x in sys.argv[4:]]
rows = json.load(open(sp)); tiles = []
cols = ['red', 'blue', 'green', 'orange']
for p in pages:
    raw = subprocess.run(['ddjvu', '-format=pnm', '-subsample=8', f'-page={p}', djvu, '-'], capture_output=True).stdout
    im = Image.open(io.BytesIO(raw)).convert('RGB'); dr = ImageDraw.Draw(im)
    for r in rows:
        if r['ia_leaf'] == p:
            x, y, w, h = [v / 8 for v in r['xywh']]
            dr.rectangle([x, y, x + w, y + h], outline=cols['abcd'.index(r['canvas_seq'][-1])], width=2)
            dr.text((x + 4, y + 4), r['canvas_seq'][-1], fill=cols['abcd'.index(r['canvas_seq'][-1])])
    dr.text((2, 2), str(p), fill=(255, 0, 255)); tiles.append(im)
W = max(t.width for t in tiles); H = max(t.height for t in tiles); c = min(6, len(tiles))
S = Image.new('RGB', (c * W, ((len(tiles) + c - 1) // c) * H), 'white')
for j, t in enumerate(tiles): S.paste(t, ((j % c) * W, (j // c) * H))
S.save(out)

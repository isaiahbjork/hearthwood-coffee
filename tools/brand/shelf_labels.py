"""Put the real labels on the small blank colour panels of bags standing on a shelf (the tasting-bar photo).
Finds each panel as a hole in a cream bag, picks the label whose colour is nearest, and maps it with relabel.py.
usage: shelf_labels.py photo.jpg out.jpg x0,y0,x1,y1   (the box around the shelves)"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('PLAIN', '1'); os.environ.setdefault('FIT', '1'); os.environ.setdefault('QUAD', '1')
import relabel

HERE = os.path.dirname(os.path.abspath(__file__)); LBL = os.path.join(HERE, '..', '..', 'labels')
COLOURS = {'ethiopia': '#5F7891', 'kenya': '#6F4A5C', 'colombia': '#A4503F', 'guatemala': '#66734F', 'hearthside': '#3A3937'}


def main(photo, out, box):
    img = cv2.imread(photo); x0, y0, x1, y1 = box
    roi = img[y0:y1, x0:x1]
    lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB).astype(np.float32)
    cream = ((lab[..., 0] > 165) & (np.abs(lab[..., 1] - 128) < 14) & (np.abs(lab[..., 2] - 135) < 24)).astype(np.uint8)
    cream = cv2.morphologyEx(cream, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    ff = cream.copy() * 255; h, w = ff.shape; m = np.zeros((h + 2, w + 2), np.uint8); inv = ff.copy()
    cv2.floodFill(inv, m, (0, 0), 255); filled = (ff | cv2.bitwise_not(inv)) > 0
    holes = (filled & (cream == 0)).astype(np.uint8)
    holes = cv2.morphologyEx(holes, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(holes)
    panels = []
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area < 1800 or bw < 40 or bh < 40 or not (0.5 < bw / bh < 1.8) or area < 0.6 * bw * bh:
            if area > 800: print('skipped', x + x0, y + y0, bw, bh, area)
            continue
        comp = (lb == i)
        mean = cv2.cvtColor(np.uint8([[roi[comp].mean(0)]]), cv2.COLOR_BGR2LAB).astype(np.float32)[0, 0]
        best = min(COLOURS, key=lambda k: np.linalg.norm(relabel.hex2lab(COLOURS[k]) - mean))
        # the bags face the camera, so each panel is close to an upright rectangle: take the rows and columns that are
        # mostly panel (this also drops the thin printed line under the panel that can join it)
        rows_on = np.where(comp[y:y + bh, x:x + bw].mean(1) > 0.6)[0]; cols_on = np.where(comp[y:y + bh, x:x + bw].mean(0) > 0.6)[0]
        if len(rows_on) < 20 or len(cols_on) < 20: continue
        ty, by_, lx, rx = y + rows_on[0], y + rows_on[-1], x + cols_on[0], x + cols_on[-1]
        corners = [(lx + x0, ty + y0), (rx + x0, ty + y0), (rx + x0, by_ + y0), (lx + x0, by_ + y0)]
        bgr = roi[comp].mean(0); hexcol = '#%02X%02X%02X' % (int(bgr[2]), int(bgr[1]), int(bgr[0]))
        panels.append((best, hexcol, (x + x0 - 6, y + y0 - 6, x + x0 + bw + 6, y + y0 + bh + 6), corners))
    if os.environ.get('ORDER'):
        # the shelf was shot in a known order, left to right on each shelf: trust it over the colour guess
        order = os.environ['ORDER'].split(','); rows = {}
        for p in panels: rows.setdefault(p[2][1] // 150, []).append(p)
        panels = [(order[i], p[1], p[2], p[3]) for r in rows.values() for i, p in enumerate(sorted(r, key=lambda p: p[2][0]))]
    print(len(panels), 'panels:', [p[0] for p in sorted(panels, key=lambda p: (p[2][1] // 150, p[2][0]))])
    cur = photo
    for k, hexcol, b, corners in panels:
        relabel.main(cur, os.path.join(LBL, f'label-{k}.png'), out, hexcol, b, 1, corners); cur = out
    os.remove(out.rsplit('.', 1)[0] + '-mask.jpg')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')])

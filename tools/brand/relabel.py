"""Put the designed label onto the coloured label panel of a new bag photo, following the panel's real outline
(a Coons patch built from its four edges, so a label that curves with the bag curves too), lit by the photo's
own shading.

usage: relabel.py photo.jpg label.png out.jpg "#5F7891" [x0,y0,x1,y1] [grow_px]
  colour  the coffee's label colour (the panel is found by colour inside the optional box)
  grow_px dilates the found panel so none of the generated print shows at the edge (default 3)
Env TOL (colour tolerance, default 22); QUAD=1 (with corners) maps onto the straight quad of the given corners;
OCCLUDE=1 keeps whatever covers the panel (fingers) in front;
FIT=1 pads the label to the panel's shape rather than stretching it; PLAIN=1 when the generated panel is blank (shading read from all of it).
Writes out-mask.jpg for checking."""
import sys, os, numpy as np, cv2
from scipy.interpolate import griddata


def hex2lab(h):
    h = h.lstrip('#'); bgr = np.uint8([[[int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)]]])
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)[0, 0]


def panel_mask(img, col, box, grow):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32); c = hex2lab(col)
    d = np.sqrt((lab[..., 1] - c[1]) ** 2 + (lab[..., 2] - c[2]) ** 2 + ((lab[..., 0] - c[0]) * 0.25) ** 2)
    m = (d < float(os.environ.get('TOL', 22))).astype(np.uint8)
    if box:
        x0, y0, x1, y1 = box; bm = np.zeros_like(m); bm[y0:y1, x0:x1] = 1; m &= bm
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + int(np.argmax(st[1:, 4])); comp = (lb == k).astype(np.uint8)
    # fill holes (text that did not match the colour)
    ff = comp.copy() * 255; h, w = ff.shape; msk = np.zeros((h + 2, w + 2), np.uint8); inv = ff.copy()
    cv2.floodFill(inv, msk, (0, 0), 255); comp = ((ff | cv2.bitwise_not(inv)) > 0).astype(np.uint8)
    if grow: comp = cv2.dilate(comp, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    return comp


def edges(comp, corners=None):
    cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea).reshape(-1, 2).astype(np.float32)
    if corners is None:
        s = c.sum(1); d = c[:, 0] - c[:, 1]
        idx = [int(np.argmin(s)), int(np.argmax(d)), int(np.argmax(s)), int(np.argmin(d))]  # TL TR BR BL
    else:
        idx = [int(np.argmin(((c - np.float32(p)) ** 2).sum(1))) for p in corners]
    def seg(a, b):
        if a <= b: e = c[a:b + 1]
        else: e = np.vstack([c[a:], c[:b + 1]])
        return e
    # contour orientation: make sure TL->TR runs along the top
    n = len(c)
    fwd = (idx[1] - idx[0]) % n < (idx[3] - idx[0]) % n
    if fwd: top, right, bot, left = seg(idx[0], idx[1]), seg(idx[1], idx[2]), seg(idx[3], idx[2])[::-1][::-1], None
    if not fwd:
        c = c[::-1]; idx = [n - 1 - i for i in idx]
    top = seg(idx[0], idx[1]); right = seg(idx[1], idx[2]); bot = seg(idx[2], idx[3])[::-1]; left = seg(idx[3], idx[0])[::-1]
    return top, right, bot, left, c[idx]


def resample(e, N):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
    t = np.linspace(0, d[-1], N)
    return np.c_[np.interp(t, d, e[:, 0]), np.interp(t, d, e[:, 1])]


def coons(top, right, bot, left, N=60, M=80):
    T, B = resample(top, N), resample(bot, N); L, R = resample(left, M), resample(right, M)
    u = np.linspace(0, 1, N)[None, :, None]; v = np.linspace(0, 1, M)[:, None, None]
    P00, P10, P11, P01 = T[0], T[-1], B[-1], B[0]
    P = (1 - v) * T[None] + v * B[None] + (1 - u) * L[:, None] + u * R[:, None] \
        - ((1 - u) * (1 - v) * P00 + u * (1 - v) * P10 + (1 - u) * v * P01 + u * v * P11)
    return P, u[0, :, 0], v[:, 0, 0]


def main(photo, labelp, out, col, box=None, grow=3, corners=None):
    img8 = cv2.imread(photo); H, W = img8.shape[:2]; img = img8.astype(np.float32) / 255.0
    lab = cv2.imread(labelp, cv2.IMREAD_UNCHANGED)
    lab = lab[..., :3] if lab.shape[2] == 4 else lab
    lab = lab.astype(np.float32) / 255.0; lh, lw = lab.shape[:2]
    comp = panel_mask(img8, col, box, grow)
    top, right, bot, left, cs = edges(comp, corners)
    if os.environ.get('QUAD') and corners is not None:
        # a flat panel whose found outline is ragged (beans, shadow or a background close to the label colour):
        # use the four given corners and straight edges
        cs = np.float32(corners)
        line = lambda a, b: np.linspace(a, b, 200)
        top, right, bot, left = line(cs[0], cs[1]), line(cs[1], cs[2]), line(cs[3], cs[2]), line(cs[0], cs[3])
        comp = np.zeros_like(comp); cv2.fillConvexPoly(comp, np.int32(np.round(cs)), 1)
        if grow: comp = cv2.dilate(comp, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    if os.environ.get('FIT'):
        # match the label to the panel's shape instead of stretching it: extend the plain top and bottom margins, or
        # carry the skyline on past the sides (edge pixels repeated), so the type keeps its proportions
        w = (np.linalg.norm(cs[1] - cs[0]) + np.linalg.norm(cs[2] - cs[3])) / 2
        h = (np.linalg.norm(cs[3] - cs[0]) + np.linalg.norm(cs[2] - cs[1])) / 2
        target, r = w / h, lw / lh
        if target > r * 1.02:
            pad = int(round((lh * target - lw) / 2)); lab = cv2.copyMakeBorder(lab, 0, 0, pad, pad, cv2.BORDER_REPLICATE)
        elif target < r / 1.02:
            pad = int(round((lw / target - lh) / 2)); c0 = [float(v) for v in lab[5, 5]]
            lab = cv2.copyMakeBorder(lab, pad, pad, 0, 0, cv2.BORDER_CONSTANT, value=c0)
        lh, lw = lab.shape[:2]
    P, us, vs = coons(top, right, bot, left)
    uu, vv = np.meshgrid(us, vs)
    x0, y0, bw, bh = cv2.boundingRect(comp)
    gy, gx = np.mgrid[y0:y0 + bh, x0:x0 + bw]
    pts = P.reshape(-1, 2)
    U = griddata(pts, uu.ravel(), (gx, gy), method='linear')
    V = griddata(pts, vv.ravel(), (gx, gy), method='linear')
    inside = ~np.isnan(U) & (comp[y0:y0 + bh, x0:x0 + bw] > 0)
    mapx = np.where(inside, U * (lw - 1), -10).astype(np.float32); mapy = np.where(inside, V * (lh - 1), -10).astype(np.float32)
    # supersampled lookup is overkill here; the label (1650 px wide) is larger than the panel, so INTER_AREA-like
    # quality comes from pre-shrinking the label to ~1.5x the panel width first
    scale = min(1.0, 1.5 * bw / lw)
    if scale < 1:
        labs = cv2.resize(lab, (round(lw * scale), round(lh * scale)), interpolation=cv2.INTER_AREA)
        mapx = np.where(inside, U * (labs.shape[1] - 1), -10).astype(np.float32); mapy = np.where(inside, V * (labs.shape[0] - 1), -10).astype(np.float32)
    else: labs = lab
    warp = cv2.remap(labs, mapx, mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = inside.astype(np.float32)
    if os.environ.get('OCCLUDE'):
        # fingers or beans over the panel edge stay in front: only pixels that are the panel colour take the label
        pc = panel_mask(img8, col, box, 0)[y0:y0 + bh, x0:x0 + bw].astype(np.float32)
        pc = cv2.erode(pc, np.ones((3, 3), np.uint8))
        a = a * cv2.GaussianBlur(pc, (0, 0), 1.0)
    a = cv2.GaussianBlur(a, (0, 0), 0.7)
    # shading from the panel itself: only pixels that are the panel colour count (the generated print is
    # masked out), then a normalised blur fills the holes the print leaves
    g = cv2.cvtColor(img8, cv2.COLOR_BGR2GRAY)[y0:y0 + bh, x0:x0 + bw]
    labi = cv2.cvtColor(img8[y0:y0 + bh, x0:x0 + bw], cv2.COLOR_BGR2LAB).astype(np.float32); c = hex2lab(col)
    chroma = np.sqrt((labi[..., 1] - c[1]) ** 2 + (labi[..., 2] - c[2]) ** 2)
    gm = cv2.medianBlur(g, 9).astype(np.float32)
    if os.environ.get('PLAIN'):   # a plain generated panel (no print on it): every panel pixel carries shading
        clean = inside.astype(np.float32)
    else:
        clean = (inside & (chroma < 9) & (np.abs(g.astype(np.float32) - gm) < 6)).astype(np.float32)
    clean = cv2.erode(clean, np.ones((5, 5), np.uint8))
    sig = max(6.0, min(bw, bh) * 0.025)
    num = cv2.GaussianBlur(g.astype(np.float32) / 255.0 * clean, (0, 0), sig); den = cv2.GaussianBlur(clean, (0, 0), sig)
    sm = np.where(den > 1e-3, num / np.maximum(den, 1e-3), np.nan)
    if np.isnan(sm).any():
        fill = np.nanmedian(sm); sm = np.where(np.isnan(sm), fill, sm)
    sm = sm.astype(np.float32)
    ref = np.percentile(sm[inside], 85)
    shade = np.clip(sm / max(ref, 1e-3), 0.4, 1.12) ** 0.9
    gf = g.astype(np.float32) / 255.0
    hp = np.clip(gf - cv2.GaussianBlur(gf, (0, 0), 1.4), -0.025, 0.025) * 0.3 * cv2.erode(clean, np.ones((7, 7), np.uint8))
    rgb = np.clip(warp * shade[..., None] + hp[..., None], 0, 1)
    roi = img[y0:y0 + bh, x0:x0 + bw]
    img[y0:y0 + bh, x0:x0 + bw] = roi * (1 - a[..., None]) + rgb * a[..., None]
    cv2.imwrite(out, (np.clip(img, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    dbg = img8.copy(); cv2.drawContours(dbg, [np.int32(np.vstack([top, right, bot[::-1], left[::-1]]))], -1, (0, 0, 255), 3)
    for p in cs: cv2.circle(dbg, (int(p[0]), int(p[1])), 12, (0, 255, 0), -1)
    cv2.imwrite(out.rsplit('.', 1)[0] + '-mask.jpg', dbg[y0 - 40:y0 + bh + 40, x0 - 40:x0 + bw + 40])
    print('panel bbox', x0, y0, bw, bh, 'corners', cs.round().tolist())


if __name__ == '__main__':
    a = sys.argv
    box = [int(v) for v in a[5].split(',')] if len(a) > 5 and a[5] != '-' else None
    grow = int(a[6]) if len(a) > 6 else 3
    corners = [[float(t) for t in p.split(',')] for p in a[7].split()] if len(a) > 7 else None
    main(a[1], a[2], a[3], a[4], box, grow, corners)

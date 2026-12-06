"""Photos -> preview/images: a 1600 px master plus WebP widths for srcset.
Run: python3 tools/photos.py   (pip install pillow)

Sources, in order of preference:
  photos-labelled/  the Flow photos with the designed label composited on every bag (tools/brand/composite.py)
  photos-incoming/  the original Flow downloads (photos with no bag in them)
  cutouts/          background-removed bags (tools/brand/cutout.py) -> <handle>-1.png + alpha WebP
  labels/           the flat label renders (tools/brand/render_labels.py) -> label-<coffee> for the story spread
  photos-labelled/r4/  round-4 photos per coffee: <key>-open.jpg, <key>-hand.jpg, <key>-side.png (cutout, set on a colour card)
  video-incoming/   the hero loop -> preview/media/
"""
import os, shutil
from PIL import Image, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INC, LAB, CUT, LBL, VID = (os.path.join(ROOT, d) for d in ("photos-incoming", "photos-labelled", "cutouts", "labels", "video-incoming"))
OUT = os.path.join(ROOT, "preview", "images")
MEDIA = os.path.join(ROOT, "preview", "media")
COFFEES = {  # handle: (packshot, flat-lay, cutout, label key)
    "ethiopia-guji-hambela": ("ethiopia", "d-ethiopia", "ethiopia", "ethiopia"),
    "kenya-nyeri-gatomboya": ("bag4", "d-kenya", "bag4", "kenya"),
    "colombia-huila-el-mirador": ("bag2", "d-colombia", "bag2", "colombia"),
    "guatemala-huehuetenango": ("bag3", "d-guatemala", "bag3", "guatemala"),
    "hearthside-house-blend": ("bag1", "d-hearthside", "bag1", "hearthside"),
}
COLOUR = {"ethiopia": "#5F7891", "kenya": "#6F4A5C", "colombia": "#A4503F", "guatemala": "#66734F", "hearthside": "#3A3937"}
R4 = os.path.join(LAB, "r4")
PHOTOS = {  # output name: source file (labelled first, then incoming)
    "pour-over-kit-1": "kit.jpg", "tasting-flight-1": "flight.jpg", "roasters-choice-sample-1": "roasters-choice.jpg",
    "cone-filters-1": "filters.jpg", "brew": "pour.jpg", "subscription": "porch.jpg",
    "hand-burr-grinder-1": "grinder.jpg", "stoneware-mug-1": "mug.jpg", "hero": "roastery.jpg", "story": "window.jpg",
    "beans": "beans.jpg", "founders": "founders.jpg", "farm": "farm.jpg",
    # round 4: the roastery, its people (backs and hands only) and two origins
    "roaster-drum": "r4/roaster-drum.jpg", "stamping": "r4/stamping.jpg", "cupping": "r4/cupping.jpg",
    "tasting-bar": "r4/tasting-bar.jpg", "guji-beds": "r4/guji-beds.jpg", "huila-hillside": "r4/huila-hillside.jpg",
}
WIDTHS = [480, 640, 800, 1000, 1200, 1600]


def src(name):
    for d in (LAB, INC):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def save_set(im, name, widths=WIDTHS, q_hi=74, q_lo=78):
    im = im.convert("RGB")
    ws = widths + ([2400] if im.width > im.height and im.width >= 2400 else [])
    for w in ws:
        if w > im.width:
            continue
        r = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        r.save(os.path.join(OUT, f"{name}-{w}.webp"), "WEBP", quality=q_hi if w >= 1200 else q_lo, method=6)
    m = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS) if im.width > 1600 else im
    m.save(os.path.join(OUT, f"{name}.jpg"), "JPEG", quality=80, optimize=True, progressive=True)
    print(name, im.size)


def save_alpha(im, name, widths=(320, 480, 640, 800, 1000)):
    """Cutouts: WebP with alpha at each width, plus a PNG master (what products.csv points at)."""
    im = im.convert("RGBA")
    for w in widths:
        if w > im.width:
            continue
        r = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        r.save(os.path.join(OUT, f"{name}-{w}.webp"), "WEBP", quality=80, method=6, alpha_quality=90)
    m = im.resize((1000, round(im.height * 1000 / im.width)), Image.LANCZOS)
    m.save(os.path.join(OUT, f"{name}.png"), "PNG", optimize=True)
    print(name, "(cutout)", im.size)


def label_sheet(label_png):
    """The label laid flat on paper, 4:5, with a soft contact shadow."""
    W, H = 1600, 2000
    bg = Image.new("RGB", (W, H), (233, 228, 218))
    lab = Image.open(label_png).convert("RGBA")
    lw = int(W * 0.7); lh = round(lab.height * lw / lab.width)
    lab = lab.resize((lw, lh), Image.LANCZOS)
    x, y = (W - lw) // 2, (H - lh) // 2
    sh = Image.new("L", (W, H), 0); sh.paste(255, (x + 6, y + 14, x + lw + 6, y + lh + 14))
    sh = sh.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.28))
    bg.paste((60, 50, 40), (0, 0), sh)
    bg.paste(lab, (x, y), lab)
    return bg


def colour_card(cut, colour):
    """A side-angle cutout standing on the coffee's colour card, like the product stage: 4:5, field on the lower 58%."""
    W, H = 1600, 2000
    c = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    paper = (241, 238, 232)
    tint = tuple(round(paper[i] * 0.91 + c[i] * 0.09) for i in range(3))
    bg = Image.new("RGB", (W, H), tint)
    bg.paste(c, (0, round(H * 0.42), W, H))
    cut = cut.convert("RGBA"); bb = cut.getbbox(); cut = cut.crop(bb)
    h = round(H * 0.8); w = round(cut.width * h / cut.height)
    cut = cut.resize((w, h), Image.LANCZOS)
    x, y = (W - w) // 2, H - h - round(H * 0.07)
    sh = Image.new("L", (W, H), 0); sh.paste(255, (x + w // 6, H - round(H * 0.075), x + w - w // 6, H - round(H * 0.06)))
    sh = sh.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.45))
    bg.paste((20, 16, 12), (0, 0), sh)
    bg.paste(cut, (x, y), cut)
    return bg


def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(MEDIA, exist_ok=True)
    for handle, (pack, flat, cut, label) in COFFEES.items():
        packshot = Image.open(src(pack + ".jpg")).convert("RGB")
        save_set(packshot, f"{handle}-pack")
        save_set(Image.open(src(flat + ".jpg")), f"{handle}-2")
        # label close-up: the front panel of the packshot, 4:5, every line of the label legible
        save_set(packshot.crop((560, 905, 1400, 1955)), f"{handle}-3", widths=[480, 640, 800])
        save_alpha(Image.open(os.path.join(CUT, cut + ".png")), f"{handle}-1")
        if os.path.exists(os.path.join(CUT, cut + "-2lb.png")):   # same bag, 2 LB label (labels/label-<key>-2lb.png via tools/brand/relabel.py)
            save_alpha(Image.open(os.path.join(CUT, cut + "-2lb.png")), f"{handle}-2lb")
        # the pour-over kit and the pour-over, each with this coffee's bag (tools/brand/composite.py on kit.jpg / pour.jpg)
        save_set(Image.open(src(f"kit-{label}.jpg")), f"pour-over-kit-{label}")
        save_set(Image.open(src(f"pour-{label}.jpg")), f"brew-{label}")
        # round-4 photos, where they exist
        for kind in ("open", "side", "hand"):
            p = os.path.join(R4, f"{label}-{kind}.jpg")
            if os.path.exists(p):
                save_set(Image.open(p), f"{handle}-{kind}")
            elif kind == "side" and os.path.exists(os.path.join(R4, f"{label}-side.png")):
                save_set(colour_card(Image.open(os.path.join(R4, f"{label}-side.png")), COLOUR[label]), f"{handle}-side")
    save_alpha(Image.open(os.path.join(CUT, "roasters-choice.png")), "roasters-choice-sample-cut")
    for name, f in PHOTOS.items():
        save_set(Image.open(src(f)), name)
    # hands at the cooling tray (no faces) for the story page
    f = Image.open(src("founders.jpg")).convert("RGB")
    save_set(f.crop((1610, 760, 2752, 1520)), "founders-hands", widths=[480, 640, 800, 1000, 1200])
    # portrait crop of the roastery for phones (the landscape hero would be cropped to a sliver and upscaled)
    im = Image.open(src("roastery.jpg")).convert("RGB")
    w = round(im.height * 0.62); cx = round(im.width * 0.66); x0 = max(0, min(im.width - w, cx - w // 2))
    crop = im.crop((x0, 0, x0 + w, im.height))
    for w2 in (480, 640, 800):
        crop.resize((w2, round(crop.height * w2 / crop.width)), Image.LANCZOS).save(os.path.join(OUT, f"hero-mobile-{w2}.webp"), "WEBP", quality=72, method=6)
    crop.resize((800, round(crop.height * 800 / crop.width)), Image.LANCZOS).save(os.path.join(OUT, "hero-mobile.jpg"), "JPEG", quality=80, optimize=True, progressive=True)
    # hero loop + its first frames as posters
    for f in ("roastery-1280.mp4", "roastery-sq.mp4"):
        if os.path.exists(os.path.join(VID, f)):
            shutil.copyfile(os.path.join(VID, f), os.path.join(MEDIA, f))
    for f, name in (("poster-1280.jpg", "hero-poster"), ("poster-sq.jpg", "hero-poster-sq")):
        p = os.path.join(VID, f)
        if os.path.exists(p):
            save_set(Image.open(p), name, widths=[480, 640, 800, 1280])
    # the labels on their own, for the story page spread
    for k in ("ethiopia", "kenya", "colombia", "guatemala", "hearthside"):
        lab = Image.open(os.path.join(LBL, f"label-{k}.png")).convert("RGB")
        save_set(lab, f"label-{k}", widths=[320, 480, 640, 800])


if __name__ == "__main__":
    main()

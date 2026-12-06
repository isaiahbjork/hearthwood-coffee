"""Real elevation (SRTM 90 m via OpenTopoData, fetched by terrain.py) -> two theme snippets:
  snippets/skyline.liquid  each coffee's origin skyline (5 east-west transects), layered, with its growing band
  snippets/ridges.liquid   8 transects through Asheville, NC for the footer line device
Run: python3 tools/brand/terrain_snippets.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); THEME = os.path.join(HERE, "..", "..", "theme", "snippets")
T = json.load(open(os.path.join(HERE, "terrain.json")))
CODES = {"ET 01": ("ethiopia", (2000, 2250), "Guji, Ethiopia"), "KE 02": ("kenya", (1700, 1900), "Nyeri, Kenya"),
         "CO 03": ("colombia", (1750, 1750), "Huila, Colombia"), "GT 04": ("guatemala", (1600, 1800), "Huehuetenango, Guatemala"),
         "HW 05": ("hearthside", None, "Asheville, N.C.")}

def smooth(a):
    g = [1, 4, 7, 4, 1]; n = len(a); out = []
    for i in range(n):
        s = w = 0
        for o in range(-2, 3):
            s += a[min(n - 1, max(0, i + o))] * g[o + 2]; w += g[o + 2]
        out.append(s / w)
    return out

def skyline(key, grow, place):
    d = T[key]; rows = d["rows"][-5:]; allv = [e for r in rows for e in r["elev"]]; lo, hi = min(allv), max(allv)
    W, H0, step, y0 = 600, 150, 13, 8
    y = lambda e, j: y0 + j * step + (1 - (e - lo) / (hi - lo)) * H0 * .78
    fills = ["color-mix(in srgb,#F4EFE6 62%,var(--c))", "color-mix(in srgb,#F4EFE6 40%,var(--c))", "color-mix(in srgb,#F4EFE6 20%,var(--c))",
             "color-mix(in srgb,var(--c) 90%,#000)", "color-mix(in srgb,var(--c) 78%,#000)"]
    parts = []
    for j, r in enumerate(rows):
        sm = smooth(r["elev"]); pts = " ".join(f"{i / (len(sm) - 1) * W:.1f},{y(e, j):.1f}" for i, e in enumerate(sm))
        parts.append(f'<path d="M0,230 L{pts} L{W},230Z" style="fill:{fills[j]}"/>')
    band = ""
    if grow:
        yt, yb = y(grow[1], 4), y(grow[0], 4)
        band = f'<path class="skyline__band" d="M0,{yt:.1f}H{W}' + (f'M0,{yb:.1f}H{W}' if yb - yt > 3 else "") + '"/>'
    lat, lon = d["lat"], d["lon"]
    cap = f'{abs(lat):.2f}°{"N" if lat >= 0 else "S"} {abs(lon):.2f}°{"E" if lon >= 0 else "W"}'
    label = (f'{grow[0]:,}–{grow[1]:,} m' if grow[0] != grow[1] else f'{grow[0]:,} m') + " · where it grows" if grow else "the Blue Ridge, from the roastery"
    return cap, label, f'<svg class="skyline__svg" viewBox="0 0 {W} 230" preserveAspectRatio="none" aria-hidden="true" focusable="false">{"".join(parts)}{band}</svg>'

out = ["{%- comment -%} The origin's real skyline (SRTM elevation, 5 east-west transects, tools/brand/terrain_snippets.py). Accepts: code. Colour comes from --c. {%- endcomment -%}",
       "{%- case code -%}"]
for code, (key, grow, place) in CODES.items():
    cap, label, svg = skyline(key, grow, place)
    out.append(f"{{%- when '{code}' -%}}")
    out.append(f'<figure class="skyline">{svg}<figcaption class="skyline__cap"><span>Skyline · {place} · {cap}</span><span>{label}</span></figcaption></figure>')
out.append("{%- endcase -%}")
open(os.path.join(THEME, "skyline.liquid"), "w").write("\n".join(out) + "\n")

# footer ridges: 8 transects through Asheville, drawn as lines (the existing ridges API: pathLength=1, --k index)
d = T["asheville"]; rows = d["rows"]; allv = [e for r in rows for e in r["elev"]]; lo, hi = min(allv), max(allv)
paths = []
for j, r in enumerate(rows):
    sm = smooth(r["elev"]); n = len(sm)
    pts = " ".join(f"{'M' if i == 0 else 'L'}{i / (n - 1) * 1440:.1f},{18 + j * 24 + (1 - (e - lo) / (hi - lo)) * 120:.1f}" for i, e in enumerate(sm))
    paths.append(f'<path d="{pts}" pathLength="1" style="--k:{j}"/>')
open(os.path.join(THEME, "ridges.liquid"), "w").write(
    "{%- comment -%} The Blue Ridge around Asheville, NC: 8 real east-west elevation transects, 35.67°N to 35.53°N (SRTM, tools/brand/terrain_snippets.py). Decorative. {%- endcomment -%}\n"
    f'<svg class="ridges {{{{ class }}}}" viewBox="0 0 1440 330" preserveAspectRatio="none" aria-hidden="true" focusable="false">{"".join(paths)}</svg>\n')
print("ok")

"""The roast charts, from one model of the drum.

Every coffee follows the same curve on the 1968 drum: charged at 200 °C, turning at 1:10, first crack at 7:40
and 196 °C. What changes per coffee is where it is dropped, so each profile is the master curve cut at its drop.

Writes two snippets:
  snippets/roast-curve.liquid     one coffee's profile (product page), chosen by code, or by roast level for a new coffee
  snippets/roast-profiles.liquid  the master curve with the five drops marked (home page, dark band)
Run: python3 tools/brand/roast_curve.py"""
import math, os
SNIP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "theme", "snippets")
TP, TPC, CHARGE, FC, FCC = 70, 95, 200, 460, 196      # turning point, charge, first crack (seconds, °C)
K, TAU = 1.2, 372.0                                     # shape of the climb to first crack; how fast the rise decays after it
S0 = (FCC - TPC) * K * math.exp(-K) / (1 - math.exp(-K)) / (FC - TP)   # rate of rise at first crack, °C per second

def bt(t):
    """Bean temperature at t seconds."""
    if t <= TP: return TPC + (CHARGE - TPC) * (1 - t / TP) ** 2
    if t <= FC: return TPC + (FCC - TPC) * (1 - math.exp(-K * (t - TP) / (FC - TP))) / (1 - math.exp(-K))
    return FCC + S0 * TAU * (1 - math.exp(-(t - FC) / TAU))

# code: (drop in seconds, the coffee's colour, roast level)
COF = [("ET 01", 530, "#5F7891", 1), ("KE 02", 550, "#6F4A5C", 1), ("CO 03", 575, "#A4503F", 2), ("GT 04", 605, "#66734F", 3), ("HW 05", 645, "#3A3937", 4)]
LEVEL_DROP = {1: 530, 2: 575, 3: 605, 4: 645, 5: 680}
mm = lambda s: f"{s // 60}:{s % 60:02d}"

# ---------- product page: one profile ----------
W, H, L, R, T, B = 600, 210, 34, 12, 14, 30
TMAX, YMIN, YMAX = 720, 80, 240
X = lambda t: L + t / TMAX * (W - L - R)
Y = lambda c: T + (1 - (c - YMIN) / (YMAX - YMIN)) * (H - T - B)
def one(drop):
    dropc = round(bt(drop)); dev = drop - FC; pct = round(dev / drop * 100)
    pts = " ".join(f"{X(t):.1f},{Y(bt(t)):.1f}" for t in list(range(0, drop, 10)) + [drop])
    grid = "".join(f'<path d="M{L},{Y(c):.1f}H{W - R}"/><text x="{L - 6}" y="{Y(c) + 3:.1f}" text-anchor="end">{c}</text>' for c in (100, 150, 200))
    xt = "".join(f'<text x="{X(m * 60):.1f}" y="{H - 10}" text-anchor="middle">{m}:00</text>' for m in (0, 3, 6, 9, 12))
    ghost = " ".join(f"{X(t):.1f},{Y(bt(t)):.1f}" for t in range(drop, 691, 10))
    svg = (f'<svg class="curve__svg" viewBox="0 0 {W} {H}" role="img" aria-label="Roast profile: first crack at {mm(FC)}, dropped at {mm(drop)} and {dropc} degrees, development {mm(dev)}">'
           f'<g class="curve__grid">{grid}{xt}</g>'
           f'<rect class="curve__dev" x="{X(FC):.1f}" y="{T}" width="{X(drop) - X(FC):.1f}" height="{H - T - B}"/>'
           f'<polyline class="curve__ghost" points="{ghost}"/>'
           f'<polyline class="curve__line" points="{pts}" pathLength="1"/>'
           f'<circle class="curve__dot" cx="{X(TP):.1f}" cy="{Y(TPC):.1f}" r="3"/><circle class="curve__dot" cx="{X(FC):.1f}" cy="{Y(FCC):.1f}" r="3"/><circle class="curve__dot curve__dot--drop" cx="{X(drop):.1f}" cy="{Y(bt(drop)):.1f}" r="4.5"/>'
           f'<text class="curve__label" x="{X(TP) + 8:.1f}" y="{Y(TPC) + 4:.1f}">turning point {mm(TP)}</text>'
           f'<text class="curve__label" x="{X(FC) - 8:.1f}" y="{Y(FCC) + 31:.1f}" text-anchor="end">first crack {mm(FC)}</text>'
           f'<text class="curve__label curve__label--drop" x="{X(drop) - 9:.1f}" y="{Y(bt(drop)) - 11:.1f}" text-anchor="end">drop {mm(drop)} · {dropc} °C</text></svg>')
    return f'{svg}\n<p class="curve__foot mono"><span>Bean temperature, °C</span><span>Development {mm(dev)} · {pct}%</span></p>'
by_code = "\n".join(f"{{%- when '{code}' -%}}\n{one(drop)}" for code, drop, _, _ in COF)
by_level = "\n".join(f"{{%- when {lv} -%}}\n{one(drop)}" for lv, drop in LEVEL_DROP.items())
open(os.path.join(SNIP, "roast-curve.liquid"), "w").write(
    "{%- comment -%} This coffee's roast profile, drawn on when it scrolls into view (tools/brand/roast_curve.py). Accepts: code, level (1 light to 5 dark, used when the code is new). {%- endcomment -%}\n"
    '<figure class="curve" data-draw>\n<figcaption class="curve__head"><span class="mono">Roast profile · {{ code }}</span><span class="mono">12 kg drum, 1968</span></figcaption>\n'
    "{%- case code -%}\n" + by_code + "\n{%- else -%}\n{%- case level -%}\n" + by_level + "\n{%- endcase -%}\n{%- endcase -%}\n</figure>\n")
print("curve ok", [(c, mm(d), round(bt(d)), mm(d - FC), round((d - FC) / d * 100)) for c, d, _, _ in COF])

# ---------- home: one curve, five drops ----------
def chart(cls, W2, H2, L2, R2, T2, B2, t0, t1, c0, c1, yt, xt, wide):
    X2 = lambda t: L2 + (t - t0) / (t1 - t0) * (W2 - L2 - R2)
    Y2 = lambda c: T2 + (1 - (c - c0) / (c1 - c0)) * (H2 - T2 - B2)
    grid = "".join(f'<path d="M{L2},{Y2(c):.1f}H{W2 - R2}"/><text x="{L2 - 9}" y="{Y2(c) + 3.5:.1f}" text-anchor="end">{c}°</text>' for c in yt)
    grid += "".join(f'<text x="{X2(m * 60):.1f}" y="{H2 - 14}" text-anchor="middle">{m}:00</text>' for m in xt)
    last = COF[-1][1]
    curve = " ".join(f"{X2(t):.1f},{Y2(bt(t)):.1f}" for t in list(range(t0, last, 5)) + [last])
    dev = (f'<rect class="rp__dev" x="{X2(FC):.1f}" y="{T2}" width="{X2(last) - X2(FC):.1f}" height="{H2 - T2 - B2}"/>'
           f'<text class="rp__devlabel" x="{(X2(FC) + X2(last)) / 2:.1f}" y="{H2 - B2 - 10}" text-anchor="middle">development</text>')
    marks = ""
    if wide:
        marks += (f'<g class="rp__mark"><circle cx="{X2(0):.1f}" cy="{Y2(CHARGE):.1f}" r="3.5"/><text x="{X2(0) + 10:.1f}" y="{Y2(CHARGE) + 4:.1f}">charge · 200°</text></g>'
                  f'<g class="rp__mark"><circle cx="{X2(TP):.1f}" cy="{Y2(TPC):.1f}" r="3.5"/><text x="{X2(TP) + 10:.1f}" y="{Y2(TPC) + 12:.1f}">turning point · {mm(TP)}</text></g>')
    marks += f'<g class="rp__mark rp__mark--fc"><circle cx="{X2(FC):.1f}" cy="{Y2(FCC):.1f}" r="3.5"/><text x="{X2(FC) + 9:.1f}" y="{Y2(FCC) + 17:.1f}">first crack · {mm(FC)}</text></g>'
    drops = []
    for i, (code, drop, col, _) in enumerate(COF):
        x, y = X2(drop), Y2(bt(drop))
        if wide:
            top = y - 32 - i * 27; cw = 44      # leaders step up, light to dark
            drops.append(f'<g class="rp__drop" style="--k:{i}"><path d="M{x:.1f},{y - 7:.1f}V{top:.1f}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" style="fill:{col}"/>'
                         f'<rect x="{x - cw:.1f}" y="{top - 9:.1f}" width="{cw}" height="17" style="fill:{col}"/><text class="rp__code" x="{x - cw / 2:.1f}" y="{top + 3.5:.1f}" text-anchor="middle">{code}</text>'
                         f'<text class="rp__when" x="{x - cw - 8:.1f}" y="{top + 3.5:.1f}" text-anchor="end">{mm(drop)} · {round(bt(drop))}°</text></g>')
        else:
            drops.append(f'<g class="rp__drop" style="--k:{i}"><circle cx="{x:.1f}" cy="{y:.1f}" r="6" style="fill:{col}"/><text class="rp__num" x="{x - 9:.1f}" y="{y - 9:.1f}" text-anchor="end">{code[-2:]}</text></g>')
    label = (f'One roast curve with five drops: every coffee is charged at 200 degrees, turns at {mm(TP)} and cracks at {mm(FC)}; ET 01 is dropped first at {mm(COF[0][1])}, HW 05 last at {mm(last)}')
    return (f'<svg class="rp__svg {cls}" viewBox="0 0 {W2} {H2}" role="img" aria-label="{label}">'
            f'<g class="rp__grid">{grid}</g>{dev}<polyline class="rp__line" points="{curve}" pathLength="1"/>{marks}{"".join(drops)}</svg>')

wide = chart("rp__svg--wide", 600, 500, 46, 18, 16, 40, 0, 690, 85, 272, (100, 125, 150, 175, 200, 225), (0, 2, 4, 6, 8, 10), True)
narrow = chart("rp__svg--narrow", 360, 380, 42, 14, 14, 40, 360, 675, 176, 220, (180, 190, 200, 210, 220), (6, 7, 8, 9, 10, 11), False)
rows = "".join(f'<tr><th scope="row"><span class="code" style="--c: {col}">{code}</span></th><td>{mm(drop)}</td><td>{round(bt(drop))} °C</td><td>{mm(drop - FC)}</td></tr>' for code, drop, col, _ in COF)
table = ('<table class="rp__table"><caption class="visually-hidden">Drop time and temperature for each coffee</caption><thead><tr><th scope="col">Coffee</th><th scope="col">Dropped</th><th scope="col">At</th><th scope="col">After first crack</th></tr></thead>'
         f'<tbody>{rows}</tbody></table>')
open(os.path.join(SNIP, "roast-profiles.liquid"), "w").write(
    "{%- comment -%} The drum's roast curve with each coffee's drop marked on it, drawn on when it scrolls into view (tools/brand/roast_curve.py). Wide screens get the whole roast; phones get the last five minutes and the table. {%- endcomment -%}\n"
    f'<figure class="rp" data-draw>{wide}{narrow}{table}<figcaption class="rp__cap mono"><span>Bean temperature, °C, over minutes</span><span>One curve, five drops</span></figcaption></figure>\n')
print("profiles ok")

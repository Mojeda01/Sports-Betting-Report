#!/usr/bin/env python3
"""Cover art: 43 thin price lines (bookmakers) braided into 11 bundles (independent pricing engines).
Deterministic (seeded). Writes fig_cover.tex, drawn in page coordinates (cm) on an A4 page."""
import math, random, os
random.seed(1993)
W, TOP, H = 21.0, 29.7, 15.5          # art occupies the top H cm of the page
ENG = [5, 2, 3, 3, 3, 2, 2, 1, 1, 1, 1]  # brands per engine (largest bundles first); sums near the UK+EU set
ENG += [1] * (43 - sum(ENG) - 0)          # pad to 43 lines
L = [r"\begin{tikzpicture}[remember picture,overlay,shift={(current page.south west)},x=1cm,y=1cm]"]
# soft wash band and rings
L.append(rf"\fill[wash] (0,{TOP-H}) rectangle ({W},{TOP});")
for r in (2.2, 3.4, 4.6, 5.8, 7.0):
    L.append(rf"\draw[mute!18, line width=0.35pt] (15.8,{TOP-6.2}) circle ({r});")
L.append(rf"\draw[art!60, line width=0.5pt] (15.8,{TOP-6.2}) circle (1.0);")
L.append(rf"\draw[art!60, line width=0.4pt] (15.8,{TOP-6.2-1.5}) -- (15.8,{TOP-6.2+1.5}) (14.3,{TOP-6.2}) -- (17.3,{TOP-6.2});")
N = 160
xs = [W * i / (N - 1) for i in range(N)]
def wave(seed_amp):
    k = [(random.uniform(.15, .55), random.uniform(0, 6.3), random.uniform(.25, .9) * seed_amp) for _ in range(4)]
    return [sum(a * math.sin(f * x + p) for f, p, a in k) for x in xs]
base_levels = [TOP - 2.0 - i * (H - 4.0) / (len(ENG) - 1) for i in range(len(ENG))]
random.shuffle(base_levels)
for ei, n in enumerate(ENG):
    y0 = base_levels[ei]
    eng = wave(1.1)
    hi = ei in (0, 2)                     # two highlighted bundles (clones / Kambi family)
    for bi in range(n):
        own = wave(0.35)
        spread = random.uniform(-1.4, 1.4)
        pts = []
        for i, x in enumerate(xs):
            t = x / W
            conv = 1 - math.exp(-4 * t) * 0 if False else (1 - t) ** 2   # lines start apart, converge to the bundle
            y = y0 + eng[i] + spread * conv + own[i] * 0.15
            pts.append(f"({x:.2f},{min(max(y, TOP-H+0.3), TOP-0.3):.3f})")
        col = "art" if hi else "ink!55"
        lw = 0.7 if hi else 0.35
        op = 0.9 if hi else 0.55
        L.append(rf"\draw[{col}, line width={lw}pt, opacity={op}, line join=round] " + " -- ".join(pts) + ";")
        # end dot
        L.append(rf"\fill[{col}] {pts[-1]} ++(-0.0,0) circle (0.045);")
# hairline under the art
L.append(rf"\draw[art, line width=0.8pt] (0,{TOP-H}) -- ({W},{TOP-H});")
L.append(r"\end{tikzpicture}")
open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen", "fig_cover.tex"), "w").write("\n".join(L) + "\n")

"""Draw the home-page illustration, assets/figures/dry-to-wet.svg.

Usage: python tools/draw_hero.py

A savanna landscape of Nusa Tenggara Timur from the dry season (left, sun) to the rains (right, clouds),
with lontar palms and two Sumba houses with tall roofs. Over the right of the scene a grid of raster cells,
and along the foot 24 bars of 10-day rain (dasarian) from August to March; the green bar is the first
dasarian of the rainy season. The bars are drawn, not measured: they show the idea of Chapter 7, not its
numbers. No words, so one file serves both languages; the alt text on the pages is translated.
Colours from the osgeo.id palette, as in the sibling tutorials' drawings.
"""
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "assets/figures/dry-to-wet.svg"
W, H = 960, 300
TEAL, GREEN, TRUNK = "#003A40", "#3E9A4B", "#7A6A55"


def f(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


def ridge(points: list[tuple[float, float]]) -> str:
    """Path data of a closed smooth ridge through the points, down to the bottom edge."""
    d = f"M{f(points[0][0])},{f(points[0][1])}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        mx = (x0 + x1) / 2
        d += f" C{f(mx)},{f(y0)} {f(mx)},{f(y1)} {f(x1)},{f(y1)}"
    return f"{d} L{W},{H} L0,{H} Z"


def hill(points: list[tuple[float, float]], fill: str) -> str:
    return f'<path d="{ridge(points)}" fill="{fill}"/>'


def palm(x: float, y: float, h: float, crown: str) -> str:
    """A lontar palm: a straight trunk and a round crown of overlapping fan leaves with jagged edges.

    The crown is a full ball, leaves pointing up, sideways and down, so that the tree does not read as an
    arrow (an earlier version, a half-round crown over a thin trunk, did)."""
    tx, ty = x + h * 0.04, y - h
    out = [f'<path d="M{f(x)},{f(y)} Q{f(x + h * 0.01)},{f(y - h / 2)} {f(tx)},{f(ty)}" '
           f'fill="none" stroke="{TRUNK}" stroke-width="{f(max(2.4, h / 24))}"/>']
    r = h * 0.09   # stalk length
    fan = h * 0.19  # leaf radius
    cy = ty - r * 0.35  # centre of the crown, a little above the top of the trunk
    out.append(f'<circle cx="{f(tx)}" cy="{f(cy)}" r="{f(r + fan * 0.55)}" fill="{crown}"/>')  # fills the centre
    # back leaves first, in a darker tone, then the front ones
    for a_deg, tone in [(-90, 0.8), (-150, 0.8), (-30, 0.8), (180, 1), (0, 1), (-120, 1), (-60, 1), (145, 1), (35, 1)]:
        a = math.radians(a_deg)
        bx, by = tx + r * math.cos(a), cy + r * math.sin(a)
        # the fan: a sector of about 170 degrees around the stalk's direction, with a ribbed, jagged edge
        pts = [(bx, by)]
        n = 9
        for i in range(n + 1):
            t = a + math.radians(-85 + 170 * i / n)
            rr = fan * (1.0 if i % 2 == 0 else 0.8)
            pts.append((bx + rr * math.cos(t), by + rr * math.sin(t)))
        d = "M" + " L".join(f"{f(px)},{f(py)}" for px, py in pts) + " Z"
        fill = crown if tone == 1 else "#6C7F52"
        out.append(f'<path d="{d}" fill="{fill}"/>')
    return "".join(out)


def house(x: float, y: float, s: float) -> str:
    """A Sumba house: posts, a low wall and a tall thatched peak (uma mbatangu)."""
    w = 40 * s
    return (f'<rect x="{f(x - w / 2)}" y="{f(y - 14 * s)}" width="{f(w)}" height="{f(10 * s)}" fill="white"/>'
            f'<path d="M{f(x - w / 2 + 3 * s)},{f(y - 4 * s)} v{f(4 * s)} M{f(x + w / 2 - 3 * s)},{f(y - 4 * s)} v{f(4 * s)}" '
            f'stroke="{TRUNK}" stroke-width="{f(2 * s)}"/>'
            f'<path d="M{f(x - w / 2 - 6 * s)},{f(y - 13 * s)} L{f(x - 7 * s)},{f(y - 24 * s)} L{f(x - 4 * s)},{f(y - 52 * s)} '
            f'L{f(x + 4 * s)},{f(y - 52 * s)} L{f(x + 7 * s)},{f(y - 24 * s)} L{f(x + w / 2 + 6 * s)},{f(y - 13 * s)} Z" '
            f'fill="#B5736A"/>'
            f'<path d="M{f(x - 4 * s)},{f(y - 52 * s)} L{f(x - 7 * s)},{f(y - 58 * s)} M{f(x + 4 * s)},{f(y - 52 * s)} '
            f'L{f(x + 7 * s)},{f(y - 58 * s)}" stroke="#8C4F47" stroke-width="{f(1.6 * s)}"/>')


def cloud(x: float, y: float, s: float, fill: str) -> str:
    parts = [(0, 0, 26), (24, -10, 22), (48, -2, 24), (70, 4, 17), (-20, 6, 16)]
    out = [f'<circle cx="{f(x + dx * s)}" cy="{f(y + dy * s)}" r="{f(r * s)}" fill="{fill}"/>' for dx, dy, r in parts]
    out.append(f'<rect x="{f(x - 20 * s)}" y="{f(y + 4 * s)}" width="{f(90 * s)}" height="{f(18 * s)}" rx="{f(9 * s)}" fill="{fill}"/>')
    return "".join(out)


def main() -> None:
    rnd = random.Random(7)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'stroke-linecap="round" stroke-linejoin="round">',
         '<defs>'
         '<linearGradient id="dry-wet" x1="0" x2="1" y1="0" y2="0">'
         '<stop offset="0" stop-color="#E3CF98"/><stop offset="0.45" stop-color="#D6D69C"/>'
         '<stop offset="0.75" stop-color="#A9D0A2"/><stop offset="1" stop-color="#8CC594"/></linearGradient>'
         '<linearGradient id="dry-wet-near" x1="0" x2="1" y1="0" y2="0">'
         '<stop offset="0" stop-color="#EDDDB0"/><stop offset="0.5" stop-color="#DCE3AE"/>'
         '<stop offset="1" stop-color="#B7DDB0"/></linearGradient>'
         '<linearGradient id="sky" x1="0" x2="1" y1="0" y2="0">'
         '<stop offset="0" stop-color="#F7F1E2"/><stop offset="0.55" stop-color="#EEF6F4"/>'
         '<stop offset="1" stop-color="#E1ECEE"/></linearGradient>'
         f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
         '</defs><g clip-path="url(#frame)">',
         f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']

    # Dry-season sun on the left, rain clouds on the right
    s.append('<circle cx="120" cy="64" r="30" fill="#F6E3B5"/><circle cx="120" cy="64" r="44" fill="#F6E3B5" opacity="0.35"/>')
    for x0, y0 in [(726, 96), (760, 98), (796, 96), (836, 100), (872, 97), (906, 99), (812, 70), (850, 72)]:
        s.append(f'<path d="M{x0},{y0 + 6} l-7,22" stroke="#7FA7B5" stroke-width="2.4" opacity="0.8"/>')
    s.append(cloud(740, 70, 1.0, "#C3D3D7"))
    s.append(cloud(838, 58, 1.25, "#AFC4C9"))
    s.append(cloud(600, 52, 0.6, "#D6E2E4"))

    # Hills: far, middle (dry to green), near
    s.append(hill([(0, 132), (150, 112), (300, 128), (430, 100), (600, 120), (760, 104), (900, 118), (960, 112)], "#C9DDDB"))
    middle = [(0, 166), (140, 150), (290, 162), (450, 140), (620, 156), (800, 138), (960, 150)]
    s.append(hill(middle, "url(#dry-wet)"))

    # Palms and houses on the middle hills
    for x, y, h, c in [(60, 168, 70, "#8E9C63"), (212, 160, 56, "#8E9C63"), (330, 162, 64, "#7F9D61"),
                       (548, 150, 58, "#6F9E62"), (690, 150, 66, "#5FA96B"), (880, 150, 52, "#5FA96B")]:
        s.append(palm(x, y, h, c))
    s.append(house(420, 150, 0.95))
    s.append(house(466, 152, 0.75))

    s.append(hill([(0, 208), (180, 194), (360, 210), (540, 192), (720, 206), (960, 196)], "url(#dry-wet-near)"))
    for x, y, h, c in [(120, 214, 84, "#8E9C63"), (780, 212, 88, "#5FA96B")]:
        s.append(palm(x, y, h, c))

    # Raster cells over the land on the right: a grid, some cells tinted from dry to wet. It is clipped to
    # the land and fades in from the left, so the landscape turns into cells.
    x0, y0, cell = 560, 112, 24
    s.append(f'<clipPath id="land"><path d="{ridge(middle)}"/></clipPath>'
             f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="{x0}" x2="{x0 + 200}" y1="0" y2="0">'
             f'<stop offset="0" stop-color="white" stop-opacity="0"/><stop offset="1" stop-color="white"/></linearGradient>'
             f'<mask id="fade-in"><rect x="{x0}" y="0" width="{W - x0}" height="{H}" fill="url(#fade)"/></mask>'
             f'<g clip-path="url(#land)" mask="url(#fade-in)">')
    cols, rows = (W - x0) // cell + 1, (H - y0) // cell + 1
    for i in range(cols):
        for j in range(rows):
            if rnd.random() < 0.22:
                wet = min(1.0, (i / cols) * 0.9 + rnd.random() * 0.4)
                col = "#4E9AA6" if wet > 0.6 else ("#86B9A0" if wet > 0.35 else "#D6C38A")
                s.append(f'<rect x="{x0 + i * cell}" y="{y0 + j * cell}" width="{cell}" height="{cell}" '
                         f'fill="{col}" opacity="0.35"/>')
    grid = "".join(f"M{x0 + i * cell},{y0} V{H} " for i in range(cols + 1))
    grid += "".join(f"M{x0},{y0 + j * cell} H{W} " for j in range(rows + 1))
    s.append(f'<path d="{grid}" stroke="white" stroke-width="1.2" opacity="0.75" fill="none"/></g>')

    # 10-day rain, August to March: dry, then the onset (green), then the wet season
    n, left, right, base = 24, 40, 920, 286
    step = (right - left) / n
    onset = 10  # the third dasarian of November in this drawing
    for k in range(n):
        if k < onset:
            hgt = 3 + 0.8 * k + rnd.random() * 2
        else:
            hgt = 20 + 14 * math.sin(math.pi * (k - onset + 1) / (n - onset + 2)) + rnd.random() * 4
        colour = GREEN if k == onset else TEAL
        op = "1" if k == onset else "0.6"
        s.append(f'<rect x="{f(left + k * step + 4)}" y="{f(base - hgt)}" width="{f(step - 8)}" height="{f(hgt)}" '
                 f'rx="3" fill="{colour}" opacity="{op}"/>')
    s.append(f'<path d="M{left},{base + 2} H{right}" stroke="{TEAL}" stroke-width="2" opacity="0.5"/>')
    s.append("</g></svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(s) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

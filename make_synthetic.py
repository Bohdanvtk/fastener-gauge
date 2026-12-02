"""Synthetic test photos: screw silhouettes drawn on the sheet, then warped like a phone photo.

SYNTHETIC DATA. Ground truth = the nominal sizes used for rendering, not caliper readings.
It exists to test the pipeline end-to-end until real iPhone photos are taken.

Usage:
    python make_synthetic.py                              # standard set -> photos/synthetic/
    python make_synthetic.py --view angle40 --glare --out debug/test.jpg   # one custom image

Standard set (all with --noise): top.jpg, angle20.jpg, angle40.jpg, top_glare.jpg
+ photos/synthetic/ground_truth.csv (id,nominal,d_caliper_mm,L_caliper_mm) in reading order.
"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "photos" / "synthetic"
PX_PER_MM = 10
SHIFT = 4                      # fillPoly fixed-point bits
SCREW_BGR = (75, 70, 70)
PHOTO_SIZE = (3024, 4032)      # iPhone 14, portrait
BACKGROUND = 90

# ISO 2009 countersunk head: d -> (head diameter dk, head height k, pitch P)
ISO2009 = {3: (5.5, 1.65, 0.5), 4: (8.4, 2.7, 0.7)}

# (nominal, centre x mm, centre y mm, angle deg); rows top to bottom, left to right
SCREWS = [
    ("M3x10", 45, 95, 10), ("M3x20", 105, 95, -25), ("M4x20", 165, 95, 40),
    ("M4x20", 45, 150, -60), ("M3x10", 105, 150, 85), ("M3x20", 165, 150, 0),
    ("M3x20", 45, 205, 30), ("M4x20", 105, 205, -5), ("M3x10", 165, 205, 120),
]

# where the sheet corners (TL, TR, BR, BL) land in the 3024x4032 photo
VIEWS = {
    "top":     [(260, 330), (2760, 300), (2790, 3850), (230, 3880)],
    "angle20": [(520, 560), (2520, 520), (2860, 3820), (170, 3860)],
    "angle40": [(820, 900), (2230, 870), (2930, 3760), (110, 3800)],
}


def parse_nominal(name):
    d, l = name[1:].split("x")
    return int(d), int(l)


def screw_outline_mm(d, L):
    """Polygon (N, 2) in mm: head face at x=0, tip at x=L, axis on y=0.

    Countersunk head = trapezoid (dk -> d over height k); shank with an ISO-like thread
    (flat crest P/8, root P/4); the lower edge is shifted by P/2 like a real helix.
    """
    dk, k, P = ISO2009[d]
    depth = 0.613 * P
    r_out, r_in = d / 2, d / 2 - depth
    chamfer = P

    def edge(phase):
        pts, x = [], k
        while x < L - chamfer:
            t = ((x - k) / P + phase) % 1.0
            if t < 0.125:
                r = r_out
            elif t < 0.4375:
                r = r_out - depth * (t - 0.125) / 0.3125
            elif t < 0.6875:
                r = r_in
            else:
                r = r_in + depth * (t - 0.6875) / 0.3125
            pts.append((x, r))
            x += P / 32
        pts.append((L - chamfer, r_out))
        pts.append((L, r_in))
        return pts

    top = [(0, dk / 2)] + edge(0.0)
    bottom = [(0, dk / 2)] + edge(0.5)     # mirrored below
    return np.array(top + [(x, -r) for x, r in reversed(bottom)], np.float64)


def place(poly_mm, L, cx, cy, angle_deg):
    """Centre the screw on (cx, cy) mm, rotate by angle (clockwise on screen), -> px."""
    a = np.radians(angle_deg)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    p = (poly_mm - [L / 2, 0]) @ R.T + [cx, cy]
    return p * PX_PER_MM


def draw_screws(sheet, glare, rng):
    for name, cx, cy, ang in SCREWS:
        d, L = parse_nominal(name)
        pts = place(screw_outline_mm(d, L), L, cx, cy, ang)
        cv2.fillPoly(sheet, [np.round(pts * 2 ** SHIFT).astype(np.int32)], SCREW_BGR,
                     cv2.LINE_AA, shift=SHIFT)
        if glare:
            # specular stripes along the axis: polished stainless reflects the light source
            for off, w in ((0.15 * d, 0.35), (-0.25 * d, 0.2)):
                seg = np.array([[1.0, off], [L - 1.0, off]])
                p = place(seg, L, cx, cy, ang)
                cv2.line(sheet, tuple(np.round(p[0] * 16).astype(int)),
                         tuple(np.round(p[1] * 16).astype(int)),
                         (235, 235, 240), max(1, int(w * PX_PER_MM)), cv2.LINE_AA, SHIFT)
            # bright spot on the head
            hp = place(np.array([[0.6, 0.0]]), L, cx, cy, ang)[0]
            cv2.circle(sheet, tuple(np.round(hp).astype(int)), int(0.15 * d * PX_PER_MM),
                       (245, 245, 245), -1, cv2.LINE_AA)
    return sheet


def render(view, noise=True, glare=False, seed=0):
    rng = np.random.default_rng(seed)
    sheet = cv2.imread(str(ROOT / "sheet_preview.png"))
    assert sheet.shape[:2] == (2970, 2100), sheet.shape
    sheet = draw_screws(sheet, glare, rng)

    h, w = sheet.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    H = cv2.getPerspectiveTransform(src, np.float32(VIEWS[view]))
    photo = cv2.warpPerspective(sheet, H, PHOTO_SIZE, flags=cv2.INTER_AREA,
                                borderMode=cv2.BORDER_CONSTANT,
                                borderValue=(BACKGROUND,) * 3)
    if noise:
        photo = cv2.GaussianBlur(photo, (0, 0), 1.0)
        # soft illumination falloff + sensor noise
        yy, xx = np.mgrid[0:PHOTO_SIZE[1], 0:PHOTO_SIZE[0]].astype(np.float32)
        light = 1.0 - 0.12 * (((xx - 1300) / 3000) ** 2 + ((yy - 1800) / 3500) ** 2)
        photo = photo.astype(np.float32) * light[..., None]
        photo += rng.normal(0, 4.0, photo.shape)
        photo = np.clip(photo, 0, 255).astype(np.uint8)
    return photo


def write_ground_truth(path):
    with open(path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["id", "nominal", "d_caliper_mm", "L_caliper_mm"])
        for i, (name, *_) in enumerate(SCREWS):
            d, L = parse_nominal(name)
            wr.writerow([i, name, f"{d:.2f}", f"{L:.2f}"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--view", choices=VIEWS, help="render one image instead of the standard set")
    ap.add_argument("--noise", action="store_true", help="blur + illumination falloff + sensor noise")
    ap.add_argument("--glare", action="store_true", help="bright specular stripes on the screws")
    ap.add_argument("--out", help="output path for --view")
    args = ap.parse_args()

    if args.view:
        out = Path(args.out or OUT_DIR / f"{args.view}.jpg")
        out.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out), render(args.view, args.noise, args.glare), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"saved {out}")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, view, glare in (("top", "top", False), ("angle20", "angle20", False),
                              ("angle40", "angle40", False), ("top_glare", "top", True)):
        out = OUT_DIR / f"{name}.jpg"
        cv2.imwrite(str(out), render(view, noise=True, glare=glare), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"saved {out.relative_to(ROOT)}")
    write_ground_truth(OUT_DIR / "ground_truth.csv")
    print(f"saved {(OUT_DIR / 'ground_truth.csv').relative_to(ROOT)} ({len(SCREWS)} screws)")


if __name__ == "__main__":
    main()

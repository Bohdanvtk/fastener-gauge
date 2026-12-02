"""Step 6: compare measurements with ground truth.

Usage:
    python evaluate.py photos/synthetic/top.jpg               # one photo
    python evaluate.py photos/synthetic/top.jpg --undistort
    python evaluate.py --all                                  # every photo in photos/synthetic/,
                                                              # with and without undistort -> Markdown table

Ground truth: ground_truth.csv next to the photo if present, else the repo-level one.
Screws must lie in rows; ids follow reading order (rows top to bottom, left to right).
"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

from measure import draw_labels, measure
from rectify import DEBUG_DIR, ROOT, load_calibration, load_layout, read_image, rectify

ROW_GAP_MM = 30          # a new row starts when cy jumps by more than this
SYNTH_DIR = ROOT / "photos" / "synthetic"


def load_ground_truth(photo):
    path = Path(photo).parent / "ground_truth.csv"
    if not path.exists():
        path = ROOT / "ground_truth.csv"
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return [{"id": int(r["id"]), "nominal": r["nominal"], "d": float(r["d_caliper_mm"]),
             "L": float(r["L_caliper_mm"])} for r in rows], path


def reading_order(results):
    """Group detections into rows by y, sort each row by x."""
    rows = []
    for r in sorted(results, key=lambda r: r["cy_mm"]):
        if rows and r["cy_mm"] - rows[-1][0]["cy_mm"] <= ROW_GAP_MM:
            rows[-1].append(r)
        else:
            rows.append([r])
    return [r for row in rows for r in sorted(row, key=lambda r: r["cx_mm"])]


def evaluate(photo, undistort=False, layout=None, save=True):
    layout = layout or load_layout()
    img = read_image(photo)
    K = dist = None
    if undistort:
        K, dist = load_calibration((img.shape[1], img.shape[0]))
    rectified, _, info = rectify(img, layout, K, dist)
    results, _, crop, _ = measure(rectified, layout)
    results = reading_order(results)
    gt, gt_path = load_ground_truth(photo)

    if len(results) != len(gt):
        print(f"[warn] {Path(photo).name}: detected {len(results)} objects, ground truth has {len(gt)}")
    pairs = list(zip(gt, results))
    ok = [g["nominal"] == r["label"] for g, r in pairs]
    ed = np.array([r["d_mm"] - g["d"] for g, r in pairs])
    eL = np.array([r["L_mm"] - g["L"] for g, r in pairs])

    if save:
        DEBUG_DIR.mkdir(exist_ok=True)
        stem = Path(photo).stem + ("_ud" if undistort else "")
        cv2.imwrite(str(DEBUG_DIR / f"{stem}_labeled.jpg"), draw_labels(crop, results))
        cv2.imwrite(str(DEBUG_DIR / f"{stem}_rectified.jpg"), rectified)

    return {"photo": Path(photo).name, "undistort": undistort, "n": len(gt),
            "detected": len(results), "correct": sum(ok), "reproj": info["reproj_mean"],
            "ed": ed, "eL": eL, "pairs": pairs, "ok": ok, "gt_path": gt_path}


def stats(e):
    if len(e) == 0:
        return "–"
    return f"{e.mean():+.2f} / {np.abs(e).max():.2f} / {e.std():.2f}"


def print_details(m):
    print(f"{m['photo']} (undistort={m['undistort']}), ground truth: {m['gt_path'].relative_to(ROOT)}")
    print(f"  reprojection error {m['reproj']:.2f} px")
    for (g, r), ok in zip(m["pairs"], m["ok"]):
        print(f"  #{g['id']}: {g['nominal']:6s} -> {r['label']:7s} {'ok ' if ok else 'BAD'}  "
              f"d {r['d_mm']:.2f} ({r['d_mm'] - g['d']:+.2f})  L {r['L_mm']:.2f} ({r['L_mm'] - g['L']:+.2f})")
    print(f"  correct {m['correct']}/{m['n']}  Ø err mean/max|·|/std {stats(m['ed'])}  "
          f"L err {stats(m['eL'])} mm")


def table(metrics):
    lines = ["| Photo | Undistort | Correct | Ø error, mm (mean / max abs / std) "
             "| L error, mm (mean / max abs / std) | Reproj., px |",
             "|---|---|---|---|---|---|"]
    for m in metrics:
        lines.append(f"| {m['photo']} | {'yes' if m['undistort'] else 'no'} | "
                     f"{m['correct']}/{m['n']} | {stats(m['ed'])} | {stats(m['eL'])} | {m['reproj']:.2f} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", nargs="?", help="photo (HEIC/JPG/PNG)")
    ap.add_argument("--undistort", action="store_true", help="apply cv2.undistort with calibration.npz")
    ap.add_argument("--all", action="store_true", help="all photos in photos/synthetic/, with and without undistort")
    args = ap.parse_args()

    layout = load_layout()
    if args.all:
        metrics = []
        for photo in sorted(SYNTH_DIR.glob("*.jpg")):
            for ud in (False, True):
                try:
                    m = evaluate(photo, ud, layout)
                except RuntimeError as e:
                    print(f"[fail] {photo.name} undistort={ud}: {e}")
                    continue
                print_details(m)
                metrics.append(m)
        md = table(metrics)
        DEBUG_DIR.mkdir(exist_ok=True)
        (DEBUG_DIR / "results.md").write_text(md + "\n")
        print("\n" + md + "\n\nsaved debug/results.md")
    elif args.image:
        print_details(evaluate(args.image, args.undistort, layout))
    else:
        ap.error("give a photo or --all")


if __name__ == "__main__":
    main()

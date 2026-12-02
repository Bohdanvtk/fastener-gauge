# fastener-gauge

Identify metric screws (M3×10, M3×20, M4×20 …) from **one phone photo** of the screws lying on a
printed A4 sheet with four ArUco markers.
Calibrated camera → plane homography → millimetres → nearest standard size.

> **Results below are on synthetic images rendered from the printed sheet; real-photo validation is pending.**
> Ground truth for these images = the nominal sizes they were rendered with, not caliper readings.

![pipeline](docs/pipeline.jpg)

## How it works

| Step | File | What happens |
|---|---|---|
| 1 | `rectify.py` | optional `cv2.undistort` with the iPhone calibration (`calibration.npz`) |
| 2 | `rectify.py` | 4 ArUco markers → 16 point pairs (px ↔ mm) → `findHomography` → top-down "scan" at **10 px = 1 mm** |
| 3 | `measure.py` | crop the work zone, Otsu threshold, morphological close, external contours |
| 4 | `measure.py` | `minAreaRect` → rotate each screw horizontal → thickness profile along the axis → **Ø** (95th percentile of the shank) and **L** (full length, countersunk head included) |
| 5 | `measure.py` | snap to the nearest standard: Ø ∈ {3,4,5,6} (±0.4 mm), L ∈ {6…30} (±1 mm), otherwise `?` |
| 6 | `evaluate.py` | sort into rows, match with `ground_truth.csv`, report accuracy and errors |

`make_synthetic.py` draws ISO 2009 countersunk screw silhouettes (head trapezoid + threaded shank)
onto the sheet and warps it into a 3024×4032 "photo" (top-down, ~20°, ~40°) with blur, uneven light,
sensor noise and optional specular glare.

![labeled result](docs/closeup.jpg)

## Results (synthetic, 9 screws per image)

| Photo | Undistort | Correct | Ø error, mm (mean / max abs / std) | L error, mm (mean / max abs / std) | Reproj., px |
|---|---|---|---|---|---|
| top.jpg | no | **9/9** | +0.02 / 0.10 / 0.04 | +0.21 / 0.30 / 0.03 | 0.20 |
| top.jpg | yes | 9/9 | +0.04 / 0.10 / 0.05 | +0.38 / 0.60 / 0.15 | 9.93 |
| angle20.jpg | no | **9/9** | +0.04 / 0.18 / 0.06 | +0.23 / 0.30 / 0.05 | 0.23 |
| angle20.jpg | yes | 9/9 | +0.02 / 0.10 / 0.06 | +0.38 / 0.50 / 0.11 | 6.08 |
| angle40.jpg | no | **9/9** | −0.00 / 0.18 / 0.08 | +0.24 / 0.30 / 0.05 | 0.29 |
| angle40.jpg | yes | 9/9 | +0.01 / 0.10 / 0.07 | +0.34 / 0.50 / 0.13 | 4.06 |
| top_glare.jpg | no | **9/9** | +0.09 / 0.28 / 0.09 | +0.28 / 0.40 / 0.06 | 0.20 |
| top_glare.jpg | yes | 9/9 | +0.11 / 0.20 / 0.07 | +0.41 / 0.60 / 0.13 | 9.93 |

Reproj. = mean ArUco corner reprojection error after the homography (output px, 1 px = 0.1 mm).

**What this shows**
- The geometry works: 36/36 labels correct, Ø within ±0.3 mm, L within +0.4 mm without undistort.
- **Length has a systematic +0.2…0.3 mm bias** (it is there even on the ideal, un-warped sheet):
  antialiased edges + whole-pixel counting at both ends. A single offset calibrated on a reference
  part, or sub-pixel edges, would remove most of it.
- **Undistort hurts here** — as expected: the synthetic photos have no lens distortion, so applying
  the calibration's k-coefficients *adds* it (reprojection 0.2 → 4–10 px, L error ×1.5–2). This is the
  experiment to repeat on real iPhone photos, which are probably already distortion-corrected in software.
- **Glare** in the form of thin stripes inside the silhouette is closed by `MORPH_CLOSE`; Ø drifts by ~+0.1 mm.

![glare](docs/glare_example.jpg)

## Limitations — where it will break on real photos
- **Synthetic is too kind**: silhouettes are flat, so the ~40° view shows no parallax and no shadows.
- **Head height parallax**: a part raised by *h* looks longer by ≈ *L·h/H* (H = 300 mm, h = 2 mm, L = 20 mm → +0.13 mm), worse when tilted.
- **Stainless glare**: a highlight on the *edge* merges with the white paper and eats into Ø; shadows do the opposite.
- **Sheet flatness**: a lifted marker corrupts the homography for the whole sheet — tape all four corners.
- **Lens distortion is unreliable at the edges**: the calibration board only covered the centre of the frame.

**On a production line:** fixed camera, backlight, telecentric lens — silhouettes become binary,
parallax disappears and the homography is calibrated once.

**Next:** real iPhone photos + caliper ground truth (`ground_truth.csv` at the repo root is reserved for that).

## Usage
```bash
pip install -r requirements.txt
python make_sheet.py                                   # sheet.pdf — print at 100 %
python make_synthetic.py                               # photos/synthetic/*.jpg + ground_truth.csv
python rectify.py photos/synthetic/angle40.jpg         # debug/*_rectified.jpg, scale check
python measure.py photos/synthetic/angle40.jpg         # debug/*_labeled.jpg, *_measurements.csv
python evaluate.py photos/synthetic/top.jpg --undistort
python evaluate.py --all                               # the table above -> debug/results.md
```

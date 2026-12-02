<div align="center">

# 🔩 fastener-gauge

**Measure and identify metric screws from a single phone photo.**
Calibrated camera → plane homography → millimetres → nearest standard size.

![Python](https://img.shields.io/badge/python-3.10-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-ArUco%20%7C%20homography-5C3EE8?logo=opencv&logoColor=white)
![No ML](https://img.shields.io/badge/neural%20networks-none-lightgrey)
![Status](https://img.shields.io/badge/status-complete-2ea44f)
![Type](https://img.shields.io/badge/type-learning%20project-blue)

<img src="docs/pipeline.jpg" width="100%" alt="pipeline: photo → rectified sheet → mask → labels">

</div>

## ✨ About

A **completed learning project** in classical computer vision: a pocket-sized prototype of an
industrial inspection station. Lay screws on a printed A4 sheet with four ArUco markers, take one
photo at any reasonable angle — the program rectifies the sheet, measures every screw in millimetres
and names it: `M3x10`, `M3x20`, `M4x20` …

**Practical use.** Sorting a box of mixed screws without a caliper; checking that a batch matches the
order; a cheap, explainable baseline before investing in a fixed camera rig. The same chain
(calibration → plane → mm → tolerance check) is what real optical gauging lines do.

**What it demonstrates:** camera calibration, fiducial markers, planar homography, Otsu segmentation,
contour geometry, measurement-error analysis — and being honest about where the method breaks.

> [!NOTE]
> The results below are on **synthetic images** rendered from the printed sheet
> (`make_synthetic.py`); ground truth = the nominal sizes they were rendered with. The pipeline
> runs unchanged on real iPhone photos (HEIC supported).

## 🗺️ Module map

```mermaid
flowchart LR
    subgraph prep["Preparation"]
        A["make_sheet.py<br/>A4 sheet + ArUco<br/>sheet_layout.json"]
        C[("calibration.npz<br/>K, dist")]
        S["make_synthetic.py<br/>rendered test photos<br/>+ ground_truth.csv"]
    end
    subgraph core["Measurement pipeline"]
        R["rectify.py<br/>undistort · ArUco · homography<br/>→ 10 px = 1 mm"]
        M["measure.py<br/>Otsu · contours · profile<br/>→ Ø, L, label"]
    end
    E["evaluate.py<br/>match ground truth<br/>→ accuracy · error table"]
    P(["📷 photo"])

    A -- printed --> P
    S --> P
    P --> R
    C -.-> R
    R --> M --> E
    S -. ground truth .-> E
```

| Module | Role | Key output |
|---|---|---|
| [`make_sheet.py`](make_sheet.py) | Generates the printable A4 sheet: 4 ArUco markers (40 mm), 100 mm scale, dashed work zone | `sheet.pdf`, `sheet_layout.json` |
| [`rectify.py`](rectify.py) | Optional undistort → finds markers → 16 point pairs → homography → top-down "scan" at 10 px/mm | rectified 2100×2970 image, reprojection error |
| [`measure.py`](measure.py) | Segments screws, rotates each horizontal, reads the thickness profile, snaps to standard sizes | Ø, L, label per screw, labeled image |
| [`evaluate.py`](evaluate.py) | Sorts screws into rows, matches ground truth, computes accuracy and error stats; `--all` builds the table | Markdown results table |
| [`make_synthetic.py`](make_synthetic.py) | Draws ISO 2009 countersunk screws on the sheet and warps it into phone-like photos (0°/20°/40°, noise, glare) | `photos/synthetic/*.jpg` |

## ⚙️ How it works

| # | Step | Idea |
|---|---|---|
| 1 | **Undistort** *(optional)* | remove lens distortion with the iPhone calibration |
| 2 | **Homography** | the marker corners are known in mm → map the photo onto the sheet plane, 10 px = 1 mm |
| 3 | **Segmentation** | crop the work zone, Otsu threshold, morphological close (fills glare and thread gaps) |
| 4 | **Measurement** | `minAreaRect` → rotate horizontal → thickness per column → **Ø** = 95th pct of the shank, **L** = full length (countersunk head included) |
| 5 | **Standard size** | nearest of Ø {3,4,5,6} within ±0.4 mm and L {6…30} within ±1 mm, otherwise `?` |

<p align="center"><img src="docs/closeup.jpg" width="100%" alt="labeled close-up"></p>

## 📊 Results

<div align="center">

| | |
|:---:|:---:|
| **36 / 36** screws identified | **≤ 0.3 mm** diameter error |
| **+0.2…0.3 mm** length bias | **0.2–0.3 px** homography error |

</div>

![per-screw error](docs/errors.png)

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

**Takeaways**
- ✅ **Perspective is not a problem** — a 40° shot measures as well as top-down: the homography absorbs it.
- 📏 **Length is biased by +0.2…0.3 mm** (present even on the ideal, un-warped sheet): antialiased edges
  and whole-pixel counting at both ends. Fixable with one offset calibrated on a reference part.
- ⚠️ **Undistort hurts here** — the images have no lens distortion, so the calibration *adds* it
  (reprojection 0.2 → 4–10 px). Lesson: a calibration fitted on a board that covered only the centre
  of the frame should be validated, not trusted; modern phones already correct distortion in software.
- ✨ **Glare** inside the silhouette is closed by morphology; Ø drifts by only ~+0.1 mm.

<p align="center"><img src="docs/glare_example.jpg" width="100%" alt="glare example"></p>

## 🚧 Where it breaks and why

| Problem | Effect | Mitigation |
|---|---|---|
| Head height (parallax) | a part raised by *h* looks longer by ≈ *L·h/H* (H = 300 mm, h = 2 mm, L = 20 mm → +0.13 mm) | shoot higher / telecentric lens |
| Stainless glare on the *edge* | edge merges with white paper → Ø too small | diffuse light, backlight |
| Shadows | dark halo merges with the part → Ø, L too large | diffuse light, backlight |
| Sheet not flat | a lifted marker corrupts the homography for the whole sheet | tape all four corners |
| Distortion at frame edges | calibration board covered only the centre | keep parts mid-frame, recalibrate |

**🏭 On a production line:** fixed camera, backlight, telecentric lens — silhouettes become binary,
parallax disappears, and the homography is calibrated once.

## 🚀 Quick start

```bash
pip install -r requirements.txt
python make_sheet.py                                   # sheet.pdf — print at 100 %
python make_synthetic.py                               # photos/synthetic/*.jpg + ground_truth.csv
python measure.py photos/synthetic/angle40.jpg         # debug/angle40_labeled.jpg
python evaluate.py --all                               # results table -> debug/results.md
```

Your own photo: print `sheet.pdf` at 100 %, tape it flat, lay screws inside the dashed zone in rows,
keep all four markers in frame, then `python measure.py your_photo.HEIC`.

<details>
<summary>📁 Repository layout</summary>

```
make_sheet.py        printable sheet + sheet_layout.json
rectify.py           undistort, ArUco, homography
measure.py           segmentation, profile, standard sizes
evaluate.py          accuracy and error statistics
make_synthetic.py    synthetic test photos
calibration.npz      iPhone 14 camera matrix and distortion
photos/synthetic/    rendered photos + ground_truth.csv
docs/                README figures
```
</details>

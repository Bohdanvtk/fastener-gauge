# fastener-gauge

Identify metric screws from one phone photo.
Put screws on a printed sheet with four markers, take a photo, get sizes in mm and a label like `M3x20`.

A finished learning project in classical computer vision (OpenCV, no neural networks).

![pipeline](docs/pipeline.jpg)

> Results are on synthetic images rendered from the printed sheet.
> Ground truth = the sizes the screws were drawn with.

## Files

```
make_sheet.py       makes the sheet to print (markers, ruler, work zone)
rectify.py          turns the photo into a flat top-down view, 10 px = 1 mm
measure.py          finds the screws and measures diameter and length
evaluate.py         compares measurements with ground truth, prints a table
make_synthetic.py   draws test photos with screws (straight, 20°, 40°, glare)

calibration.npz     camera parameters of the iPhone 14
sheet_layout.json   where the markers are on the sheet, in mm
photos/synthetic/   test photos + ground_truth.csv
docs/               pictures for this README
```

Flow: `photo → rectify.py → measure.py → evaluate.py`

## How it works

**1. Flatten the sheet** (`rectify.py`)
The four markers have known positions in mm. OpenCV finds them in the photo and computes a
homography — a transform that "unbends" the perspective. The result looks like a scan:
10 pixels = 1 mm, no matter what angle the photo was taken at.

**2. Separate screws from paper** (`measure.py`)
- Crop to the dashed work zone, so markers and ruler are not taken for screws.
- Convert to grayscale — only light vs dark matters.
- Blur slightly to remove grain and paper texture.
- Threshold: every pixel darker than a value becomes white (screw), the rest black (paper).
  The value is picked automatically by **Otsu**: it finds the gap between the "paper" and "screw" brightness groups.
- **Close**: grow the white shapes, then shrink them back. Small holes from glare get filled, the size stays the same.

**3. Find each screw**
- Trace the outer border of every white shape — one shape, one object.
- Drop shapes smaller than 2 mm² (dust).
- Fit the smallest rotated rectangle around each screw and turn the screw horizontal.

**4. Measure**
- Go along the screw column by column and count white pixels — that is its thickness at each point.
- The thicker end is the head. The shank starts where the thickness drops to normal.
- **Diameter** = the 95th percentile of shank thickness (thread is measured on the peaks;
  "almost the largest" ignores single stray pixels). The tip is skipped.
- **Length** = number of columns end to end. For countersunk screws the head is included.
- Divide by 10 to get mm.

**5. Name it**
Pick the nearest standard size: diameter 3/4/5/6 mm, length 6…30 mm.
If the nearest one is too far (> 0.4 mm for diameter, > 1 mm for length), write `?` instead of guessing.

![close-up](docs/closeup.jpg)

## Results

36 of 36 screws identified correctly. Diameter error up to 0.3 mm, length is about 0.2–0.3 mm too long.

![errors](docs/errors.png)

| Photo | Undistort | Correct | Ø error, mm (mean / max / std) | L error, mm (mean / max / std) |
|---|---|---|---|---|
| top | no | 9/9 | +0.02 / 0.10 / 0.04 | +0.21 / 0.30 / 0.03 |
| top | yes | 9/9 | +0.04 / 0.10 / 0.05 | +0.38 / 0.60 / 0.15 |
| 20° | no | 9/9 | +0.04 / 0.18 / 0.06 | +0.23 / 0.30 / 0.05 |
| 20° | yes | 9/9 | +0.02 / 0.10 / 0.06 | +0.38 / 0.50 / 0.11 |
| 40° | no | 9/9 | −0.00 / 0.18 / 0.08 | +0.24 / 0.30 / 0.05 |
| 40° | yes | 9/9 | +0.01 / 0.10 / 0.07 | +0.34 / 0.50 / 0.13 |
| glare | no | 9/9 | +0.09 / 0.28 / 0.09 | +0.28 / 0.40 / 0.06 |
| glare | yes | 9/9 | +0.11 / 0.20 / 0.07 | +0.41 / 0.60 / 0.13 |

What this means:
- The angle barely matters — the homography handles perspective.
- Length is always slightly too long because of soft edges. One fixed correction would remove it.
- Undistort makes it worse here: the test images have no lens distortion, so correcting it adds some.
- Glare inside the screw is filled by the close step.

## Limits

- **Head height.** The head sits above the paper, so it looks a bit bigger (≈ L·h/H, about 0.1 mm).
- **Glare on the edge** blends with the white paper and makes the screw look thinner.
- **Shadows** do the opposite.
- **Bent sheet.** A lifted marker breaks the whole measurement — tape the corners.

In a factory this is solved with a fixed camera, a backlight and a telecentric lens.

## Run

```bash
pip install -r requirements.txt
python make_sheet.py                          # sheet.pdf, print at 100 %
python make_synthetic.py                      # test photos
python measure.py photos/synthetic/top.jpg    # result in debug/top_labeled.jpg
python evaluate.py --all                      # results table
```

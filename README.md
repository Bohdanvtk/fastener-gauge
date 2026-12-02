# fastener-gauge

Identify metric screws from one phone photo. Screws lie on a printed sheet with four markers;
the program measures them in mm and names them (`M3x20`).

![pipeline](docs/pipeline.jpg)

## About

A finished learning project with a practical goal.

**Learning side.** It walks through the full chain of classical computer vision without neural
networks: camera calibration, marker detection, perspective correction, segmentation, contour
geometry and an honest check of measurement error.

**Practical side.** It sorts a box of mixed screws without a caliper and checks that a batch matches
the order. It is also a small model of how factories inspect parts with a camera: calibrated
camera → flat plane → millimetres → pass / fail against a standard size.

> Results are on synthetic images rendered from the printed sheet.

## How the files work together

```
make_sheet.py ──► sheet.pdf (print) ──► photo
                                          │
make_synthetic.py ──► test photos ────────┤
                                          ▼
                                     rectify.py      flat top-down view, 10 px = 1 mm
                                          ▼
                                     measure.py      finds screws, diameter + length
                                          ▼
                                     evaluate.py     compares with ground_truth.csv
```

## How it works

1. **Flatten.** The four markers have known positions, so the photo is warped into a top-down view.
2. **Separate.** Dark pixels become "screw" and light ones "paper"; Otsu picks the threshold.
3. **Measure.** Each screw is turned horizontal. Its thickness gives the diameter and its end-to-end size gives the length.
4. **Name.** The nearest standard size is chosen, or `?` if nothing is close.

![close-up](docs/closeup.jpg)

## Results

36 of 36 screws correct. Diameter error ≤ 0.3 mm, length ~0.2–0.3 mm too long.
Shooting angle (0°, 20°, 40°) barely matters.

![errors](docs/errors.png)

Glare inside the screw does not break the measurement:

![glare](docs/glare_example.jpg)

## Limits

Glare on the edges, shadows, head height and a bent sheet all shift the result.
In a factory this is solved with a fixed camera, a backlight and a telecentric lens.

## Run

```bash
pip install -r requirements.txt
python make_synthetic.py
python evaluate.py --all
```

# fastener-gauge

Identify metric screws from one phone photo. Screws lie on a printed sheet with four markers;
the program measures them in mm and names them (`M3x20`).
A finished learning project in classical computer vision, no neural networks.

![pipeline](docs/pipeline.jpg)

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

1. **Flatten** — the four markers have known positions, so the photo is warped into a top-down view.
2. **Separate** — dark pixels become "screw", light ones "paper" (Otsu picks the threshold).
3. **Measure** — each screw is turned horizontal; thickness → diameter, end to end → length.
4. **Name** — nearest standard size, or `?` if nothing is close.

## Results

36 of 36 screws correct. Diameter error ≤ 0.3 mm, length ~0.2–0.3 mm too long.
Shooting angle (0°, 20°, 40°) barely matters.

![errors](docs/errors.png)

## Run

```bash
pip install -r requirements.txt
python make_synthetic.py
python evaluate.py --all
```

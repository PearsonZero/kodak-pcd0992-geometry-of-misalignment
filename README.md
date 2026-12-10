[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20148259.svg)](https://doi.org/10.5281/zenodo.20148259)
# The Geometry of Misalignment

**Angular Distance Between Image-Specific KLT Axes and BT.601 Fixed Axes Across the Kodak Lossless True Color Image Suite**

Baetzel, J. (2026c)

> **Part 3 of the Kodak Inter-Channel Redundancy Series** — measures the angles between each image's KLT principal axes and fixed BT.601-derived reference directions, alongside the per-image decorrelation efficiency documented in [Per-Image Decorrelation Efficiency of the BT.601 Fixed Transform](https://github.com/PearsonZero/kodak-pcd0992-bt601-decorrelation-gap).

-----

## Research status — December 2026

This repository preserves the historical May 2026 records. The manuscript, the 24 per-image PDFs and JSONs, `geometry_suite_summary.json` and the generator `kodak_geometry_pdfs.py` are unchanged. This README and METHODOLOGY.md have been corrected, the Paper II inputs have been added with commit provenance, and a read-only verification script has been added. See [CORRECTIONS.md](CORRECTIONS.md).

Every archived angle, efficiency, fitted value and regression statistic reproduces from the Paper II records. The corrections concern interpretation: the BT.601-derived reference directions are not mutually orthogonal, so the transform is not a rotation; PC2 and PC3 together account for a mean 9.59% of total variance, with their combined share below 5% in 9 of 24 images; and the regression is an in-sample descriptive fit.

-----

This investigation measures the angles between each image's Karhunen–Loève transform (KLT) principal axes and fixed reference directions derived from BT.601 (full-range JPEG/JFIF coefficients), across the 24 photographs of the Kodak Lossless True Color Image Suite.

A three-angle regression accounts for 57.6% of the variation in statistical decorrelation efficiency within the corpus (R² = 0.576, adjusted R² = 0.513, F(3,20) = 9.07, p < 0.001). An energy-weighted composite of the same angles accounts for 0.74%. This is an in-sample descriptive fit. The two chrominance angles are nearly collinear (r = 0.9993), so the individual coefficients are not interpreted separately.

Across the suite, θ₂ (PC2↔Cb) spans 55.86° and θ₃ (PC3↔Cr) spans 54.97°, while θ₁ (PC1↔Y) spans 11.04°.

The repository contains the per-image measurements, the regression results, the historical generation code and a read-only verifier for the archived records.

## Key Findings

| Metric | Value |
|---|---|
| Three-angle model R² | 0.576 |
| Adjusted R² | 0.513 |
| Overall F-test | F(3, 20) = 9.07, p = 0.00054 |
| Energy-weighted model R² | 0.0074 |
| θ₁ (PC1↔Y) range | 21.89° – 32.93° (11.04°) |
| θ₂ (PC2↔Cb) range | 23.89° – 79.75° (55.86°) |
| θ₃ (PC3↔Cr) range | 21.98° – 76.95° (54.97°) |
| θ₂–θ₃ correlation | r = 0.9993 |

Efficiency is the relative reduction in mean absolute inter-channel correlation (Avg |r|) from RGB to YCbCr, as measured in Paper II. It is a statistical decorrelation measure, not a compression measurement. Leave-one-out RMSE is 12.07 percentage points against 9.47 in-sample. No association between any single angle and the Cb–Cr residual reaches nominal significance. Detailed diagnostics are in [CORRECTIONS.md](CORRECTIONS.md) §3–§4.

**See the data:** [kodim01](https://github.com/PearsonZero/kodak-pcd0992-geometry-of-misalignment/blob/main/PDF%20and%20JSON/kodim01_geometry.pdf) (strongly one-dimensional — θ₂ = 67.54°, efficiency = 53.0%) · [kodim04](https://github.com/PearsonZero/kodak-pcd0992-geometry-of-misalignment/blob/main/PDF%20and%20JSON/kodim04_geometry.pdf) (largest θ₂ — 79.75°, efficiency = 33.1%) · [kodim22](https://github.com/PearsonZero/kodak-pcd0992-geometry-of-misalignment/blob/main/PDF%20and%20JSON/kodim22_geometry.pdf) (highest efficiency — 82.3%)

## Definitions

- **Principal axes and reference directions.** The KLT eigenvectors of each image form an orthonormal basis. The three BT.601-derived rows (Y, Cb, Cr), normalized to unit length, are fixed reference directions that are not mutually orthogonal: the directed-vector angles between them are 116.8° (Y–Cb), 103.9° (Y–Cr) and 88.1° (Cb–Cr), and the corresponding acute axis angles are 63.2°, 76.1° and 88.1°. BT.601 YCbCr is therefore a fixed linear transform, not a rotation.
- **Axis angles.** Each θᵢ = arccos(|eᵢ · bᵢ|) is the acute angle (0°–90°) between two axes. The absolute value makes it independent of each eigenvector's arbitrary sign. It is not the angle between directed vectors, which ranges from 0° to 180°. The PC1↔Y, PC2↔Cb and PC3↔Cr pairings follow eigenvalue order. The total θ is the sum of the three angles, not a single three-dimensional rotation angle.
- **Variance fractions.** PC1, PC2 and PC3 percentages are fractions of each image's total variance along its own principal axes. They are not the variances of the fixed Y, Cb and Cr channels.
- **Fit and prediction.** R² is the proportion of the observed efficiency variance explained by the fitted model within these 24 images. The fitted values are not independently validated predictions.

## What's in This Repo

```
/
├── README.md
├── METHODOLOGY.md
├── CORRECTIONS.md                                ← Corrections and verification record
├── baetzel_2026c_geometry_of_misalignment.pdf   ← Full paper (historical)
├── kodak_geometry_pdfs.py                        ← PDF + JSON generator (historical)
├── PDF and JSON/
│   ├── geometry_suite_summary.json                ← Aggregate metrics + regression
│   ├── kodim01_geometry.json                      ← Per-image data (×24)
│   ├── kodim01_geometry.pdf                       ← Per-image data sheet (×24)
│   └── ...
├── upstream/
│   ├── paper2-3e6354a.sha256                      ← Provenance: source commit, SHA-256, Git blob
│   └── paper2-3e6354a/kodim01_gap_analysis.json  ← Paper II inputs (×24, byte-identical)
└── scripts/
    ├── verify_records.py                          ← Read-only verifier
    ├── test_verify_records.py                     ← Failure-case tests
    └── historical_manifest.sha256                 ← SHA-256 of the 51 historical files
```

Each per-image PDF has two pages: (1) fitted vs. measured efficiency with the image's angular profile, and (2) model comparison, axis-specific residual correlations, key figures and the global model. Each per-image JSON contains the three angles, their sum, the energy-weighted angle, the efficiency, the fitted value, the residual and the diagnostic tier.

## Verification

```
python3 scripts/verify_records.py
python3 scripts/test_verify_records.py
```

The verifier uses the Python standard library only. It checks the integrity of the historical files and of the Paper II inputs, reconstructs every archived angle, efficiency, regression statistic and summary value from those inputs, and compares the README and CORRECTIONS.md tables with the records. It verifies the archived records; it is not a pixel-level reproduction. Reports are written to a new folder under `verification_output/`. Optionally, `--paper2-repo DIR` also compares the inputs byte for byte with a local Paper II checkout at commit `3e6354a`.

## How to Reproduce

The generator operates only on the Paper II JSON records. The Kodak images and Pillow are not required.

**Requirements:** Python 3, NumPy, matplotlib.

```
python3 scripts/verify_records.py
python3 kodak_geometry_pdfs.py --input upstream/paper2-3e6354a --output ./paper3_output
```

Run the verifier first to confirm the inputs. Use a new output folder: the generator overwrites files of the same name and does not stop if an input is missing, so never point `--output` at `PDF and JSON/`. The regenerated JSONs are byte-identical to the archived JSONs. The regenerated PDFs contain the same values but are not byte-identical, because the rendering depends on the installed fonts and matplotlib version.

## Related Work

**Paper 1:** Baetzel, J. (2026a). *Statistical Characterization of Inter-Channel Redundancy Structure in the Kodak Lossless True Color Image Suite.* Per-image covariance, eigendecomposition and dimensionality tiers.

**Paper 2:** Baetzel, J. (2026b). *Per-Image Decorrelation Efficiency of the BT.601 Fixed Transform.* BT.601 decorrelation efficiency against the per-image KLT and the Cb–Cr residual structure.

**Companion:** Baetzel, J. (2026). *The Orthogonal Constraint on Chrominance Axis Misalignment.* Examines the coupling of θ₂ and θ₃ (r = 0.9993 across the 24 images).

## References

1. Wallace, G.K. "The JPEG still picture compression standard." *Communications of the ACM*, vol. 34, no. 4, pp. 30–44, 1991.
2. ITU-R Recommendation BT.601-7, 2011.
3. Watanabe, S. "Karhunen–Loève Expansion and Factor Analysis." pp. 635–660, 1965.
4. Baetzel, J. (2026a). "Statistical Characterization of Inter-Channel Redundancy Structure in the Kodak Lossless True Color Image Suite."
5. Baetzel, J. (2026b). "Per-Image Decorrelation Efficiency of the BT.601 Fixed Transform."
6. Baetzel, J. (2026). "The Orthogonal Constraint on Chrominance Axis Misalignment in the Kodak Lossless True Color Image Suite."

## Citation

```
Baetzel, J. (2026c). The Geometry of Misalignment: Angular Distance
Between Image-Specific KLT Axes and BT.601 Fixed Axes Across the
Kodak Lossless True Color Image Suite.
```

## License

Statistical analysis and data sheets by Jasmine Baetzel (2026). Benchmark images from the Kodak Lossless True Color Image Suite (PCD0992), released by Eastman Kodak Company for unrestricted usage.

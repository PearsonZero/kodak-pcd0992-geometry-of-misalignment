# Methodology

## Overview

This document describes the computation used to generate the per-image results in this repository. The analysis operates entirely on the per-image Paper II records; no image-level processing is performed. Every value is deterministic. Corrections to the historical text are listed in [CORRECTIONS.md](CORRECTIONS.md).

## Source Data

The inputs are the 24 per-image gap-analysis JSON files of Baetzel (2026b), each containing the PCA eigendecomposition (eigenvalues, eigenvectors, variance explained, condition number) originally computed in Baetzel (2026a), the RGB and YCbCr mean absolute correlations, and the YCbCr residual correlations. Byte-identical copies from commit `3e6354a` of the [Paper II repository](https://github.com/PearsonZero/kodak-pcd0992-bt601-decorrelation-gap) are kept in `upstream/paper2-3e6354a/`, with their SHA-256 and Git blob identifiers in `upstream/paper2-3e6354a.sha256`.

## Pipeline

### 1. BT.601-Derived Reference Directions

The full-range JPEG/JFIF YCbCr coefficients derived from BT.601 define three row vectors in RGB space:

```
Y  = [ 0.299,     0.587,     0.114    ]
Cb = [-0.168736, -0.331264,  0.5      ]
Cr = [ 0.5,      -0.418688, -0.081312 ]
```

Each row is normalized to unit length:

| Axis | Unit Vector |
|---|---|
| Y | [0.4472, 0.8780, 0.1705] |
| Cb | [-0.2708, -0.5317, 0.8025] |
| Cr | [0.7608, -0.6371, -0.1237] |

These reference directions are not mutually orthogonal. The directed-vector angles between them are 116.8° (Y–Cb), 103.9° (Y–Cr) and 88.1° (Cb–Cr); the corresponding acute axis angles, the convention used for θᵢ in §2, are 63.2°, 76.1° and 88.1°. The YCbCr transform is therefore a fixed linear transform, not a rotation. The KLT eigenvectors of each image form an orthonormal basis.

### 2. Axis Angles

For each image, each KLT eigenvector is normalized to unit length and compared with its paired reference direction:

```
θᵢ = arccos( clip(| eᵢ · bᵢ |, 0, 1) )
```

where eᵢ is the i-th eigenvector and bᵢ the i-th unit reference direction. The absolute value removes the arbitrary sign of each eigenvector, and clipping guards the arccosine against rounding beyond 1. The result is the acute angle between the two axes, from 0° to 90°, in degrees. It is not the angle between directed vectors, which would range from 0° to 180°.

* **θ₁ (PC1↔Y):** first principal axis and the luminance direction
* **θ₂ (PC2↔Cb):** second principal axis and the Cb direction
* **θ₃ (PC3↔Cr):** third principal axis and the Cr direction

The pairing follows eigenvalue order. The total θ is θ₁ + θ₂ + θ₃; it is a sum of three axis angles, not a single three-dimensional rotation angle. Angles are computed from the six-decimal eigenvectors without intermediate rounding and stored to two decimals.

### 3. Energy-Weighted Composite Angle

```
θ_weighted = Σ (λᵢ / Σλ) · θᵢ
```

where λᵢ are the eigenvalues. Each angle is weighted by the fraction of the image's variance along the corresponding principal axis. These variance fractions refer to the image's own principal axes, not to the fixed Y, Cb and Cr channels.

### 4. Decorrelation Efficiency

Efficiency is computed from the stored Paper II values and rounded to one decimal before fitting:

```
Efficiency = (RGB avg |r| − YCbCr avg |r|) / RGB avg |r| × 100
```

It measures statistical decorrelation (the reduction in mean absolute inter-channel correlation), not compression performance.

### 5. Three-Angle Regression

An ordinary least-squares fit with intercept regresses the 24 efficiencies on the three unrounded angles. It produces the coefficients, R and R², and each image's fitted value and residual. R² is the proportion of observed efficiency variance explained by the fit within these 24 images. The fitted values are in-sample; they are not independently validated predictions. θ₂ and θ₃ are nearly collinear (r = 0.9993), so the individual coefficients are not interpreted as independent contributions. The overall F-test, adjusted R², coefficient tests, variance inflation factors and leave-one-out error are given in CORRECTIONS.md §3.

A separate single-predictor fit uses the energy-weighted composite angle.

### 6. Axis-Specific Residual Correlations

Pearson correlations are computed between each angle (θ₁, θ₂, θ₃) and each absolute YCbCr residual correlation (|Y–Cb|, |Y–Cr|, |Cb–Cr|), giving a 3×3 matrix. The published threshold r = 0.404 is the nominal two-tailed critical value at p < 0.05 for one comparison (df = 22). Across the nine comparisons, three are nominally significant and none survives Bonferroni adjustment (CORRECTIONS.md §4).

### 7. Diagnostic Tiers

Aligned, Moderate and Critical are efficiency-based tiers. With the 24 efficiencies sorted in ascending order, the thresholds are the 9th and 17th values (53.0% and 61.9%), used as inclusive lower bounds:

* **Critical:** efficiency below 53.0%
* **Moderate:** efficiency at least 53.0% and below 61.9%
* **Aligned:** efficiency at least 61.9%

Each tier holds eight images. These tiers are distinct from the Paper I dimensionality tiers, which are carried forward unchanged.

## Output Format

Each image produces one JSON file containing:

* Image ID, title, dimensionality tier, condition number
* Variance explained per principal component
* θ₁, θ₂, θ₃ and their total
* Energy-weighted angle
* Decorrelation efficiency
* Fitted efficiency (three-angle model) and residual
* Diagnostic tier

Each image produces one two-page PDF:

* **Page 1:** fitted vs. measured efficiency for all 24 images, this image highlighted; the image's angular profile against the suite
* **Page 2:** measured, three-angle fitted and energy-weighted fitted efficiency; the residual-correlation table; key figures; the global model equation

One suite summary JSON records the regression parameters, the angular statistics, the energy-weighted R² and the diagnostic tier thresholds.

## Reproduction

```
python3 scripts/verify_records.py
python3 kodak_geometry_pdfs.py --input upstream/paper2-3e6354a --output ./paper3_output
```

Use a new output folder; the generator overwrites files of the same name and skips missing inputs. The regenerated JSONs are byte-identical to the archive. The PDFs contain the same values but depend on the rendering environment for their bytes.

## Dependencies

| Package | Role |
|---|---|
| Python 3 | Runtime; the verifier uses the standard library only |
| NumPy | Angle computation and least-squares regression in the generator |
| matplotlib | PDF generation (per-image data sheets) |

No trained models and no tuned parameters. Every value is deterministic from the Paper II records.

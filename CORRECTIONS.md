# Research corrections and clarification — December 9, 2026

This document corrects and clarifies the historical Geometry of Misalignment repository (Paper III). The manuscript (`baetzel_2026c_geometry_of_misalignment.pdf`), the 24 per-image PDFs, the 24 per-image JSONs, `geometry_suite_summary.json` and the generator `kodak_geometry_pdfs.py` are unchanged. The archived version remains available in Git history (commit `c4f259c`) and through its archival record (DOI 10.5281/zenodo.20148259). No archived measurement changes.

## 1. Principal findings

The supported findings are:

- A three-angle least-squares fit accounts for 57.6% of the variation in decorrelation efficiency within the 24 images (R² = 0.576, adjusted R² = 0.513, F(3, 20) = 9.07, p = 0.00054).
- An energy-weighted composite of the same angles accounts for 0.74% (R² = 0.0074).
- θ₂ (PC2↔Cb) and θ₃ (PC3↔Cr) span 55.86° and 54.97°; θ₁ (PC1↔Y) spans 11.04°. Their standard deviations are 15.65°, 15.73° and 2.70°.
- No association between a single angle and the Cb–Cr residual reaches nominal significance.

Every archived angle, total, energy-weighted angle, efficiency, fitted value, residual and summary statistic reproduces from the Paper II records (§9).

## 2. Errata

| # | Location | As published | Corrected |
|---|---|---|---|
| 1 | README; Abstract; §1–§2 | KLT and BT.601 both operate as rotations of the RGB coordinates | The KLT eigenvectors form an orthonormal basis. The normalized BT.601-derived rows are not mutually orthogonal (directed-vector angles 116.8°, 103.9°, 88.1°; acute axis angles 63.2°, 76.1°, 88.1°), so BT.601 YCbCr is a fixed linear transform, not a rotation (§5) |
| 2 | README; Abstract; §4.3 | The chrominance axes carry less than 5% of total variance; luminance more than 95% | PC2 + PC3 carry a mean 9.59% (1.58%–30.72%), below 5% in 9 of 24 images; PC1 exceeds 95% in 9 of 24 (§6). These are principal-axis variance fractions, not variances of the fixed Y, Cb and Cr channels |
| 3 | §4.3 | PC1 "typically captures 85–98%" | 69.27%–98.42%; 18 of 24 images lie within 85–98% |
| 4 | §4.3 | The energy-weighted angle "collapses to approximately the PC1↔Y misalignment alone" | The two correlate at r = 0.780 and differ by up to 9.84°; their R² values against efficiency are 0.0074 and 0.185 |
| 5 | Table 2 | Multiple regression R = 0.760 | R = 0.759 (0.7592 in `geometry_suite_summary.json`). 0.760 corresponds to a refit on the 2-dp angles (§7) |
| 6 | §4.2 | The chrominance axes "add predictive power only when considered alongside the luminance axis" | θ₂ and θ₃ without θ₁ give R² = 0.546, and θ₁ is not significant in the three-angle fit (p = 0.24) |
| 7 | §5 | A two-predictor model with θ₁ and a single chrominance angle reduces the degrees of freedom "without loss of explanatory power" | θ₁ with θ₂, θ₃ or their mean gives R² = 0.29–0.30. The coupling of θ₂ and θ₃ is examined in the companion repository |
| 8 | §1 | A "nearly threefold" variation in efficiency | 2.61-fold (31.5% to 82.3%) |
| 9 | §2 | Cb and Cr coefficients −0.169, −0.331, −0.419, −0.081 | Abbreviated; the computation uses the precise matrix in §5 (as in Paper II CORRECTIONS.md, erratum 5) |
| 10 | README; Abstract; per-image PDFs | The energy-weighted composite "produces no predictive power" | It accounts for 0.74% of the observed variance within the corpus (r = 0.086, p = 0.69) |

## 3. Regression diagnostics

The historical fit regresses the 24 one-decimal efficiencies on the three unrounded angles with an intercept (n = 24, three predictors, 20 residual degrees of freedom).

| Diagnostic | Archived records |
|---|---|
| R² (historical fit) | 0.576397 |
| Multiple R | 0.759208 |
| Adjusted R² | 0.512857 |
| Overall F-test | F(3, 20) = 9.0713, p = 0.00053956 |
| In-sample RMSE | 9.4718 percentage points |
| Leave-one-out RMSE | 12.0733 percentage points |
| Leave-one-out (PRESS) R² | 0.3118 |
| Variance inflation factors | θ₁ 1.287; θ₂ 949.03; θ₃ 953.26 |
| θ₂–θ₃ correlation | r = 0.999335 |
| R² refit from the 2-dp archived angles | 0.577822 |

| Term | Coefficient | Standard error | t | p |
|---|---|---|---|---|
| θ₁ | 1.092704 | 0.9074 | 1.20 | 0.243 |
| θ₂ | −15.701337 | 4.2576 | −3.69 | 0.0015 |
| θ₃ | 15.348954 | 4.2475 | 3.61 | 0.0017 |
| Intercept | 74.791089 | 31.2637 | 2.39 | 0.027 |

The fit is descriptive. θ₂ and θ₃ are nearly collinear, and their coefficients are large and of opposite sign, so individual coefficients are not interpreted as independent contributions. The leave-one-out error exceeds the in-sample error, so the fitted values are not independently validated predictions.

## 4. Axis-specific residual correlations

Pearson r between each angle and each absolute YCbCr residual correlation from Paper II, with two-tailed p (n = 24):

| Angle | \|Y–Cb\| r (p) | \|Y–Cr\| r (p) | \|Cb–Cr\| r (p) |
|---|---|---|---|
| θ₁ (PC1↔Y) | −0.5396 (0.0065) | 0.0511 (0.81) | 0.0129 (0.95) |
| θ₂ (PC2↔Cb) | 0.0375 (0.86) | 0.5044 (0.012) | −0.0483 (0.82) |
| θ₃ (PC3↔Cr) | 0.0133 (0.95) | 0.5019 (0.012) | −0.0500 (0.82) |

| Significance | Archived records |
|---|---|
| Critical \|r\|, p < 0.05 two-tailed, df = 22 | 0.4044 |
| Nominally significant (p < 0.05) | 3 of 9 |
| Significant after Bonferroni adjustment (p < 0.05/9) | 0 of 9 |

The published threshold r = 0.404 is the nominal two-tailed critical value for one comparison. The absence of a nominally significant association with |Cb–Cr| reproduces. The manuscript's explanation of this absence as a structural property of BT.601 that persists in BT.709 and BT.2020 (§4.4) is an interpretation; it was not measured.

## 5. Angle and transform conventions

The reference rows are the full-range JPEG/JFIF YCbCr coefficients derived from BT.601:

```
Y  = [ 0.299,     0.587,     0.114    ]
Cb = [-0.168736, -0.331264,  0.5      ]
Cr = [ 0.5,      -0.418688, -0.081312 ]
```

The normalized rows are not mutually orthogonal. The directed-vector angles between them, arccos(bᵢ · bⱼ), are 116.8° (Y–Cb), 103.9° (Y–Cr) and 88.1° (Cb–Cr). The corresponding sign-invariant acute axis angles, arccos(|bᵢ · bⱼ|), the convention used for θᵢ below, are 63.2°, 76.1° and 88.1°.

Each row and each eigenvector is normalized to unit length. θᵢ = arccos(|eᵢ · bᵢ|), with the argument clipped to [0, 1], gives the acute angle between the two axes in degrees, from 0° to 90°. The absolute value makes the angle independent of each eigenvector's arbitrary sign. The pairing PC1↔Y, PC2↔Cb, PC3↔Cr follows eigenvalue order. It is a convention. The manuscript's statement that the angles "empirically validate" it (§3.1) rests on θ₁ lying within a narrow band (21.89°–32.93°); θ₂ and θ₃ are both smaller than θ₁ in kodim13 and kodim20.

The total θ is θ₁ + θ₂ + θ₃. It is not a single three-dimensional rotation angle between the two axis systems. The manuscript's statement that the fixed transform leaves residual correlation "in proportion to the angular distance" (§2) is not established: neither θ₂ nor θ₃ is individually associated with efficiency (§7).

## 6. Variance fractions

| Variance fraction | Archived records |
|---|---|
| Mean PC1 / PC2 / PC3 | 90.41% / 7.98% / 1.60% |
| Mean PC2 + PC3 | 9.59% |
| PC2 + PC3 range | 1.58% (kodim06) – 30.72% (kodim03) |
| PC2 + PC3 below 5% | 9 of 24 (kodim06, kodim08, kodim10, kodim12, kodim13, kodim16, kodim17, kodim20, kodim24) |
| PC1 above 95% | 9 of 24 |
| PC1 range | 69.27% (kodim03) – 98.42% (kodim06, kodim20) |
| PC1 within 85–98% | 18 of 24 |

These are each image's variance along its own principal axes. The variances of the fixed Y, Cb and Cr channels are different quantities.

## 7. Statistics supporting the errata

| Statistic | Archived records |
|---|---|
| Directed-vector angles between normalized BT.601-derived rows (Y–Cb, Y–Cr, Cb–Cr) | 116.8°, 103.9°, 88.1° |
| Acute axis angles between the same rows (Y–Cb, Y–Cr, Cb–Cr) | 63.2°, 76.1°, 88.1° |
| Bivariate r with efficiency: θ₁, θ₂, θ₃ | 0.430, −0.283, −0.258 |
| Bivariate p with efficiency: θ₁, θ₂, θ₃ | 0.036, 0.18, 0.22 |
| Energy-weighted angle vs efficiency | r = 0.086, p = 0.69 |
| Energy-weighted angle vs θ₁ | r = 0.780 |
| Energy-weighted angle minus θ₁ | −0.17° to 9.84° |
| R², θ₂ and θ₃ without θ₁ | 0.546 |
| R², θ₁ with θ₂, θ₃ or their mean | 0.300, 0.288, 0.294 |
| Efficiency range and ratio | 31.5% – 82.3%; 2.61-fold |

These are statistics of the archived values. They test the published statements; they are not proposed replacement models, and the historical three-angle fit is retained.

## 8. Rounding and precision conventions

- **Angles.** The generator computes the angles from the six-decimal Paper II eigenvectors without intermediate rounding, fits the regression to those unrounded angles, and stores the angles to two decimals. Refitting from the stored two-decimal angles gives R² = 0.577822 rather than 0.576397. This is a precision distinction; the archived fit reproduces exactly from the unrounded angles.
- **Efficiency.** Efficiency is computed from the stored RGB and YCbCr Avg |r| values as (RGB − YCbCr) / RGB × 100 and rounded to one decimal before fitting. It is not stored in the Paper II records.
- **Totals.** The JSONs store the unrounded sum of the three angles rounded to two decimals. Manuscript Table 1 sums the rounded angles. Ten totals differ by 0.01°:

| Image | Sum of rounded angles | Archived total |
|---|---|---|
| kodim01 | 160.71° | 160.72° |
| kodim02 | 159.39° | 159.38° |
| kodim07 | 141.05° | 141.04° |
| kodim08 | 119.21° | 119.22° |
| kodim09 | 87.36° | 87.35° |
| kodim14 | 96.68° | 96.67° |
| kodim15 | 168.89° | 168.88° |
| kodim18 | 104.47° | 104.48° |
| kodim19 | 94.00° | 94.01° |
| kodim22 | 110.80° | 110.79° |

- **Diagnostic tiers.** Aligned, Moderate and Critical are efficiency-based tiers. The thresholds are the 9th and 17th smallest efficiencies, used as inclusive lower bounds, so each tier holds eight images:

| Diagnostic tier | Efficiency | Images |
|---|---|---|
| Critical | below 53.0% | kodim02, kodim03, kodim04, kodim06, kodim09, kodim14, kodim18, kodim19 |
| Moderate | 53.0% to below 61.9% | kodim01, kodim08, kodim10, kodim11, kodim15, kodim16, kodim17, kodim21 |
| Aligned | 61.9% and above | kodim05, kodim07, kodim12, kodim13, kodim20, kodim22, kodim23, kodim24 |

## 9. Historical generator and reproduction

`kodak_geometry_pdfs.py` reads the 24 Paper II JSONs and writes the per-image PDFs, the per-image JSONs and the suite summary. It needs Python 3, NumPy and matplotlib; the Kodak images and Pillow are not used. The historical README's requirements and input path were incorrect.

Behaviors to know before running it:

- **Incomplete population.** A missing input produces a warning and is skipped, and the fit proceeds on the remaining images.
- **Overwriting.** The output folder is created if needed, and existing files with the same names are overwritten.
- **Fixed labels.** The PDFs print "p < 0.001" and "n = 24" as fixed text.

On December 9, 2026, the unmodified generator was run on the inputs in `upstream/paper2-3e6354a/` into a new folder. All 25 JSONs were byte-identical to the archive. The 24 PDFs contained the same values, but were not byte-identical: the archived PDFs omit glyphs (θ, ↔, –, —) that the original font did not render, and embedded metadata differs. Numerical reproduction is therefore exact; byte-identical PDF regeneration depends on the rendering environment.

The README gives instructions that use the verified inputs and a new output folder.

## 10. Historical PDF statements

The per-image PDFs are unchanged. They contain the following statements, corrected here:

- "R² = 0.007 | NO PREDICTIVE POWER" — the composite accounts for 0.74% of the observed variance (erratum 10).
- "Cb-Cr: NO SIGNAL — intrinsic to BT.601 chroma bisection" — no nominally significant association was found; the structural explanation was not measured (§4).
- "θ₂ and θ₃ are functionally coupled at r = 0.999 (Baetzel 2026c)" — the correlation is 0.9993. The citation label is Paper III's own; the companion work is reference [6] of the manuscript.
- "the geometric degrees of freedom are two … not three" — see erratum 7; the coupling is examined in the companion repository.

## 11. Verification

`scripts/verify_records.py` verifies the archived records without reading the Kodak images.

- **Inputs and provenance.** `upstream/paper2-3e6354a/` holds byte-identical copies of the 24 Paper II JSONs at commit `3e6354afe2f14238fffcbb549285d4dfb0604e40` of `PearsonZero/kodak-pcd0992-bt601-decorrelation-gap`. `upstream/paper2-3e6354a.sha256` records the source, commit, SHA-256 and Git blob SHA-1 of each. The blob IDs can be confirmed with `git ls-tree 3e6354a "PDF and JSON/"` in the Paper II repository, and `--paper2-repo DIR` compares the files with a local checkout. Verification needs no network access.
- **Integrity.** A manifest of exactly the 51 historical files, with SHA-256 checks, and complete record and input populations.
- **Reconstruction.** All 72 angles, 24 totals, 24 energy-weighted angles, 24 efficiencies, the coefficients, intercept, R and R², 24 fitted values, 24 residuals, the energy-weighted R², the 12 angular statistics and the tier thresholds and labels are recomputed from the inputs with the generator's conventions. The fit uses Householder QR. The carried-forward dimensionality tier, condition number and variance fractions must equal the inputs exactly.
- **Acceptance tolerance.** Eigenvectors and correlations are stored to six decimals and eigenvalues to four. The verifier propagates these half-units to first order through each reconstruction, allows 5% for higher-order terms and adds the half-unit of the precision the generator writes (two decimals for angles, fitted values and residuals; four for the energy-weighted angle, intercept, R and R²; six for coefficients). A value stored at reduced precision therefore cannot widen its own tolerance. The approximate first-order tolerance on an angle is at most 5×10⁻⁵°. On the coefficients it reaches about 0.03, because θ₂ and θ₃ are nearly collinear.
- **Observed result.** On December 9, 2026, all 144 per-image angles, totals, energy-weighted angles and efficiencies equal the reconstruction rounded to their stored precision, as do all 24 fitted values and residuals and all six regression values (three coefficients, intercept, R and R²).
- **Documentation.** The README Key Findings table and the tables in §3, §4, §6, §7 and §8 are read and compared with values derived from the records.

The verifier writes only to a new or empty folder outside the record and input folders and exits with status 1 on any failure. On December 9, 2026, it passed on the canonical files, and `scripts/test_verify_records.py` confirmed that it fails as intended on temporary copies with missing, unexpected or modified files, manifest faults, malformed or altered records and inputs, an altered suite summary and altered documentation tables. The canonical files were not modified.

## 12. Agreement with Papers I and II

The dimensionality tier, condition number and variance fractions in each Paper III JSON equal the Paper II inputs for 24 of 24 images. They also equal the canonical Paper I records at commit `0deeacc112d300ca737bc2a42cff2ea63deb04c9`; the tier names differ only in capitalization. Manuscript Table 1 lists kodim02 as Three-dimensional, in agreement with canonical Paper I. Angles computed from Paper I's four-decimal eigenvectors differ from those computed from Paper II's six-decimal eigenvectors by at most 0.0037°. Paper II's own agreement with Paper I is documented in its CORRECTIONS.md §10. The verifier depends on neither repository at run time.

## 13. Interpretation and priority

- The claims that this is the "first" such measurement (README), that the relationship "has not been quantified in three decades" (Abstract) or "has never been computed or published" (§1), and that Paper I was the "first published eigendecomposition" of the suite (§5) are withdrawn.
- Causal wording — that the angles explain "why" efficiency varies, that chrominance misalignment "causes" residual redundancy or "drives" the differences — is replaced by the associations measured within the 24 images.
- The suggestion that the unexplained variance "likely stems from" the condition number and ellipsoid shape (§5) is a hypothesis that was not tested.
- The empirical correlation of θ₂ and θ₃ is recorded here. Its geometric interpretation is examined in the companion repository.

## 14. Not changed and deferred

- **Historical materials.** The manuscript, the 24 PDFs, the 24 JSONs, `geometry_suite_summary.json` and the generator are unchanged. Their SHA-256 values are recorded in `scripts/historical_manifest.sha256`.
- **Deferred.** The repository About text, Zenodo versions, citation title and series navigation are deferred to a consolidated final review.

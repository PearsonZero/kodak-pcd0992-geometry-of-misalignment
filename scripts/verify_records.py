#!/usr/bin/env python3
"""
Read-only verification of the archived Paper III records.

This script verifies the published numerical records in `PDF and JSON/`
against an independent reconstruction from the Paper II inputs in
`upstream/paper2-3e6354a/`, and the historical files listed in
`scripts/historical_manifest.sha256`. It does not read the Kodak images,
so it is not a pixel-level reproduction. It checks:

  1. Population: exactly 24 per-image JSONs, 24 per-image PDFs and
     geometry_suite_summary.json in the record folder, and exactly the
     24 Paper II inputs in the upstream folder.
  2. Integrity: the historical manifest lists exactly the 51 historical
     files (no missing, duplicate, unexpected or malformed entries) and
     each SHA-256 matches. Each upstream input matches both the SHA-256
     and the Git blob SHA-1 recorded in upstream/paper2-3e6354a.sha256,
     whose header must name the source repository and commit. With
     --paper2-repo, each input is also compared byte for byte with a
     local Paper II checkout.
  3. Schema: required keys only, finite numbers, matching image IDs and
     titles, and unit-norm upstream eigenvectors.
  4. Carried-forward fields: dimensionality tier, condition number and
     variance fractions equal the upstream values exactly.
  5. Reconstruction, following the historical generator's conventions:
     the 72 angles θᵢ = arccos(|eᵢ·bᵢ|) between each normalized
     eigenvector and the normalized BT.601-derived reference row, with
     the argument clipped to [0, 1]; the 24 totals; the 24
     energy-weighted angles; the 24 efficiencies (rounded to one
     decimal, as the generator does before fitting); the three-angle
     least-squares fit (coefficients, intercept, R, R², 24 fitted values
     and 24 residuals); the energy-weighted R²; the 12 angular summary
     statistics; and the diagnostic tier thresholds and labels.
  6. Documentation: the README Key Findings table and the tables in
     CORRECTIONS.md are read from the documents and compared with
     values derived from the records, including the regression
     diagnostics (F-test, adjusted R², coefficient tests, VIFs,
     in-sample and leave-one-out RMSE), the residual-correlation matrix
     with nominal and Bonferroni-adjusted counts, the variance
     fractions and the rounding conventions.

PRECISION. A stored value with d decimal places is exact to within half
a unit in its last place (h = 0.5 × 10⁻ᵈ). Upstream eigenvectors and
correlations are stored to 6 dp and eigenvalues to 4 dp. Each
reconstructed value carries a first-order tolerance propagated from
those half-units (sum of |∂f/∂xᵢ| × hᵢ, with partial derivatives
evaluated numerically and enlarged by 5% for second-order terms). A
check passes when the archived value lies within that tolerance plus
the archived value's own half-unit. The report also counts how many
archived values equal the reconstruction rounded to their stored
precision. The fit is computed by Householder QR on the reconstructed
(unrounded) angles, as the generator used them; a refit on the 2-dp
archived angles is reported separately and is not the historical fit.

The report is written only to a new or empty folder outside the record
and upstream folders. Any missing, unexpected, invalid or mismatched
value fails the run with exit status 1.

Usage: python3 scripts/verify_records.py [--records DIR] [--upstream DIR]
       [--paper2-repo DIR] [--output DIR]
"""

import argparse
import datetime
import hashlib
import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RECORDS = "PDF and JSON"
UPSTREAM = "upstream/paper2-3e6354a"
UPSTREAM_MANIFEST = "upstream/paper2-3e6354a.sha256"
UPSTREAM_SOURCE = "PearsonZero/kodak-pcd0992-bt601-decorrelation-gap"
UPSTREAM_COMMIT = "3e6354afe2f14238fffcbb549285d4dfb0604e40"
IDS = [f"kodim{i:02d}" for i in range(1, 25)]
N = 24

# Full-range JPEG/JFIF YCbCr rows with BT.601-derived coefficients, as in
# kodak_geometry_pdfs.py.
BT601 = [[0.299, 0.587, 0.114],
         [-0.168736, -0.331264, 0.5],
         [0.5, -0.418688, -0.081312]]

TITLES = {
    "kodim01": "stone building", "kodim02": "red door", "kodim03": "hats",
    "kodim04": "portrait of a girl in red", "kodim05": "motocross bikes",
    "kodim06": "sailboat at anchor", "kodim07": "shuttered windows",
    "kodim08": "market place", "kodim09": "sailboats under spinnakers",
    "kodim10": "off-shore sailboat race", "kodim11": "sailboat at pier",
    "kodim12": "couple on beach", "kodim13": "mountain stream",
    "kodim14": "white water rafters", "kodim15": "girl with painted face",
    "kodim16": "tropical key", "kodim17": "monument",
    "kodim18": "model in black dress", "kodim19": "lighthouse in Maine",
    "kodim20": "P51 Mustang", "kodim21": "Portland Head Light",
    "kodim22": "barn and pond (KINSA Photo Contest)",
    "kodim23": "two macaws", "kodim24": "mountain chalet",
}
ANGLE_KEYS = ("theta_1_PC1_Y", "theta_2_PC2_Cb", "theta_3_PC3_Cr")
STAT_KEYS = ("PC1_Y", "PC2_Cb", "PC3_Cr")
PAIRS = ("Y_Cb", "Y_Cr", "Cb_Cr")
RECORD_KEYS = {"image_id", "title", "dimensionality_tier", "condition_number",
               "variance_explained_pct", "angular_misalignment", "energy_weighted_angle",
               "decorrelation_efficiency_pct", "predicted_efficiency_3axis", "residual_pp",
               "diagnostic_tier"}
# Decimal places written by the historical generator (write_summary): coefficients
# round(·, 6); intercept, R and R² round(·, 4). Acceptance uses these, never the
# decimal places of the value under verification.
REG_DP = {"theta1": 6, "theta2": 6, "theta3": 6, "intercept": 4}
R_DP = 4
R_CRIT_DOC = 0.404   # nominal two-tailed critical |r| at p < 0.05, df = 22 (as published)
ALPHA = 0.05

H = {dp: 0.5 * 10 ** -dp for dp in range(12)}  # half-unit in the last place
SAFETY = 1.05   # allowance for second-order terms in first-order propagation
EPS = 1e-9      # floating-point allowance


class Report:
    def __init__(self):
        self.failures, self.notes, self.counts = [], [], {}

    def fail(self, check, msg):
        self.failures.append(f"[{check}] {msg}")

    def ok(self, check):
        self.counts[check] = self.counts.get(check, 0) + 1

    def result(self, check, passed, msg):
        if passed:
            self.ok(check)
        else:
            self.fail(check, msg)
        return passed


# ---------------------------------------------------------------------------
# Numerical helpers (standard library only)
# ---------------------------------------------------------------------------
def num(d, *path):
    for p in path:
        d = d[p]
    if isinstance(d, bool) or not isinstance(d, (int, float)) or not math.isfinite(d):
        raise ValueError(f"{'.'.join(map(str, path))} is not a finite number")
    return float(d)


def within(stored, value, tol):
    return abs(stored - value) <= tol + EPS


def mean(x):
    return sum(x) / len(x)


def sd(x):
    m = mean(x)
    return math.sqrt(sum((a - m) ** 2 for a in x) / (len(x) - 1))


def pearson(x, y):
    mx, my = mean(x), mean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def unit(v):
    n = math.sqrt(sum(a * a for a in v))
    return [a / n for a in v]


BT601_UNIT = [unit(r) for r in BT601]


def axis_angle(e, b):
    """Acute angle in degrees between the axis of e and the unit vector b."""
    u = unit(e)
    c = min(1.0, max(0.0, abs(sum(x * y for x, y in zip(u, b)))))
    return math.degrees(math.acos(c))


def lstsq(X, y):
    """Least squares by Householder QR. Returns (coefficients, R factor)."""
    m, n = len(X), len(X[0])
    A = [row[:] + [yy] for row, yy in zip(X, y)]
    for k in range(n):
        norm = math.sqrt(sum(A[i][k] ** 2 for i in range(k, m)))
        if norm == 0:
            raise ValueError("rank-deficient design")
        alpha = -norm if A[k][k] >= 0 else norm
        v = [0.0] * m
        v[k] = A[k][k] - alpha
        for i in range(k + 1, m):
            v[i] = A[i][k]
        vv = sum(a * a for a in v[k:])
        if vv == 0:
            continue
        for j in range(k, n + 1):
            s = sum(v[i] * A[i][j] for i in range(k, m)) * 2 / vv
            for i in range(k, m):
                A[i][j] -= s * v[i]
    beta = [0.0] * n
    for i in range(n - 1, -1, -1):
        beta[i] = (A[i][n] - sum(A[i][j] * beta[j] for j in range(i + 1, n))) / A[i][i]
    return beta, [row[:n] for row in A[:n]]


def upper_inverse(R):
    n = len(R)
    inv = [[0.0] * n for _ in range(n)]
    for j in range(n):
        inv[j][j] = 1 / R[j][j]
        for i in range(j - 1, -1, -1):
            inv[i][j] = -sum(R[i][k] * inv[k][j] for k in range(i + 1, j + 1)) / R[i][i]
    return inv


def r_squared(X, y):
    beta, _ = lstsq(X, y)
    fit = [sum(a * b for a, b in zip(row, beta)) for row in X]
    my = mean(y)
    return 1 - sum((a - b) ** 2 for a, b in zip(y, fit)) / sum((a - my) ** 2 for a in y)


def design(cols):
    return [[c[i] for c in cols] + [1.0] for i in range(len(cols[0]))]


def betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return h


def betai(a, b, x):
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * betacf(a, b, x) / a
    return 1 - math.exp(lbt) * betacf(b, a, 1 - x) / b


def p_t(t, df):
    """Two-tailed p-value of Student's t."""
    return betai(df / 2, 0.5, df / (df + t * t))


def p_r(r, n):
    df = n - 2
    return p_t(r * math.sqrt(df / (1 - r * r)), df)


def p_f(f, d1, d2):
    return betai(d2 / 2, d1 / 2, d2 / (d2 + d1 * f))


def propagate(fn, xs, hs):
    """First-order bound on each output of fn(xs) when xs[k] is uncertain
    by ±hs[k]. Returns (outputs, tolerances)."""
    base = fn(xs)
    bound = [0.0] * len(base)
    for k, (x, h) in enumerate(zip(xs, hs)):
        if h == 0:
            continue
        step = max(abs(x) * 1e-7, 1e-7)
        p = xs[:]
        p[k] = x + step
        out = fn(p)
        for j in range(len(base)):
            bound[j] += abs((out[j] - base[j]) / step) * h
    return base, [SAFETY * b for b in bound]


# ---------------------------------------------------------------------------
# Population and integrity
# ---------------------------------------------------------------------------
MANIFEST_LINE = re.compile(r"^([0-9a-f]{64})  (\S(?:.*\S)?)$")
UPSTREAM_LINE = re.compile(r"^([0-9a-f]{64})  ([0-9a-f]{40})  (kodim\d{2}_gap_analysis\.json)$")


def expected_paths():
    p = {"baetzel_2026c_geometry_of_misalignment.pdf", "kodak_geometry_pdfs.py",
         f"{RECORDS}/geometry_suite_summary.json"}
    p |= {f"{RECORDS}/{i}_geometry.{e}" for i in IDS for e in ("json", "pdf")}
    return p  # 51 paths


def upstream_names():
    return {f"{i}_gap_analysis.json" for i in IDS}


def check_population(rec, up, rep):
    want = {Path(p).name for p in expected_paths() if p.startswith(RECORDS + "/")}
    for check, folder, names in (("population", rec, want), ("upstream_population", up, upstream_names())):
        if not folder.is_dir():
            rep.fail(check, f"folder not found: {folder}")
            continue
        have = {p.name for p in folder.iterdir()} - {".gitkeep"}
        for m in sorted(names - have):
            rep.fail(check, f"missing file: {m}")
        for u in sorted(have - names):
            rep.fail(check, f"unexpected file: {u}")
        if names == have:
            rep.ok(check)


def check_manifest(rec, manifest, rep):
    if not manifest.is_file():
        rep.fail("manifest", f"manifest not found: {manifest}")
        return
    entries, valid = {}, True
    for n, line in enumerate(manifest.read_text().splitlines(), 1):
        m = MANIFEST_LINE.match(line)
        if not m:
            rep.fail("manifest", f"line {n}: malformed entry {line!r}")
            valid = False
            continue
        digest, rel = m.groups()
        if rel in entries:
            rep.fail("manifest", f"line {n}: duplicate entry for {rel}")
            valid = False
            continue
        entries[rel] = digest
    want = expected_paths()
    for rel in sorted(want - set(entries)):
        rep.fail("manifest", f"missing entry: {rel}")
        valid = False
    for rel in sorted(set(entries) - want):
        rep.fail("manifest", f"unexpected entry: {rel}")
        valid = False
    if valid:
        rep.ok("manifest")
    for rel in sorted(want & set(entries)):
        path = rec / Path(rel).name if rel.startswith(RECORDS + "/") else REPO / rel
        if not path.is_file():
            rep.fail("integrity", f"missing historical file: {rel}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != entries[rel]:
            rep.fail("integrity", f"SHA-256 mismatch: {rel}")
        else:
            rep.ok("integrity")


def git_blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check_upstream(up, manifest, paper2, rep):
    if not manifest.is_file():
        rep.fail("upstream_manifest", f"upstream manifest not found: {manifest}")
        return
    header, entries, valid = {}, {}, True
    for n, line in enumerate(manifest.read_text().splitlines(), 1):
        if line.startswith("#"):
            m = re.match(r"^# (\w+): (.+)$", line)
            if m:
                header[m.group(1)] = m.group(2)
            continue
        m = UPSTREAM_LINE.match(line)
        if not m:
            rep.fail("upstream_manifest", f"line {n}: malformed entry {line!r}")
            valid = False
            continue
        sha, blob, name = m.groups()
        if name in entries:
            rep.fail("upstream_manifest", f"line {n}: duplicate entry for {name}")
            valid = False
            continue
        entries[name] = (sha, blob)
    if header.get("source") != UPSTREAM_SOURCE or header.get("commit") != UPSTREAM_COMMIT:
        rep.fail("upstream_manifest", f"header must name source {UPSTREAM_SOURCE} and commit {UPSTREAM_COMMIT}")
        valid = False
    want = upstream_names()
    for name in sorted(want - set(entries)):
        rep.fail("upstream_manifest", f"missing entry: {name}")
        valid = False
    for name in sorted(set(entries) - want):
        rep.fail("upstream_manifest", f"unexpected entry: {name}")
        valid = False
    if valid:
        rep.ok("upstream_manifest")
    for name in sorted(want & set(entries)):
        p = up / name
        if not p.is_file():
            rep.fail("upstream_integrity", f"missing upstream input: {name}")
            continue
        data = p.read_bytes()
        sha, blob = entries[name]
        if hashlib.sha256(data).hexdigest() != sha:
            rep.fail("upstream_integrity", f"SHA-256 mismatch: {name}")
        elif git_blob(data) != blob:
            rep.fail("upstream_integrity", f"Git blob mismatch: {name}")
        else:
            rep.ok("upstream_integrity")
        if paper2 is not None:
            q = paper2 / RECORDS / name
            rep.result("paper2_checkout", q.is_file() and q.read_bytes() == data,
                       f"{name} differs from the Paper II checkout at {paper2}")


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_upstream(i, d, rep):
    try:
        ok = d["image_id"] == i
        pca = d["pca_decomposition"]
        V = [[num(pca, "eigenvectors", k, c) for c in range(3)] for k in range(3)]
        lam = [num(pca, "eigenvalues", k) for k in range(3)]
        vexp = [num(pca, "variance_explained_pct", k) for k in range(3)]
        cond = num(pca, "condition_number")
        rgb = num(d, "rgb_pairwise_correlations", "avg_abs_r")
        res = num(d, "ycbcr_residual_correlations", "avg_abs_r")
        pairs = [num(d, "ycbcr_residual_correlations", p) for p in PAIRS]
        tier = d["dimensionality_tier"]
        if not isinstance(tier, str):
            raise ValueError("dimensionality_tier is not a string")
    except (KeyError, TypeError, ValueError, IndexError) as e:
        rep.fail("upstream_schema", f"{i}: {e}")
        return None
    if not rep.result("upstream_schema", ok, f"{i}: upstream image_id does not match"):
        return None
    norms_ok = all(abs(sum(x * x for x in v) - 1) <= 6 * H[6] + EPS for v in V)
    if not rep.result("upstream_schema", norms_ok and rgb > 0 and lam[0] > 0,
                      f"{i}: upstream eigenvectors not unit-norm or non-positive inputs"):
        return None
    return {"V": V, "lam": lam, "vexp": vexp, "cond": cond, "rgb": rgb, "res": res,
            "pairs": pairs, "tier": tier, "raw_vexp": pca["variance_explained_pct"],
            "raw_cond": pca["condition_number"]}


def load_record(i, d, rep):
    try:
        if set(d) != RECORD_KEYS:
            raise ValueError(f"keys {sorted(set(d) ^ RECORD_KEYS)} unexpected or missing")
        am = d["angular_misalignment"]
        if set(am) != set(ANGLE_KEYS) | {"total_degrees"}:
            raise ValueError("angular_misalignment keys differ")
        r = {
            "angles": [num(am, k) for k in ANGLE_KEYS],
            "total": num(am, "total_degrees"),
            "ew": num(d, "energy_weighted_angle"),
            "eff": num(d, "decorrelation_efficiency_pct"),
            "pred": num(d, "predicted_efficiency_3axis"),
            "resid": num(d, "residual_pp"),
            "cond": num(d, "condition_number"),
            "vexp": [num(d, "variance_explained_pct", k) for k in range(3)],
        }
        if len(d["variance_explained_pct"]) != 3:
            raise ValueError("variance_explained_pct must have three entries")
        for k in ("image_id", "title", "dimensionality_tier", "diagnostic_tier"):
            if not isinstance(d[k], str):
                raise ValueError(f"{k} is not a string")
    except (KeyError, TypeError, ValueError, IndexError) as e:
        rep.fail("schema", f"{i}: {e}")
        return None
    rep.result("identity", d["image_id"] == i and d["title"] == TITLES[i],
               f"{i}: image_id {d['image_id']!r} or title {d['title']!r} does not match")
    r.update({"tier": d["dimensionality_tier"], "diag": d["diagnostic_tier"],
              "raw_vexp": d["variance_explained_pct"], "raw_cond": d["condition_number"]})
    return r


# ---------------------------------------------------------------------------
# Reconstruction
# ---------------------------------------------------------------------------
def angle_block(u):
    """Angles, total and energy-weighted angle with propagated tolerances."""
    xs = [x for v in u["V"] for x in v] + u["lam"]
    hs = [H[6]] * 9 + [H[4]] * 3

    def fn(x):
        V = [x[0:3], x[3:6], x[6:9]]
        lam = x[9:12]
        a = [axis_angle(V[k], BT601_UNIT[k]) for k in range(3)]
        w = sum(lam)
        return a + [sum(a), sum(a[k] * lam[k] / w for k in range(3))]

    return propagate(fn, xs, hs)


def fit(angles, eff):
    """Historical three-angle least-squares fit and its by-products."""
    X = design([[a[k] for a in angles] for k in range(3)])
    beta, R = lstsq(X, eff)
    pred = [sum(x * b for x, b in zip(row, beta)) for row in X]
    resid = [e - p for e, p in zip(eff, pred)]
    my = mean(eff)
    sst = sum((e - my) ** 2 for e in eff)
    sse = sum(r * r for r in resid)
    r2 = 1 - sse / sst
    rr = pearson(eff, pred)
    return {"beta": beta, "R": R, "pred": pred, "resid": resid, "r2": r2, "R_mult": rr,
            "sse": sse, "sst": sst, "X": X}


def check_carried(i, r, u, rep):
    rep.result("carried_forward", r["tier"] == u["tier"],
               f"{i}: dimensionality tier {r['tier']!r} vs upstream {u['tier']!r}")
    rep.result("carried_forward", r["raw_cond"] == u["raw_cond"],
               f"{i}: condition number {r['raw_cond']} vs upstream {u['raw_cond']}")
    rep.result("carried_forward", r["raw_vexp"] == u["raw_vexp"],
               f"{i}: variance fractions {r['raw_vexp']} vs upstream {u['raw_vexp']}")


def reconstruct(recs, ups, suite, rep, stats):
    ok_ids = [i for i in IDS if i in recs and i in ups]
    blocks = {}
    for i in ok_ids:
        r, u = recs[i], ups[i]
        check_carried(i, r, u, rep)
        vals, tols = angle_block(u)
        blocks[i] = (vals, tols)
        names = list(ANGLE_KEYS) + ["total_degrees", "energy_weighted_angle"]
        stored = r["angles"] + [r["total"], r["ew"]]
        dps = [2, 2, 2, 2, 4]
        for k, (name, s, v, t, dp) in enumerate(zip(names, stored, vals, tols, dps)):
            tag = "angles" if k < 3 else ("total" if k == 3 else "energy_weighted")
            tol = t + H[dp]
            stats["angle_tol"] = max(stats.get("angle_tol", 0.0), t) if k < 3 else stats.get("angle_tol", 0.0)
            if rep.result(tag, within(s, v, tol), f"{i}: {name} stored {s} vs reconstructed {v:.6f} (tolerance {tol:.2e})"):
                stats["exact"] = stats.get("exact", 0) + (round(v, dp) == s)
                stats["values"] = stats.get("values", 0) + 1
        # efficiency, rounded to one decimal before fitting
        e = 100 * (u["rgb"] - u["res"]) / u["rgb"]
        et = SAFETY * 100 * (H[6] / u["rgb"] + u["res"] * H[6] / u["rgb"] ** 2)
        if rep.result("efficiency", within(r["eff"], e, et + H[1]),
                      f"{i}: efficiency stored {r['eff']} vs reconstructed {e:.5f}"):
            frac = abs((e * 10) % 1 - 0.5) / 10
            if frac <= et + EPS:
                rep.notes.append(f"{i}: efficiency {e:.5f} lies within its tolerance of a rounding boundary")
            stats["exact"] = stats.get("exact", 0) + (round(e, 1) == r["eff"])
            stats["values"] = stats.get("values", 0) + 1
    if len(ok_ids) != N:
        rep.fail("regression", f"not checked: reconstruction covered {len(ok_ids)} of 24 images")
        return None

    eff = [recs[i]["eff"] for i in IDS]          # stored 1-dp efficiencies: the fit's inputs
    angles = [blocks[i][0][:3] for i in IDS]      # unrounded reconstructed angles
    a_tol = [blocks[i][1][:3] for i in IDS]
    ew = [blocks[i][0][4] for i in IDS]
    ew_tol = [blocks[i][1][4] for i in IDS]
    flat = [a for row in angles for a in row]
    flat_tol = [t for row in a_tol for t in row]

    def fit_vector(x):
        ang = [x[3 * k:3 * k + 3] for k in range(N)]
        f = fit(ang, eff)
        cols = [[a[k] for a in ang] for k in range(3)]
        st = []
        for c in cols:
            st += [min(c), max(c), mean(c), sd(c)]
        return f["beta"] + [f["R_mult"], f["r2"]] + f["pred"] + f["resid"] + st

    out, tol = propagate(fit_vector, flat, flat_tol)
    f = fit(angles, eff)

    # Regression block in the suite summary
    try:
        reg = suite["regression"]
        coefs = [num(reg, "coefficients", k) for k in ("theta1", "theta2", "theta3")] + [num(reg, "intercept")]
        sR, sR2 = num(reg, "R"), num(reg, "R_squared")
    except (KeyError, TypeError, ValueError) as e:
        rep.fail("suite_summary", f"regression block: {e}")
        return None
    for k, name in enumerate(("theta1", "theta2", "theta3", "intercept")):
        rep.result("regression", within(coefs[k], out[k], tol[k] + H[REG_DP[name]]),
                   f"{name} stored {coefs[k]} vs reconstructed {out[k]:.8f} (tolerance {tol[k]:.2e})")
    rep.result("regression", within(sR, out[4], tol[4] + H[R_DP]), f"R stored {sR} vs reconstructed {out[4]:.6f}")
    rep.result("regression", within(sR2, out[4] ** 2, 2 * out[4] * tol[4] + H[R_DP]),
               f"R_squared stored {sR2} vs reconstructed {out[4] ** 2:.6f}")
    for k, i in enumerate(IDS):
        for tag, key, j in (("fitted", "pred", 6 + k), ("fitted", "resid", 30 + k)):
            s = recs[i][key]
            rep.result(tag, within(s, out[j], tol[j] + H[2]),
                       f"{i}: {key} stored {s} vs reconstructed {out[j]:.4f}")
    # Angular summary statistics
    try:
        ars = suite["angular_range_statistics"]
        for a, sk in enumerate(STAT_KEYS):
            for b, stat in enumerate(("min", "max", "mean", "std")):
                s = num(ars, sk, stat)
                j = 54 + 4 * a + b
                rep.result("angular_statistics", within(s, out[j], tol[j] + H[2]),
                           f"{sk}.{stat} stored {s} vs reconstructed {out[j]:.4f}")
    except (KeyError, TypeError, ValueError) as e:
        rep.fail("suite_summary", f"angular_range_statistics: {e}")
    # Energy-weighted R²
    ewv, ewt = propagate(lambda x: [pearson(x, eff) ** 2], ew, ew_tol)
    try:
        s = num(suite, "energy_weighted_R_squared")
        rep.result("energy_weighted_r2", within(s, ewv[0], ewt[0] + H[4]),
                   f"energy_weighted_R_squared stored {s} vs reconstructed {ewv[0]:.6f}")
    except (KeyError, TypeError, ValueError) as e:
        rep.fail("suite_summary", f"energy_weighted_R_squared: {e}")
    # Diagnostic tiers: 9th and 17th smallest stored efficiencies, inclusive lower bounds
    srt = sorted(eff)
    t1, t2 = srt[N // 3], srt[2 * N // 3]
    try:
        st1, st2 = num(suite, "diagnostic_tiers", "t1"), num(suite, "diagnostic_tiers", "t2")
        rep.result("tiers", st1 == round(t1, 1) and st2 == round(t2, 1),
                   f"diagnostic thresholds stored {st1}, {st2} vs {t1}, {t2}")
    except (KeyError, TypeError, ValueError) as e:
        rep.fail("suite_summary", f"diagnostic_tiers: {e}")
    for i in IDS:
        e = recs[i]["eff"]
        lab = "Aligned" if e >= t2 else ("Moderate" if e >= t1 else "Critical")
        rep.result("tiers", recs[i]["diag"] == lab, f"{i}: diagnostic tier {recs[i]['diag']!r} vs {lab!r}")
    try:
        rep.result("suite_summary", suite["n_images"] == N and
                   suite["suite"] == "Kodak Lossless True Color Image Suite (PCD0992)",
                   "suite name or n_images differs")
    except KeyError as e:
        rep.fail("suite_summary", f"missing key {e}")
    stats["fit_tol"] = max(tol[:4])
    stats["fit_exact"] = sum(round(out[k], REG_DP[n]) == coefs[k]
                             for k, n in enumerate(("theta1", "theta2", "theta3", "intercept"))) + \
        (round(out[4], R_DP) == sR) + (round(out[4] ** 2, R_DP) == sR2)
    stats["fitted_exact"] = sum(round(out[6 + k], 2) == recs[i]["pred"] and round(out[30 + k], 2) == recs[i]["resid"]
                                for k, i in enumerate(IDS))
    return {"angles": angles, "eff": eff, "ew": ew, "fit": f, "t1": t1, "t2": t2}


# ---------------------------------------------------------------------------
# Derived statistics for the documentation
# ---------------------------------------------------------------------------
def derived(base, recs, ups):
    A, eff, ew, f = base["angles"], base["eff"], base["ew"], base["fit"]
    cols = [[a[k] for a in A] for k in range(3)]
    n, p = N, 3
    r2 = f["r2"]
    df = n - p - 1
    F = (r2 / p) / ((1 - r2) / df)
    Rinv = upper_inverse(f["R"])
    s2 = f["sse"] / df
    se = [math.sqrt(s2 * sum(Rinv[i][k] ** 2 for k in range(len(Rinv)))) for i in range(len(Rinv))]
    tvals = [b / s for b, s in zip(f["beta"], se)]
    vif = []
    for k in range(3):
        others = [cols[j] for j in range(3) if j != k]
        vif.append(1 / (1 - r_squared(design(others), cols[k])))
    loo = []
    for k in range(n):
        Xk = [row for j, row in enumerate(f["X"]) if j != k]
        yk = [e for j, e in enumerate(eff) if j != k]
        b, _ = lstsq(Xk, yk)
        loo.append(eff[k] - sum(x * bb for x, bb in zip(f["X"][k], b)))
    resid_cols = [[abs(ups[i]["pairs"][j]) for i in IDS] for j in range(3)]
    rmat = [[pearson(cols[a], resid_cols[b]) for b in range(3)] for a in range(3)]
    pmat = [[p_r(r, n) for r in row] for row in rmat]
    flat_p = [x for row in pmat for x in row]
    rounded = [[round(a, 2) for a in row] for row in A]
    vexp = [ups[i]["vexp"] for i in IDS]
    minor = [v[1] + v[2] for v in vexp]
    pc1 = [v[0] for v in vexp]
    bt = [[math.degrees(math.acos(sum(x * y for x, y in zip(BT601_UNIT[a], BT601_UNIT[b]))))
           for b in range(3)] for a in range(3)]
    total_diff = [i for i in IDS
                  if round(sum(recs[i]["angles"]), 2) != recs[i]["total"]]
    d = {
        "r2": r2, "R": f["R_mult"], "adj_r2": 1 - (1 - r2) * (n - 1) / df, "F": F, "F_p": p_f(F, p, df),
        "df": df, "beta": f["beta"], "se": se, "t": tvals, "t_p": [p_t(t, df) for t in tvals],
        "vif": vif, "rmse": math.sqrt(f["sse"] / n), "loo_rmse": math.sqrt(mean([e * e for e in loo])),
        "press_r2": 1 - sum(e * e for e in loo) / f["sst"],
        "r23": pearson(cols[1], cols[2]),
        "r2_rounded": r_squared(design([[a[k] for a in rounded] for k in range(3)]), eff),
        "biv": [pearson(c, eff) for c in cols], "biv_ew": pearson(ew, eff),
        "biv_p": [p_r(pearson(c, eff), n) for c in cols], "biv_ew_p": p_r(pearson(ew, eff), n),
        "r_ew_t1": pearson(ew, cols[0]),
        "ew_minus_t1": (min(e - a for e, a in zip(ew, cols[0])), max(e - a for e, a in zip(ew, cols[0]))),
        "r2_t2t3": r_squared(design([cols[1], cols[2]]), eff),
        "r2_t1t2": r_squared(design([cols[0], cols[1]]), eff),
        "r2_t1t3": r_squared(design([cols[0], cols[2]]), eff),
        "r2_t1mean": r_squared(design([cols[0], [(a + b) / 2 for a, b in zip(cols[1], cols[2])]]), eff),
        "rmat": rmat, "pmat": pmat,
        "nominal": sum(x < ALPHA for x in flat_p),
        "bonferroni": sum(x < ALPHA / 9 for x in flat_p),
        "crit_r": None,
        "pc_mean": [mean([v[k] for v in vexp]) for k in range(3)],
        "minor_mean": mean(minor), "minor_min": min(minor), "minor_max": max(minor),
        "minor_lt5": [i for i, m in zip(IDS, minor) if m < 5],
        "pc1_gt95": sum(x > 95 for x in pc1), "pc1_min": min(pc1), "pc1_max": max(pc1),
        "pc1_85_98": sum(85 <= x <= 98 for x in pc1),
        "ranges": [max(c) - min(c) for c in cols], "sds": [sd(c) for c in cols],
        "eff_min": min(eff), "eff_max": max(eff), "eff_ratio": max(eff) / min(eff),
        "bt_angles": (bt[0][1], bt[0][2], bt[1][2]),
        "total_diff": total_diff,
        "tiers": {lab: [i for i in IDS if recs[i]["diag"] == lab] for lab in ("Critical", "Moderate", "Aligned")},
        "t1": base["t1"], "t2": base["t2"],
    }
    # Critical |r| for p = 0.05, df = 22, by bisection
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if p_r(mid, n) > ALPHA else (lo, mid)
    d["crit_r"] = hi
    return d


# ---------------------------------------------------------------------------
# Documentation tables
# ---------------------------------------------------------------------------
NUMBER = re.compile(r"[−-]?\d[\d,]*(?:\.\d+)?")
KODIM = re.compile(r"kodim\d{2}")


def md_table(text, *tokens):
    lines = text.splitlines()
    for n, line in enumerate(lines):
        if line.startswith("|") and all(t in line for t in tokens):
            rows = []
            for row in lines[n + 1:]:
                if not row.startswith("|"):
                    break
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", row.strip())[1:-1]]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                rows.append(cells)
            return rows
    return None


def numbers(cell):
    cell = re.sub(r"kodim\d{2}|θ[₁₂₃]|PC\d|F\(\d+,\s*\d+\)|R²", " ", cell.replace("**", ""))
    out = []
    for tok in NUMBER.findall(cell):
        tok = tok.replace(",", "").replace("−", "-")
        out.append((float(tok), len(tok.split(".")[1]) if "." in tok else 0))
    return out


def check_docs(d, readme, corrections, rep):
    def nums_match(where, cell, values):
        got = numbers(cell)
        ok = len(got) == len(values) and all(abs(g - v) <= H[dp] + EPS for (g, dp), v in zip(got, values))
        rep.result("docs", ok, f"{where}: documentation {cell!r} vs records {[round(v, 8) for v in values]}")

    def label_table(name, text, header, expected):
        rows = md_table(text, *header)
        if rows is None:
            rep.fail("docs", f"{name} table {header} not found")
            return {}
        seen = {c[0]: c[1:] for c in rows if len(c) >= 2}
        rep.result("docs", sorted(seen) == sorted(expected),
                   f"{name} rows {sorted(seen)} vs expected {sorted(expected)}")
        for label, values in expected.items():
            if label in seen:
                nums_match(f"{name} '{label}'", " ".join(seen[label]), values)
        return seen

    ranges = [(min(a), max(a)) for a in ([x[k] for x in d["_angles"]] for k in range(3))]

    # README Key Findings
    label_table("README Key Findings", readme, ("Metric", "Value"), {
        "Three-angle model R²": [d["r2"]],
        "Adjusted R²": [d["adj_r2"]],
        "Overall F-test": [d["F"], d["F_p"]],
        "Energy-weighted model R²": [d["biv_ew"] ** 2],
        "θ₁ (PC1↔Y) range": [ranges[0][0], ranges[0][1], d["ranges"][0]],
        "θ₂ (PC2↔Cb) range": [ranges[1][0], ranges[1][1], d["ranges"][1]],
        "θ₃ (PC3↔Cr) range": [ranges[2][0], ranges[2][1], d["ranges"][2]],
        "θ₂–θ₃ correlation": [d["r23"]],
    })

    # CORRECTIONS.md: regression diagnostics
    label_table("CORRECTIONS.md diagnostics", corrections, ("Diagnostic", "Archived records"), {
        "R² (historical fit)": [d["r2"]],
        "Multiple R": [d["R"]],
        "Adjusted R²": [d["adj_r2"]],
        "Overall F-test": [d["F"], d["F_p"]],
        "In-sample RMSE": [d["rmse"]],
        "Leave-one-out RMSE": [d["loo_rmse"]],
        "Leave-one-out (PRESS) R²": [d["press_r2"]],
        "Variance inflation factors": d["vif"],
        "θ₂–θ₃ correlation": [d["r23"]],
        "R² refit from the 2-dp archived angles": [d["r2_rounded"]],
    })

    # CORRECTIONS.md: coefficients
    rows = md_table(corrections, "Term", "Coefficient", "Standard error")
    if rows is None:
        rep.fail("docs", "CORRECTIONS.md coefficient table not found")
    else:
        order = ["θ₁", "θ₂", "θ₃", "Intercept"]
        got = [c[0] for c in rows]
        rep.result("docs", got == order, f"CORRECTIONS.md coefficient rows {got} vs {order}")
        for k, c in enumerate(rows[:4]):
            nums_match(f"CORRECTIONS.md coefficient {c[0]}", " ".join(c[1:]),
                       [d["beta"][k], d["se"][k], d["t"][k], d["t_p"][k]])

    # CORRECTIONS.md: residual-correlation matrix
    rows = md_table(corrections, "Angle", "Y–Cb", "Y–Cr", "Cb–Cr", "r (p)")
    if rows is None:
        rep.fail("docs", "CORRECTIONS.md residual-correlation table not found")
    else:
        rep.result("docs", len(rows) == 3, f"CORRECTIONS.md residual-correlation rows: {len(rows)}")
        for a, c in enumerate(rows[:3]):
            vals = []
            for b in range(3):
                vals += [d["rmat"][a][b], d["pmat"][a][b]]
            nums_match(f"CORRECTIONS.md residual correlations row {a + 1}", " ".join(c[1:]), vals)

    # CORRECTIONS.md: significance
    label_table("CORRECTIONS.md significance", corrections, ("Significance", "Archived records"), {
        "Critical \\|r\\|, p < 0.05 two-tailed, df = 22": [d["crit_r"]],
        "Nominally significant (p < 0.05)": [d["nominal"], 9],
        "Significant after Bonferroni adjustment (p < 0.05/9)": [d["bonferroni"], 9],
    })

    # CORRECTIONS.md: variance fractions
    seen = label_table("CORRECTIONS.md variance", corrections, ("Variance fraction", "Archived records"), {
        "Mean PC1 / PC2 / PC3": d["pc_mean"],
        "Mean PC2 + PC3": [d["minor_mean"]],
        "PC2 + PC3 range": [d["minor_min"], d["minor_max"]],
        "PC2 + PC3 below 5%": [len(d["minor_lt5"]), 24],
        "PC1 above 95%": [d["pc1_gt95"], 24],
        "PC1 range": [d["pc1_min"], d["pc1_max"]],
        "PC1 within 85–98%": [d["pc1_85_98"], 24],
    })
    if "PC2 + PC3 below 5%" in seen:
        cell = " ".join(seen["PC2 + PC3 below 5%"])
        rep.result("docs", KODIM.findall(cell) == d["minor_lt5"],
                   f"CORRECTIONS.md PC2 + PC3 < 5% images {KODIM.findall(cell)} vs {d['minor_lt5']}")

    # CORRECTIONS.md: statistics supporting the errata
    label_table("CORRECTIONS.md errata statistics", corrections, ("Statistic", "Archived records"), {
        "Directed-vector angles between normalized BT.601-derived rows (Y–Cb, Y–Cr, Cb–Cr)": list(d["bt_angles"]),
        "Acute axis angles between the same rows (Y–Cb, Y–Cr, Cb–Cr)": [min(a, 180 - a) for a in d["bt_angles"]],
        "Bivariate r with efficiency: θ₁, θ₂, θ₃": d["biv"],
        "Bivariate p with efficiency: θ₁, θ₂, θ₃": d["biv_p"],
        "Energy-weighted angle vs efficiency": [d["biv_ew"], d["biv_ew_p"]],
        "Energy-weighted angle vs θ₁": [d["r_ew_t1"]],
        "Energy-weighted angle minus θ₁": list(d["ew_minus_t1"]),
        "R², θ₂ and θ₃ without θ₁": [d["r2_t2t3"]],
        "R², θ₁ with θ₂, θ₃ or their mean": [d["r2_t1t2"], d["r2_t1t3"], d["r2_t1mean"]],
        "Efficiency range and ratio": [d["eff_min"], d["eff_max"], d["eff_ratio"]],
    })

    # CORRECTIONS.md: diagnostic tiers
    rows = md_table(corrections, "Diagnostic tier", "Efficiency", "Images")
    if rows is None:
        rep.fail("docs", "CORRECTIONS.md diagnostic-tier table not found")
    else:
        got = {c[0]: c for c in rows if len(c) == 3}
        rep.result("docs", sorted(got) == ["Aligned", "Critical", "Moderate"],
                   f"CORRECTIONS.md tier rows {sorted(got)}")
        bounds = {"Critical": [d["t1"]], "Moderate": [d["t1"], d["t2"]], "Aligned": [d["t2"]]}
        for lab, c in got.items():
            if lab in bounds:
                nums_match(f"CORRECTIONS.md tier {lab} bounds", c[1], bounds[lab])
                rep.result("docs", KODIM.findall(c[2]) == d["tiers"][lab],
                           f"CORRECTIONS.md tier {lab} images {KODIM.findall(c[2])} vs {d['tiers'][lab]}")

    # CORRECTIONS.md: Table 1 total convention
    rows = md_table(corrections, "Image", "Sum of rounded angles", "Archived total")
    if rows is None:
        rep.fail("docs", "CORRECTIONS.md total-convention table not found")
    else:
        got = [c[0] for c in rows]
        rep.result("docs", got == d["total_diff"], f"CORRECTIONS.md total-convention images {got} vs {d['total_diff']}")
        for c in rows:
            if c[0] in d["_recs"]:
                r = d["_recs"][c[0]]
                nums_match(f"CORRECTIONS.md total {c[0]}", " ".join(c[1:]), [sum(r["angles"]), r["total"]])


# ---------------------------------------------------------------------------
def prepare_output(out, protected):
    out = out.resolve()
    for p in protected:
        if out == p or p in out.parents:
            sys.exit(f"ERROR: output folder must be outside {p}")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        sys.exit(f"ERROR: output folder {out} exists and is not empty; choose a new folder")
    out.mkdir(parents=True, exist_ok=True)
    return out


def read_json(p, rep):
    try:
        return json.loads(p.read_text())
    except Exception as e:  # noqa: BLE001
        rep.fail("parse", f"{p.name}: {e}")
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--records", default=str(REPO / RECORDS))
    ap.add_argument("--upstream", default=str(REPO / UPSTREAM))
    ap.add_argument("--manifest", default=str(REPO / "scripts" / "historical_manifest.sha256"))
    ap.add_argument("--upstream-manifest", default=str(REPO / UPSTREAM_MANIFEST))
    ap.add_argument("--paper2-repo", default=None,
                    help="optional local Paper II checkout at commit 3e6354a for a byte comparison")
    ap.add_argument("--docs", default=str(REPO), help="folder containing README.md and CORRECTIONS.md")
    ap.add_argument("--output", default=None,
                    help="new or empty folder for the report (default: verification_output/run-<UTC timestamp>)")
    a = ap.parse_args()
    rec, up = Path(a.records).resolve(), Path(a.upstream).resolve()
    if not rec.is_dir():
        sys.exit(f"ERROR: record folder not found: {rec}")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out_dir = prepare_output(Path(a.output) if a.output else REPO / "verification_output" / f"run-{stamp}",
                             [rec, up])

    rep = Report()
    check_population(rec, up, rep)
    check_manifest(rec, Path(a.manifest), rep)
    check_upstream(up, Path(a.upstream_manifest), Path(a.paper2_repo).resolve() if a.paper2_repo else None, rep)

    recs, ups = {}, {}
    for i in IDS:
        p = rec / f"{i}_geometry.json"
        if p.is_file():
            d = read_json(p, rep)
            if d is not None:
                r = load_record(i, d, rep)
                if r is not None:
                    recs[i] = r
        q = up / f"{i}_gap_analysis.json"
        if q.is_file():
            d = read_json(q, rep)
            if d is not None:
                u = load_upstream(i, d, rep)
                if u is not None:
                    ups[i] = u
    suite = None
    sp = rec / "geometry_suite_summary.json"
    if sp.is_file():
        suite = read_json(sp, rep)
    if suite is None:
        rep.fail("suite_summary", "geometry_suite_summary.json unavailable")

    stats, d = {}, None
    base = reconstruct(recs, ups, suite, rep, stats) if suite is not None else None
    if base is not None:
        d = derived(base, recs, ups)
        d["_angles"], d["_recs"] = base["angles"], recs
    docs = {}
    for name in ("README.md", "CORRECTIONS.md"):
        p = Path(a.docs) / name
        if p.is_file():
            docs[name] = p.read_text(encoding="utf-8")
        else:
            rep.fail("docs", f"{name} not found")
    if d is None:
        rep.fail("docs", "documentation not checked: reconstruction incomplete")
    elif len(docs) == 2:
        check_docs(d, docs["README.md"], docs["CORRECTIONS.md"], rep)

    if "values" in stats:
        rep.notes.append(f"{stats['exact']} of {stats['values']} archived per-image values equal the "
                         f"reconstruction rounded to their stored precision")
    if "angle_tol" in stats:
        rep.notes.append(f"largest propagated angle tolerance from 6-dp eigenvectors: {stats['angle_tol']:.2e}°")
    if "fit_tol" in stats:
        rep.notes.append(f"{stats['fit_exact']} of 6 regression values (three coefficients, intercept, R, R²) equal "
                         f"the reconstruction rounded to their stored precision; largest propagated coefficient "
                         f"tolerance {stats['fit_tol']:.2e} (enlarged by θ₂–θ₃ collinearity)")
        rep.notes.append(f"{stats['fitted_exact']} of 24 images: fitted value and residual both equal the "
                         f"reconstruction rounded to 2 dp")
    status = "PASS" if not rep.failures else "FAIL"
    lines = [
        "Paper III archived-record verification",
        f"Status: {status}",
        "Scope: archived numerical records, upstream inputs and historical file integrity. "
        "Not a pixel-level reproduction.",
        f"Records parsed: {len(recs)} of 24 per-image JSONs; {len(ups)} of 24 upstream inputs; "
        f"suite summary {'parsed' if suite is not None else 'unavailable'}",
        "",
        "Checks passed:", *[f"  {k}: {v}" for k, v in sorted(rep.counts.items())],
        "",
        "Notes:", *([f"  {n}" for n in rep.notes] or ["  none"]),
        "",
        f"Failures ({len(rep.failures)}):", *([f"  {f}" for f in rep.failures] or ["  none"]),
    ]
    text = "\n".join(lines) + "\n"
    derived_out = None
    if d is not None:
        derived_out = {k: v for k, v in d.items() if not k.startswith("_")}
    (out_dir / "report.txt").write_text(text)
    (out_dir / "report.json").write_text(json.dumps({
        "status": status, "checks_passed": rep.counts, "notes": rep.notes, "failures": rep.failures,
        "records_parsed": len(recs), "upstream_parsed": len(ups), "derived": derived_out},
        indent=2, ensure_ascii=False) + "\n")
    print(text, end="")
    print(f"Report written to {out_dir}")
    sys.exit(0 if status == "PASS" else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Failure-case tests for scripts/verify_records.py.

Each case copies the repository to a temporary folder, applies one
deliberate defect and requires the verifier to exit with status 1 and
report the expected check. The canonical case must pass. The
repository's own files are never modified.

Usage: python3 scripts/test_verify_records.py
"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REC = "PDF and JSON"
UP = "upstream/paper2-3e6354a"
UP_MANIFEST = "upstream/paper2-3e6354a.sha256"
COPY = [REC, "upstream", "scripts", "baetzel_2026c_geometry_of_misalignment.pdf",
        "kodak_geometry_pdfs.py", "README.md", "CORRECTIONS.md"]
MANIFEST = "scripts/historical_manifest.sha256"


def edit_json(rel, fn):
    def apply(root):
        p = root / rel
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d, indent=2))
    return apply


def rec(image, fn):
    return edit_json(f"{REC}/{image}_geometry.json", fn)


def suite(fn):
    return edit_json(f"{REC}/geometry_suite_summary.json", fn)


def upstream_rehashed(image, fn):
    """Edit an upstream input and update its manifest entry, so that only
    the numerical reconstruction can detect the change."""
    name = f"{image}_gap_analysis.json"

    def apply(root):
        edit_json(f"{UP}/{name}", fn)(root)
        data = (root / UP / name).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        m = root / UP_MANIFEST
        lines = [f"{sha}  {blob}  {name}" if l.endswith("  " + name) else l
                 for l in m.read_text().splitlines()]
        m.write_text("\n".join(lines) + "\n")
    return apply


def set_path(path, value):
    def fn(d):
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = value
    return fn


def edit_text(rel, old, new):
    def apply(root):
        p = root / rel
        text = p.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"test fixture not found once in {rel}: {old!r}"
        p.write_text(text.replace(old, new), encoding="utf-8")
    return apply


def lines_of(rel, fn):
    def apply(root):
        p = root / rel
        p.write_text("\n".join(fn(p.read_text().splitlines())) + "\n")
    return apply


def flip_byte(rel):
    def apply(root):
        p = root / rel
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 0x01
        p.write_bytes(bytes(b))
    return apply


def nudge_eigenvector(d):
    """Rotate PC2 by 0.01 rad toward PC3 (unit norm preserved), so only the
    angle reconstruction can detect the change."""
    import math
    V = d["pca_decomposition"]["eigenvectors"]
    c, s = math.cos(0.01), math.sin(0.01)
    V[1] = [round(c * a + s * b, 6) for a, b in zip(V[1], V[2])]


CASES = [
    # Population and integrity
    ("missing per-image JSON", lambda r: (r / REC / "kodim07_geometry.json").unlink(), "[population]"),
    ("missing per-image PDF", lambda r: (r / REC / "kodim11_geometry.pdf").unlink(), "[population]"),
    ("unexpected record file", lambda r: (r / REC / "kodim25_geometry.json").write_text("{}"), "[population]"),
    ("modified per-image PDF", flip_byte(f"{REC}/kodim05_geometry.pdf"), "[integrity]"),
    ("modified per-image JSON", flip_byte(f"{REC}/kodim06_geometry.json"), "[integrity]"),
    ("modified manuscript", flip_byte("baetzel_2026c_geometry_of_misalignment.pdf"), "[integrity]"),
    ("modified generator", flip_byte("kodak_geometry_pdfs.py"), "[integrity]"),
    ("manifest entry missing", lines_of(MANIFEST, lambda l: l[:-1]), "[manifest]"),
    ("manifest entry duplicated", lines_of(MANIFEST, lambda l: l + [l[0]]), "[manifest]"),
    ("manifest entry unexpected", lines_of(MANIFEST, lambda l: l + ["0" * 64 + "  PDF and JSON/extra.json"]), "[manifest]"),
    ("manifest entry malformed", lines_of(MANIFEST, lambda l: [l[0].replace("  ", " ", 1)] + l[1:]), "[manifest]"),
    ("malformed JSON", lambda r: (r / REC / "kodim09_geometry.json").write_text("{not json"), "[parse]"),
    # Upstream inputs
    ("upstream input missing", lambda r: (r / UP / "kodim03_gap_analysis.json").unlink(), "[upstream_population]"),
    ("upstream unexpected file", lambda r: (r / UP / "notes.txt").write_text("x"), "[upstream_population]"),
    ("upstream byte changed", flip_byte(f"{UP}/kodim12_gap_analysis.json"), "[upstream_integrity]"),
    ("upstream manifest commit altered", edit_text(UP_MANIFEST, "# commit: 3e6354afe2f1", "# commit: 43b76ed00000"), "[upstream_manifest]"),
    ("upstream manifest entry missing", lines_of(UP_MANIFEST, lambda l: l[:-1]), "[upstream_manifest]"),
    ("upstream manifest entry malformed", lines_of(UP_MANIFEST, lambda l: l[:5] + [l[5][:-2]] + l[6:]), "[upstream_manifest]"),
    ("upstream eigenvector changed, hashes updated", upstream_rehashed("kodim10", nudge_eigenvector), "[angles]"),
    ("upstream Avg |r| changed, hashes updated",
     upstream_rehashed("kodim15", set_path(["ycbcr_residual_correlations", "avg_abs_r"], 0.30)), "[efficiency]"),
    ("upstream tier changed, hashes updated",
     upstream_rehashed("kodim19", set_path(["dimensionality_tier"], "Weakly one-dimensional")), "[carried_forward]"),
    # Per-image records
    ("image_id mismatch", rec("kodim04", set_path(["image_id"], "kodim40")), "[identity]"),
    ("duplicate image_id", rec("kodim05", set_path(["image_id"], "kodim04")), "[identity]"),
    ("title altered", rec("kodim08", set_path(["title"], "market")), "[identity]"),
    ("non-finite value", rec("kodim13", set_path(["energy_weighted_angle"], float("nan"))), "[schema]"),
    ("non-numeric value", rec("kodim14", set_path(["residual_pp"], "1.2")), "[schema]"),
    ("missing field", rec("kodim16", lambda d: d["angular_misalignment"].pop("theta_3_PC3_Cr")), "[schema]"),
    ("unexpected field", rec("kodim17", set_path(["note"], "x")), "[schema]"),
    ("angle altered by 0.01°", rec("kodim18", set_path(["angular_misalignment", "theta_2_PC2_Cb"], 40.33)), "[angles]"),
    ("total altered", rec("kodim20", set_path(["angular_misalignment", "total_degrees"], 78.37)), "[total]"),
    ("energy-weighted angle altered", rec("kodim21", lambda d: d.__setitem__("energy_weighted_angle", round(d["energy_weighted_angle"] + 0.001, 4))), "[energy_weighted]"),
    ("efficiency altered", rec("kodim22", set_path(["decorrelation_efficiency_pct"], 82.4)), "[efficiency]"),
    ("fitted value altered", rec("kodim23", lambda d: d.__setitem__("predicted_efficiency_3axis", round(d["predicted_efficiency_3axis"] + 0.02, 2))), "[fitted]"),
    ("residual altered", rec("kodim24", lambda d: d.__setitem__("residual_pp", round(d["residual_pp"] - 0.02, 2))), "[fitted]"),
    ("diagnostic tier altered", rec("kodim01", set_path(["diagnostic_tier"], "Critical")), "[tiers]"),
    ("condition number altered", rec("kodim02", set_path(["condition_number"], 165.4)), "[carried_forward]"),
    ("variance fraction altered", rec("kodim03", lambda d: d["variance_explained_pct"].__setitem__(1, 29.2)), "[carried_forward]"),
    ("dimensionality tier altered", rec("kodim02", set_path(["dimensionality_tier"], "Two-dimensional")), "[carried_forward]"),
    # Suite summary
    ("coefficient altered", suite(set_path(["regression", "coefficients", "theta2"], -15.75)), "[regression]"),
    ("θ₁ coefficient stored at reduced precision (1.09)",
     suite(set_path(["regression", "coefficients", "theta1"], 1.09)), "[regression]"),
    ("multiple R stored at reduced precision (0.76)", suite(set_path(["regression", "R"], 0.76)), "[regression]"),
    ("intercept altered", suite(set_path(["regression", "intercept"], 74.9)), "[regression]"),
    ("R² altered", suite(set_path(["regression", "R_squared"], 0.5778)), "[regression]"),
    ("angular statistic altered", suite(set_path(["angular_range_statistics", "PC2_Cb", "std"], 15.7)), "[angular_statistics]"),
    ("energy-weighted R² altered", suite(set_path(["energy_weighted_R_squared"], 0.0085)), "[energy_weighted_r2]"),
    ("tier threshold altered", suite(set_path(["diagnostic_tiers", "t2"], 61.6)), "[tiers]"),
    ("n_images altered", suite(set_path(["n_images"], 23)), "[suite_summary]"),
    # Documentation
    ("README R²", edit_text("README.md", "| Three-angle model R² | 0.576 |", "| Three-angle model R² | 0.578 |"), "[docs]"),
    ("README range", edit_text("README.md", "23.89° – 79.75° (55.86°)", "23.89° – 79.75° (54.86°)"), "[docs]"),
    ("README row missing", edit_text("README.md", "| Adjusted R² | 0.513 |\n", ""), "[docs]"),
    ("CORRECTIONS VIF", edit_text("CORRECTIONS.md", "θ₂ 949.03", "θ₂ 94.90"), "[docs]"),
    ("CORRECTIONS coefficient p", edit_text("CORRECTIONS.md", "| 1.20 | 0.243 |", "| 1.20 | 0.024 |"), "[docs]"),
    ("CORRECTIONS residual p", edit_text("CORRECTIONS.md", "−0.5396 (0.0065)", "−0.5396 (0.0056)"), "[docs]"),
    ("CORRECTIONS Bonferroni count", edit_text("CORRECTIONS.md", "| 0 of 9 |", "| 1 of 9 |"), "[docs]"),
    ("CORRECTIONS variance list", edit_text("CORRECTIONS.md", "kodim17, kodim20, kodim24)", "kodim17, kodim20, kodim23)"), "[docs]"),
    ("CORRECTIONS tier membership", edit_text("CORRECTIONS.md", "kodim18, kodim19 |", "kodim18, kodim21 |"), "[docs]"),
    ("CORRECTIONS total convention", edit_text("CORRECTIONS.md", "| kodim22 | 110.80° | 110.79° |\n", ""), "[docs]"),
    ("CORRECTIONS two-predictor R²", edit_text("CORRECTIONS.md", "| 0.300, 0.288, 0.294 |", "| 0.576, 0.288, 0.294 |"), "[docs]"),
    ("CORRECTIONS acute axis angle", edit_text("CORRECTIONS.md", "| 63.2°, 76.1°, 88.1° |", "| 63.2°, 76.1°, 91.9° |"), "[docs]"),
    ("CORRECTIONS.md missing", lambda r: (r / "CORRECTIONS.md").unlink(), "[docs]"),
]


def run(root, args):
    return subprocess.run([sys.executable, str(root / "scripts" / "verify_records.py"), *args],
                          capture_output=True, text=True)


def fresh_copy(tmp):
    root = Path(tempfile.mkdtemp(dir=tmp))
    for c in COPY:
        src = REPO / c
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, root / c)
    return root


def main():
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        root = fresh_copy(tmp)
        p = run(root, ["--output", str(tmp / "out-canonical")])
        results.append(("canonical files pass", p.returncode == 0 and "Status: PASS" in p.stdout))

        for n, (name, mutate, tag) in enumerate(CASES):
            root = fresh_copy(tmp)
            mutate(root)
            p = run(root, ["--output", str(tmp / f"out-{n}")])
            ok = p.returncode == 1 and tag in p.stdout
            results.append((name, ok))
            if not ok:
                print(f"--- {name}: expected {tag}\n{p.stdout[-1500:]}{p.stderr[-800:]}")

        # A failed check must not also be counted as passed.
        root = fresh_copy(tmp)
        rec("kodim18", set_path(["angular_misalignment", "theta_2_PC2_Cb"], 40.33))(root)
        out = tmp / "out-counts"
        run(root, ["--output", str(out)])
        rj = json.loads((out / "report.json").read_text())
        results.append(("failed check not counted as passed",
                        rj["checks_passed"].get("angles") == 71
                        and any(f.startswith("[angles] kodim18") for f in rj["failures"])))

        root = fresh_copy(tmp)
        used = tmp / "out-reused"
        used.mkdir()
        (used / "report.txt").write_text("earlier run\n")
        p = run(root, ["--output", str(used)])
        results.append(("reused output folder refused",
                        p.returncode == 1 and (used / "report.txt").read_text() == "earlier run\n"))

        p = run(root, ["--output", str(root / REC / "out")])
        results.append(("output folder inside record folder refused",
                        p.returncode == 1 and not (root / REC / "out").exists()))

        p = run(root, ["--output", str(root / UP / "out")])
        results.append(("output folder inside upstream folder refused",
                        p.returncode == 1 and not (root / UP / "out").exists()))

    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    failed = sum(not ok for _, ok in results)
    print(f"\n{len(results) - failed} of {len(results)} cases behaved as intended")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

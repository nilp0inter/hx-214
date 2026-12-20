"""Static and motion interference regression gate for the HX-214 assembly."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import dock_stock
import keyboard_stock
import pivot_stock
import slide_stock
from fabrication import FAB
from solidcraft import OUT, ROOT

BASELINE_PATH = ROOT / "interference_baseline.json"
STOWED_DESIGN = ROOT / "assembly_main.sc"
DEPLOYED_DESIGN = OUT / "deployed.sc"

# Structural and mechanism solid bodies (excludes high-facet UHK keycaps and
# lofted upper shell halves, which are checked separately when needed).
MECHANICAL_BODIES = [
    "carrier_l",
    "carrier_r",
    "Subframe",
    "HB101_Guide_Plate_L",
    "HB101_Guide_Plate_R",
    "HB101_Guide_Screw_L_0",
    "HB101_Guide_Screw_L_1",
    "HB101_Guide_Screw_R_0",
    "HB101_Guide_Screw_R_1",
    "HB101_Arm_L",
    "HB101_Arm_R",
    "hb101_cam_screw_l",
    "hb101_cam_screw_r",
    "HB101_Pivot_Pin_L",
    "HB101_Pivot_Pin_R",
    "HB101_Pivot_Eclip_L",
    "HB101_Pivot_Eclip_R",
    "HB101_Handle_Grip",
    "Lower_RL",
    "Lower_RR",
    "Rubber-Foot-FL",
    "Rubber-Foot-FR",
    "Rubber-Foot-RL",
    "Rubber-Foot-RR",
    "P1-Carrier-Plate-L",
    "P1-Carrier-Plate-R",
    "P2-Twin-Link",
    "Pivot-Lug-L",
    "Pivot-Lug-R",
    "Pull-Beam",
    "Beam-Screw-L-in",
    "Beam-Screw-L-out",
    "Beam-Screw-R-in",
    "Beam-Screw-R-out",
    "Stabilizer-Foot-L",
    "Stabilizer-Foot-R",
    "MGN12H-Carriage-L",
    "MGN12-Rail-280-L",
    "MGN9-Rail-240-L",
    "MGN9C-Carriage-L",
    "MGN12H-Carriage-R",
    "MGN12-Rail-280-R",
    "MGN9-Rail-240-R",
    "MGN9C-Carriage-R",
    "Dock-sill",
    "Contact envelope",
    "OEM hinge leaf L",
    "OEM hinge leaf R",
    "OEM hinge bracket L",
    "OEM hinge bracket R",
    "Hinge-Screw-L-inner",
    "Hinge-Screw-L-outer",
    "Hinge-Screw-R-inner",
    "Hinge-Screw-R-outer",
    "Lug-Screw-L-in-front",
    "Lug-Screw-L-in-rear",
    "Lug-Screw-L-out-front",
    "Lug-Screw-L-out-rear",
    "Lug-Screw-R-in-front",
    "Lug-Screw-R-in-rear",
    "Lug-Screw-R-out-front",
    "Lug-Screw-R-out-rear",
    "Duo base",
    "Duo lid",
]

# New fabricated pieces use their stem as the body name. Legacy bodies
# retain their display names (e.g. P1-Carrier-Plate-L).
_legacy = {
    name.lower().replace("-", "_").replace(" ", "_") for name in MECHANICAL_BODIES
}
_new_parts = FAB.keys() | pivot_stock.GROUPS.keys() | slide_stock.GROUPS.keys()
MECHANICAL_BODIES.extend(sorted(_new_parts - _legacy))


def _occurrences(stems):
    return [f"{stem}:1" for stem in stems]


# Stock HIWIN rail and carriage envelopes are modeled as solid bounding boxes,
# so each carriage box intentionally encloses its matching rail box.
HIWIN_ENVELOPE_PAIRS = [
    ["mgn12h_carriage_l:1", "mgn12_rail_280_l:1"],
    ["mgn12h_carriage_r:1", "mgn12_rail_280_r:1"],
    ["mgn9_rail_240_l:1", "mgn9c_carriage_l:1"],
    ["mgn9_rail_240_r:1", "mgn9c_carriage_r:1"],
]

# Cleared mechanisms that must always stay at 0.00 mm³ (never baselined).
STRICT_ZERO: dict[str, set[tuple[str, str]]] = {
    "static_stowed": {
        ("OEM hinge leaf L", "P2-Twin-Link"),
        ("OEM hinge leaf R", "P2-Twin-Link"),
        ("OEM hinge bracket L", "P2-Twin-Link"),
        ("OEM hinge bracket R", "P2-Twin-Link"),
        ("Duo base", "P2-Twin-Link"),
        ("Duo lid", "P2-Twin-Link"),
        ("P2-Twin-Link", "Pull-Beam"),
        ("Lower_RL", "MGN9C-Carriage-L"),
        ("Lower_RR", "MGN9C-Carriage-R"),
        ("Lower_RL", "Pivot-Lug-L"),
        ("Lower_RR", "Pivot-Lug-R"),
        ("Lower_RL", "MGN9-Rail-240-L"),
        ("Lower_RR", "MGN9-Rail-240-R"),
        ("Lower_RL", "Pull-Beam"),
        ("Lower_RR", "Pull-Beam"),
        ("Lower_RL", "MGN12H-Carriage-L"),
        ("Lower_RR", "MGN12H-Carriage-R"),
    },
    "static_deployed": {
        ("OEM hinge leaf L", "P2-Twin-Link"),
        ("OEM hinge leaf R", "P2-Twin-Link"),
        ("OEM hinge bracket L", "P2-Twin-Link"),
        ("OEM hinge bracket R", "P2-Twin-Link"),
        ("Duo base", "P2-Twin-Link"),
        ("Duo lid", "P2-Twin-Link"),
        ("P2-Twin-Link", "Pull-Beam"),
        ("Lower_RL", "MGN9-Rail-240-L"),
        ("Lower_RR", "MGN9-Rail-240-R"),
    },
    "motion_deploy_link": {
        ("oem_leaf_l:1", "p2_twin_link:1"),
        ("oem_leaf_r:1", "p2_twin_link:1"),
        ("oem_bracket_l:1", "p2_twin_link:1"),
        ("oem_bracket_r:1", "p2_twin_link:1"),
        ("duo_base:1", "p2_twin_link:1"),
        ("duo_lid:1", "p2_twin_link:1"),
        ("p2_twin_link:1", "pull_beam:1"),
    },
    "motion_deploy_beam": {
        ("oem_bracket_l:1", "oem_leaf_l:1"),
        ("oem_bracket_r:1", "oem_leaf_r:1"),
        ("duo_base:1", "pull_beam:1"),
        ("duo_lid:1", "pull_beam:1"),
    },
}

STRICT_EMPTY_CHECKS = {
    "static_stowed",
    "static_deployed",
    "static_deck_plates",
    "motion_deploy_link",
    "motion_deploy_beam",
    "motion_deploy_shuttle",
    "motion_deploy_subframe",
    "motion_handle",
}


def pair_key(a: str, b: str) -> str:
    first, second = sorted((a, b))
    return f"{first} <-> {second}"


def run_cli(design: Path, commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not design.exists():
        raise FileNotFoundError(
            f"Missing {design}. Run `uv run build.py` before running checks."
        )
    proc = subprocess.run(
        ["solidcraft-cli", "run", "-", "--in", str(design), "--results"],
        input=json.dumps({"commands": commands}),
        text=True,
        capture_output=True,
        check=False,
        cwd=ROOT,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"solidcraft-cli failed on {design.name}:\n{proc.stderr or proc.stdout}"
        )
    return json.loads(proc.stdout)


def extract_static(name: str, result: dict[str, Any]) -> dict[str, float]:
    if result.get("budget_exceeded") or result.get("truncated"):
        raise RuntimeError(f"{name}: static interference check truncated or timed out")
    unchecked = result.get("unchecked") or []
    if unchecked:
        raise RuntimeError(f"{name}: {len(unchecked)} unchecked pairs: {unchecked[:3]}")
    return {
        pair_key(item["a"], item["b"]): round(float(item["volume_mm3"]), 3)
        for item in result.get("interferences", [])
    }


def extract_motion(name: str, result: dict[str, Any]) -> dict[str, float]:
    if result.get("truncated"):
        raise RuntimeError(f"{name}: motion interference check truncated (budget_s)")
    out: dict[str, float] = {}
    for item in result.get("collisions", []):
        if item.get("not_measured"):
            raise RuntimeError(
                f"{name}: collision not measured for {item['a']} <-> {item['b']}: "
                f"{item['not_measured']}"
            )
        out[pair_key(item["a"], item["b"])] = round(float(item["volume_mm3"]), 3)
    return out


def extract_deck_plates(name: str, result: dict[str, Any]) -> dict[str, float]:
    """Filter plate interference hits against deck_l/deck_r by component name."""
    if result.get("budget_exceeded") or result.get("truncated"):
        raise RuntimeError(f"{name}: static interference check truncated or timed out")
    unchecked = result.get("unchecked") or []
    if unchecked:
        raise RuntimeError(f"{name}: {len(unchecked)} unchecked pairs: {unchecked[:3]}")
    out: dict[str, float] = {}
    for item in result.get("interferences", []):
        comps = {
            item.get("a_part", {}).get("component"),
            item.get("b_part", {}).get("component"),
        }
        if comps & {"deck_l", "deck_r"}:
            a_lbl = item.get("a_part", {}).get("component") or item["a"]
            b_lbl = item.get("b_part", {}).get("component") or item["b"]
            if a_lbl in ("uhk_l", "uhk_r"):
                a_lbl = item["a"]
            if b_lbl in ("uhk_l", "uhk_r"):
                b_lbl = item["b"]
            out[pair_key(a_lbl, b_lbl)] = round(float(item["volume_mm3"]), 3)
    return out


def measure_all() -> dict[str, dict[str, float]]:
    link = _occurrences(k for k, g in pivot_stock.GROUPS.items() if g == 3)
    shuttle = _occurrences(k for k, g in pivot_stock.GROUPS.items() if g == 2)
    drawer = _occurrences(slide_stock.GROUPS)
    brackets = ["oem_bracket_l:1", "oem_bracket_r:1"]
    dock = _occurrences(dock_stock.FAB)
    stowed_results = run_cli(
        STOWED_DESIGN,
        [
            {
                "command": "inspect.interference",
                "params": {
                    "bodies": MECHANICAL_BODIES,
                    "skip_within": "component",
                    "exclude_pairs": HIWIN_ENVELOPE_PAIRS,
                    "budget_s": 60,
                },
            },
            {
                "command": "motion.interference",
                "params": {
                    "study": "Deploy",
                    "occurrences": ["p2_twin_link:1", *link],
                    "against": [
                        *brackets,
                        *drawer,
                        "oem_leaf_l:1",
                        "oem_leaf_r:1",
                        "duo_base:1",
                        "duo_lid:1",
                        "pull_beam:1",
                        "lower_rl:1",
                        "lower_rr:1",
                    ],
                    "samples": 100,
                    "budget_s": 60,
                },
            },
            {
                "command": "motion.interference",
                "params": {
                    "study": "Deploy",
                    "occurrences": [
                        "pull_beam:1",
                        "stabilizer_foot_l:1",
                        "stabilizer_foot_r:1",
                        *drawer,
                        "oem_leaf_l:1",
                        "oem_leaf_r:1",
                    ],
                    "against": [
                        *brackets,
                        "duo_base:1",
                        "duo_lid:1",
                        "lower_rl:1",
                        "lower_rr:1",
                    ],
                    "samples": 100,
                    "budget_s": 120,
                },
            },
            {
                "command": "motion.interference",
                "params": {
                    "study": "Deploy",
                    "occurrences": ["lower_rl:1", "lower_rr:1"],
                    "against": [
                        *shuttle,
                        *brackets,
                        "mgn9c_carriage_l:1",
                        "mgn9c_carriage_r:1",
                        "pivot_lug_l:1",
                        "pivot_lug_r:1",
                        "lug_screw_l_in_front:1",
                        "lug_screw_l_in_rear:1",
                        "lug_screw_l_out_front:1",
                        "lug_screw_l_out_rear:1",
                        "lug_screw_r_in_front:1",
                        "lug_screw_r_in_rear:1",
                        "lug_screw_r_out_front:1",
                        "lug_screw_r_out_rear:1",
                        "hinge_screw_l_inner:1",
                        "hinge_screw_l_outer:1",
                        "hinge_screw_r_inner:1",
                        "hinge_screw_r_outer:1",
                    ],
                    "samples": 40,
                    "budget_s": 60,
                },
            },
            {
                "command": "motion.interference",
                "params": {
                    "study": "Handle",
                    "occurrences": [
                        "lower_rl:1",
                        "lower_rr:1",
                        "hb101_guide_plate_l:1",
                        "hb101_guide_plate_r:1",
                        "hb101_guide_screw_l_0:1",
                        "hb101_guide_screw_l_1:1",
                        "hb101_guide_screw_r_0:1",
                        "hb101_guide_screw_r_1:1",
                    ],
                    "against": [
                        "hb101_handle:1",
                        "hb101_arm_l:1",
                        "hb101_arm_r:1",
                        "hb101_cam_screw_l:1",
                        "hb101_cam_screw_r:1",
                        "hb101_pivot_pin_l:1",
                        "hb101_pivot_pin_r:1",
                        "hb101_pivot_eclip_l:1",
                        "hb101_pivot_eclip_r:1",
                    ],
                    "samples": 41,
                    "budget_s": 30,
                },
            },
            {
                "command": "motion.interference",
                "params": {
                    "study": "Deploy",
                    "occurrences": [*_occurrences(keyboard_stock.FAB), *dock],
                    "against": [
                        *drawer,
                        *link,
                        *shuttle,
                        *brackets,
                        "duo_base:1",
                        "duo_lid:1",
                        "p1_carrier_plate_l:1",
                        "p1_carrier_plate_r:1",
                        "mgn12_rail_280_l:1",
                        "mgn12_rail_280_r:1",
                        "p2_twin_link:1",
                        "pull_beam:1",
                    ],
                    "samples": 100,
                    "budget_s": 60,
                },
            },
            {
                # F9: dynamic check without hardcoding STEP translator suffixes.
                "command": "inspect.interference",
                "params": {
                    "against": ["Plate-Cluster", "Plate-L", "Plate-R"],
                    "skip_within": "component",
                    "budget_s": 60,
                },
            },
        ],
    )
    deployed_results = run_cli(
        DEPLOYED_DESIGN,
        [
            {
                "command": "inspect.interference",
                "params": {
                    "bodies": MECHANICAL_BODIES,
                    "skip_within": "component",
                    "exclude_pairs": HIWIN_ENVELOPE_PAIRS,
                    "budget_s": 60,
                },
            }
        ],
    )
    raw = {
        "static_stowed": extract_static("static_stowed", stowed_results[0]),
        "static_deployed": extract_static("static_deployed", deployed_results[0]),
        "static_deck_plates": extract_deck_plates(
            "static_deck_plates", stowed_results[6]
        ),
        "motion_deploy_link": extract_motion("motion_deploy_link", stowed_results[1]),
        "motion_deploy_beam": extract_motion("motion_deploy_beam", stowed_results[2]),
        "motion_deploy_shuttle": extract_motion(
            "motion_deploy_shuttle", stowed_results[3]
        ),
        "motion_deploy_subframe": extract_motion(
            "motion_deploy_subframe", stowed_results[5]
        ),
        "motion_handle": extract_motion("motion_handle", stowed_results[4]),
    }
    return {k: dict(sorted(v.items())) for k, v in raw.items()}


def check_strict_invariants(results: dict[str, dict[str, float]]) -> list[str]:
    failures: list[str] = []
    for check_name in sorted(STRICT_EMPTY_CHECKS):
        for pair, vol in results[check_name].items():
            failures.append(
                f"STRICT {check_name}: {pair} = {vol:.3f} mm³ (must be 0.000)"
            )
    for check_name, pairs in STRICT_ZERO.items():
        current = results[check_name]
        for a, b in sorted(pairs):
            key = pair_key(a, b)
            if key in current:
                failures.append(
                    f"STRICT {check_name}: {key} = {current[key]:.3f} mm³ "
                    "(must be 0.000)"
                )
    return failures


def compare_baseline(
    results: dict[str, dict[str, float]],
    baseline: dict[str, dict[str, float]],
) -> tuple[list[str], list[str]]:
    regressions: list[str] = []
    improvements: list[str] = []
    for check_name, current in results.items():
        expected = baseline.get(check_name, {})
        for pair, vol in current.items():
            if pair not in expected:
                regressions.append(f"NEW {check_name}: {pair} = {vol:.3f} mm³")
                continue
            ref = expected[pair]
            limit = ref + max(0.5, 0.01 * ref)
            if vol > limit:
                regressions.append(
                    f"GREW {check_name}: {pair} = {vol:.3f} mm³ "
                    f"(baseline {ref:.3f} mm³, limit {limit:.3f} mm³)"
                )
            elif vol < ref - max(0.5, 0.01 * ref):
                improvements.append(
                    f"SHRANK {check_name}: {pair} = {vol:.3f} mm³ "
                    f"(baseline {ref:.3f} mm³)"
                )
        for pair, ref in expected.items():
            if pair not in current:
                improvements.append(f"CLEARED {check_name}: {pair} (was {ref:.3f} mm³)")
    return regressions, improvements


def write_summary(
    results: dict[str, dict[str, float]],
    failures: list[str],
    improvements: list[str],
) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [
        "## Interference Check",
        "",
        "| Check | Overlapping pairs | Status |",
        "|---|---:|---|",
    ]
    for check_name, pairs in results.items():
        failed = any(check_name in msg for msg in failures)
        status = "FAIL" if failed else "PASS"
        lines.append(f"| `{check_name}` | {len(pairs)} | {status} |")
    if failures:
        lines.extend(["", "### Failures", *[f"- {msg}" for msg in failures]])
    if improvements:
        lines.extend(
            [
                "",
                "### Improvements (tighten baseline with `uv run check.py --update-baseline`)",
                *[f"- {msg}" for msg in improvements],
            ]
        )
    lines.append("")
    with Path(summary_path).open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update-baseline",
        action="store_true",
        help="Write current interference measurements to interference_baseline.json",
    )
    args = parser.parse_args()

    results = measure_all()
    strict_failures = check_strict_invariants(results)

    if args.update_baseline:
        if strict_failures:
            for msg in strict_failures:
                print(msg, file=sys.stderr)
            raise SystemExit(1)
        BASELINE_PATH.write_text(
            json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"Wrote {BASELINE_PATH.relative_to(ROOT)}")
        return

    if not BASELINE_PATH.exists():
        raise FileNotFoundError(
            f"Missing {BASELINE_PATH}. Generate it with `uv run check.py --update-baseline`."
        )
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    regressions, improvements = compare_baseline(results, baseline)
    failures = strict_failures + regressions

    for check_name, pairs in results.items():
        print(f"{check_name}: {len(pairs)} baselined overlap(s)")
    for msg in improvements:
        print(f"INFO: {msg}")
    write_summary(results, failures, improvements)

    if failures:
        for msg in failures:
            print(f"FAIL: {msg}", file=sys.stderr)
        raise SystemExit(1)
    print("Interference check passed.")


if __name__ == "__main__":
    main()

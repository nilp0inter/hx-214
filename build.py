"""Regenerate the HX-214 from its interface table. All lengths are mm."""

import argparse
import importlib
from math import isclose
from pathlib import Path

import numpy as np

import controls
import fabrication
import hardware
import scaffold as sc
from solidcraft import OUT, ROOT, batch, cmd, link

WORK = ROOT / ".build"
SYSTEMS = ("controls", "front", "base", "deployment", "shell")
PATTERNS = {
    "base": ["bosses", "guides"],
    "shell": ["bosses", "sill_mounts"],
    "front": ["guides"],
    "deployment": ["sill_mounts"],
}


def recipe(module, p, source):
    name = module.__name__
    local = {**p, **module.DEFAULTS}
    if name == "front":
        local["grip_len"] = p["bay_w"] - 2 * p["hnd_gap"]
    tools = []
    for key in PATTERNS.get(name, []):
        local[key] = sc.read_pattern(source, "master", key, len(p[key]))
        diameter = "insert_d" if key == "guides" else "bolt_clearance"
        if key == "sill_mounts" and name == "shell":
            diameter = "sill_insert_d"
        tools.extend(sc.pattern(local, name, key, diameter))
    if name in ("front", "shell"):
        tools.extend(hardware.key_pins(local, name))
    if name == "controls":
        tools.extend(controls.pins(local))
    if name in ("deployment", "base"):
        tools.extend(sc.floor_pins(local, name))
    if name in ("controls", "base"):
        tools.extend(sc.subframe_pins(local, name))
    if name in ("base", "shell"):
        tools.append(sc.envelope(name))
    path, report = sc.subsystem(name, local, source, tools)
    for key in PATTERNS.get(name, []):
        local[key] = sc.read_pattern(report, name, key, len(local[key]))
    parts = module.build(local, WORK)
    if name == "front":
        parts.update(hardware.keys(local))
    for stem, steps in parts.items():
        if isinstance(steps, Path):
            steps = [
                cmd(
                    "file.insert_step",
                    name=stem,
                    path=str(steps),
                    link=False,
                    flatten=True,
                )
            ]
        if name == "base" and stem.startswith("lower_r"):
            side = stem[-1]
            pins = [
                b["name"]
                for b in report["bodies"]
                if b["name"].startswith(
                    (f"base_mgn12h_{side}_", f"base_subframe_{side}_")
                )
            ]
            steps.append(
                cmd(
                    "solid.combine",
                    name="Carriage through holes",
                    target="Lower_R" + side.upper(),
                    tools=pins,
                    operation="cut",
                    keep_tools=True,
                )
            )
        part = sc.PARTS / (stem + ".sc")
        yield (
            part,
            sc.child(
                part,
                name,
                local,
                path,
                report,
                steps,
                screenshot=True,
                export=stem in fabrication.FAB,
            ),
        )


def verify_carriers(parts, p):
    # The centroid of a rigid part in its own frame must not change with pitch.
    result = []
    for side in "LR":
        body = parts[sc.PARTS / f"carrier_{side.lower()}.sc"]["bodies"][0]
        pose = controls.frame(p, side)
        center = np.linalg.solve(pose, [*body["center_of_mass"], 1])
        result.append((body["center_of_mass"], center[:3], body["volume_mm3"]))
    return result


def assemble(parts, path, joints=(), source=None):
    commands = [] if source else [link(part) for part in parts]
    commands.append(cmd("component.update_links"))
    commands.extend(joints)
    report = batch(
        path, commands, source=source, screenshot=True, export=path.parent != WORK
    )
    expected = sum(r["total"]["volume_mm3"] for r in parts.values())
    actual = report["total"]["volume_mm3"]
    if not isclose(expected, actual, rel_tol=1e-6) or report["body_count"] != sum(
        r["body_count"] for r in parts.values()
    ):
        raise ValueError(f"Assembly differs from parts: {actual} vs {expected} mm³")
    return report


def generate(change=None):
    p = sc.parameters()
    source = sc.master(p, change)
    parts = {}
    for name in ("controls", "shell") if change else SYSTEMS:
        module = importlib.import_module(name)
        for part, report in recipe(module, p, source):
            if part in parts:
                raise ValueError(f"Duplicate part {part}")
            parts[part] = report
    if change:
        assemble(parts, WORK / "pitch_check.sc")
        return verify_carriers(parts, p)
    for upper, stem in enumerate(("duo_base", "duo_lid")):
        path = p["library"] / (stem + ".sc")
        parts[path] = batch(path, hardware.duo(upper), screenshot=True)
    from motion import mechanism

    joints, drives = mechanism(parts, p)
    assembly = ROOT / "assembly_main.sc"
    assemble(parts, assembly, joints)
    assemble(parts, OUT / "deployed.sc", drives, source=assembly)
    fabrication.export_quote(p, parts)
    return verify_carriers(parts, p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stress",
        action="store_true",
        help="Raise keyboard pitch by 12% and restore it",
    )
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if not args.stress:
        generate()
        return
    pitch = sc.parameters()["deck_pitch"]
    try:
        stressed = generate(("deck_pitch", pitch * 1.12))
    finally:
        restored = generate()
    for (a, b, c), (x, y, z) in zip(stressed, restored, strict=True):
        if (
            np.allclose(a, x)
            or not np.allclose(b, y, atol=1e-4)
            or not isclose(c, z, rel_tol=1e-6)
        ):
            raise ValueError("The carrier failed the rigid placement check")
    print(
        f"Pitch: {pitch:g} -> {pitch * 1.12:g} -> {pitch:g} degrees. Both mounts follow."
    )


if __name__ == "__main__":
    main()

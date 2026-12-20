"""Compile shared interface stations into SolidCraft reference bodies."""

import json

import numpy as np
from scipy.spatial.transform import Rotation

import controls
import hardware
from solidcraft import ROOT, batch, cmd, link, table

SCAFFOLDS = ROOT / "scaffolds"
MASTER = SCAFFOLDS / "00_scaffold_master.sc"
PARTS = ROOT / "parts"


def parameters():
    p = json.loads((ROOT / "params/master_params.json").read_text())
    p["library"] = ROOT / "library"
    p["stock_frames"] = json.loads((p["library"] / "uhk/frames.json").read_text())
    return p


def stations(p):
    p.update(hardware.KEY_GEOMETRY)
    p["yk_frames"] = hardware.key_frames(p["yk_offset"])
    p["frames"] = {}
    for hand, sign in (("l", -1), ("r", 1)):
        angles = [
            sign * p[f"tent_{hand}_deg"],
            p["key_pitch_deg"],
            sign * p[f"splay_{hand}_deg"],
        ]
        frame = np.eye(4)
        frame[:3, :3] = Rotation.from_euler("yxz", angles, degrees=True).as_matrix()
        frame[:3, 3] = [p[f"key_{hand}_x"], p["key_y"], p["key_z"]]
        p["frames"][hand.upper()] = frame
    x = p["width"] / 2 - p["side_inset"]
    y = p["depth"] / 2
    dy = p["centre_spacing"] / 2
    z = p["base_z"] + p["floor_t"]
    p["bosses"] = [
        [s * x, b, z, p["lower_h"] - p["floor_t"]]
        for b in (p["end_inset"], y - dy, y + dy, p["depth"] - p["end_inset"])
        for s in (-1, 1)
    ]
    d = p["bay_w"] / 2 + p["guide_offset"]
    p["guides"] = [
        [s * a, p["guide_y"], z, p["guide_height"]]
        for s in (-1, 1)
        for a in (d, d + p["guide_spacing"])
    ]
    p["guides"] += [
        [s * p["spring_x"], p["spring_y"], z, p["spring_height"]] for s in (-1, 1)
    ]
    p["sill_mounts"] = [
        [
            sign * p[key],
            p["sill_cy"] + p["sill_bolt_dy"],
            p["sill_cz"] - p["sill_h"] / 2 - p["sill_insert_depth"],
            p["sill_insert_depth"] + p["sill_h"],
        ]
        for sign in (-1, 1)
        for key in ("sill_pad_inner_x", "sill_pad_outer_x")
    ]


def pin(name, x, y, z, d, h):
    return cmd(
        "solid.cylinder",
        base=[x, y, z],
        diameter=d,
        height=h,
        name=name,
        body_name=name,
    )


def pattern(p, prefix, key, diameter):
    return [
        pin(f"{prefix}_{key}_{i}", x, y, z, f"{prefix}.{diameter}", h)
        for i, (x, y, z, h) in enumerate(p[key])
    ]


def floor_pins(p, prefix):
    z = p["base_z"] + p["floor_t"]
    yc = p["mgn12h_y0"] + p["mgn12h_l"] / 2
    for side, sign in (("l", -1), ("r", 1)):
        for i in (-1, 1):
            x = sign * (p["rail_x"] + i * p["mgn12h_b"] / 2)
            for j in (-1, 1):
                y = yc + j * p["mgn12h_c"] / 2
                yield pin(
                    f"{prefix}_mgn12h_{side}_{i + 1}_{j + 1}",
                    x,
                    y,
                    p["base_z"],
                    prefix + ".bolt_clearance",
                    p["floor_t"],
                )
        for stop in ("home", "dock", "fixed"):
            if stop == "fixed":
                yield pin(
                    f"{prefix}_detent_{side}_{stop}",
                    sign * p["detent_x"],
                    p["detent_fixed_y"],
                    z,
                    prefix + ".detent_d",
                    12.8,
                )
            else:
                yield pin(
                    f"{prefix}_detent_{side}_{stop}",
                    sign * p["detent_x"],
                    p[f"detent_{stop}_y"],
                    z,
                    prefix + ".detent_d",
                    1.2,
                )


def subframe_pins(p, prefix):
    for side, sign in (("l", -1), ("r", 1)):
        for i in (1, 2):
            yield pin(
                f"{prefix}_subframe_{side}_{i}",
                sign * p["subframe_bolt_x"],
                p[f"subframe_bolt_y{i}"],
                p["base_z"] - 0.5,
                prefix + ".bolt_clearance",
                p["floor_t"] + 10.0,
            )


def envelope(prefix):
    name = prefix + "_rim"
    return cmd(
        "solid.box",
        body_name=name,
        name=name,
        corner=[f"-{prefix}.width / 2", 0, f"{prefix}.base_z"],
        length=f"{prefix}.width",
        width=f"{prefix}.depth",
        height=f"{prefix}.lower_h",
    )


def master(p, change=None):
    commands = [table("master", p)]
    if change:
        key, value = change
        commands.append(
            cmd("parameters.change", name="master_" + key, expression=f"{value} deg")
        )
        p[key] = value
    stations(p)
    commands += [envelope("master")]
    commands += pattern(p, "master", "bosses", "bolt_clearance")
    commands += pattern(p, "master", "guides", "insert_d")
    commands += pattern(p, "master", "sill_mounts", "bolt_clearance")
    commands += hardware.key_pins(p, "master")
    commands.extend(floor_pins(p, "master"))
    commands.extend(subframe_pins(p, "master"))
    for side in ("L", "R"):
        m = controls.frame(p, side)
        commands.append(
            cmd(
                "solid.cylinder",
                base=m[:3, 3].tolist(),
                axis=m[:3, 2].tolist(),
                diameter="master.bolt_clearance",
                height="master.wall",
                name="UHK " + side,
                body_name="master_uhk_" + side,
            )
        )
    return batch(MASTER, commands, screenshot=True)


def child(path, prefix, p, source, report, commands, **options):
    names = [b["name"] for b in report["bodies"]]
    sequence = [table(prefix, p), link(source), cmd("component.update_links")]
    sequence += commands
    sequence.append(cmd("solid.remove", bodies=names, name="Retire reference geometry"))
    measure = batch(path, sequence, **options)
    if set(names).intersection(b["name"] for b in measure["bodies"]):
        raise ValueError(f"{path}: scaffold present in production geometry")
    return measure


def read_pattern(report, prefix, key, count):
    bodies = {b["name"]: b for b in report["bodies"]}
    points = []
    for i in range(count):
        b = bodies[f"{prefix}_{key}_{i}"]
        x, y, _ = b["center_of_mass"]
        z = b["bbox"]["min"][2]
        points.append([round(v, 7) for v in (x, y, z, b["bbox"]["max"][2] - z)])
    return points


def subsystem(name, p, upstream, tools):
    path = SCAFFOLDS / f"01_scaffold_{name}.sc"
    report = child(path, name, p, MASTER, upstream, tools, screenshot=True)
    return path, report

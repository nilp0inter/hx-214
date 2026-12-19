"""Keyboard frames and carrier tools, in the stowed chassis coordinate system."""

import numpy as np
from scipy.spatial.transform import Rotation

from solidcraft import cmd as command

DEFAULTS = {
    "carrier_depth": 10.5,
    "carrier_floor": 3,
    "rim": 4.2,
    "corner_r": 5,
    "inner_r": 3.5,
    "port_r": 4,
    "harness_d": 16,
    "insert_clearance": 4.5,
    "head_d": 9.2,
    "carrier_l": 144,
    "carrier_r": 163,
    "carrier_span": 141,
}
# UHK insert and cable stations in the manufacturer's local planes.
STATIONS = {
    "L": [(-60, -35.1), (-60, 19.9), (36, -58.6), (34, 42.4)],
    "R": [(69.4, -35.1), (69.4, 23.9), (-45.6, -58.6), (-33.6, 42.4)],
}
PORTS = {"L": (64, -72.5, 51.5, 60), "R": (-109, -66, 35, 46)}


def rotation(angle, y, z):
    origin = np.array([0, y, z])
    transform = np.eye(4)
    r = Rotation.from_euler("x", angle, degrees=True).as_matrix()
    transform[:3, :3] = r
    transform[:3, 3] = origin - r @ origin
    return transform


def frame(p, side, lift: float = 0, pitched=True):
    matrix = np.array(p["frames"][side], dtype=float)
    matrix[:3, 3] += matrix[:3, :3] @ [0, p["key_shift"], lift - p["key_sink"]]
    if pitched:
        matrix = rotation(p["deck_pitch"], p["pitch_y"], p["pitch_z"]) @ matrix
    return matrix


def pins(p):
    tools = []
    for side, stations in STATIONS.items():
        plane = frame(p, side)
        for i, (x, y) in enumerate(stations):
            bottom = -p["carrier_depth"]
            base = plane @ [x, y, bottom - 1, 1]
            tools.append(
                command(
                    "solid.cylinder",
                    name=f"{side} mount {i + 1}",
                    body_name=f"axis_{side}_{i}",
                    axis=plane[:3, 2].tolist(),
                    base=base[:3].tolist(),
                    diameter="controls.insert_clearance",
                    height="controls.carrier_floor + 2 mm",
                )
            )
    return tools


def carrier(p, side):
    body = "carrier_" + side.lower()
    width = p[body]
    length = p["carrier_span"]
    depth = p["carrier_depth"]
    commands = []

    def rounded(name, x, y, z, w, d, h, radius):
        commands.append(
            command(
                "solid.box",
                name=name,
                body_name=name,
                corner=[x, y, z],
                length=w,
                width=d,
                height=h,
            )
        )
        edges = [[a, b, z + h / 2] for a in (x, x + w) for b in (y, y + d)]
        commands.append(
            command(
                "solid.fillet",
                body=name,
                edges=edges,
                radius="controls." + radius,
                name=name + " corners",
            )
        )
        if name != body:
            commands.append(
                command(
                    "solid.combine",
                    name="Cut " + name,
                    target=body,
                    tools=[name],
                    operation="cut",
                )
            )

    rounded(body, -width / 2, -length / 2, -depth, width, length, depth, "corner_r")
    rim = p["rim"]
    rounded(
        "pocket",
        rim - width / 2,
        rim - length / 2,
        p["carrier_floor"] - depth,
        width - 2 * rim,
        length - 2 * rim,
        depth,
        "inner_r",
    )
    x, y, w, d = PORTS[side]
    rounded("module_port", x, y, -depth - 1, w, d, depth + 2, "port_r")
    commands.append(
        command(
            "solid.cylinder",
            name="Harness passage",
            base=[12 if side == "L" else -12, 47, -depth - 1],
            height=depth + 2,
            diameter="controls.harness_d",
            operation="cut",
            participants=[body],
        )
    )
    plane = frame(p, side)
    commands.append(
        command(
            "solid.move", bodies=[body], matrix=plane.tolist(), name="Carrier datum"
        )
    )
    commands.append(
        command(
            "solid.combine",
            target=body,
            keep_tools=True,
            tools=[f"axis_{side}_{i}" for i in range(len(STATIONS[side]))],
            operation="cut",
            name="Through scaffold mounting pins",
        )
    )
    for i, (x, y) in enumerate(STATIONS[side]):
        origin = plane @ [x, y, -depth, 1]
        commands.append(
            command(
                "solid.cone",
                name=f"M4 seat {i + 1}",
                base=origin[:3].tolist(),
                axis=plane[:3, 2].tolist(),
                diameter="controls.head_d",
                top_diameter="controls.insert_clearance",
                height="(controls.head_d - controls.insert_clearance) / 2",
                operation="cut",
                participants=[body],
            )
        )
    return commands


def build(p, out):
    parts = {"carrier_" + s.lower(): carrier(p, s) for s in STATIONS}
    # Fixed STEP components use the supplier assembly axes. The small modules
    # have their own seats, not the carrier's common pitch rotation.
    lifts = {
        "Display": 1.6,
        "Thumb-L": 2.4,
        "Thumb-R": 2.4,
        "Ball": 0.9,
        "Point-stick": 0.6,
    }
    for side in STATIONS:
        items = []
        for path in sorted(p["library"].joinpath("uhk").glob("*.step")):
            stem = path.stem
            if stem.startswith("Bezel"):
                continue
            right = stem.endswith("-R") or stem.startswith("Point-")
            if right != (side == "R"):
                continue
            pitched = stem not in lifts and not stem.startswith("Point-")
            pose = frame(p, side, lifts.get(stem, 0), pitched)
            placement = pose @ np.linalg.inv(p["stock_frames"][side])
            items.append(
                command(
                    "file.insert_step",
                    path=str(path),
                    name=stem,
                    flatten=True,
                    matrix=placement.tolist(),
                )
            )
        parts["uhk_" + side.lower()] = items
    return parts

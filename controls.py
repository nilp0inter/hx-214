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
    "subframe_bolt_d": 3.4,
    "subframe_insert_d": 4.2,  # F3: Ruthex/CNC Kitchen M3x4.0 heat-set insert pocket
    "subframe_insert_depth": 4.5,  # 4.0 mm insert + 0.5 mm melt relief
    "subframe_ear_t": 3.0,
    "subframe_ear_w": 10.0,
    "subframe_ear_overlap": 4.0,
    "subframe_pad_t": 6.0,  # F3: 4.5 mm insert pocket + 1.5 mm solid floor
    "subframe_rail_in": 198.5,
    "subframe_rail_out": 205.0,
    "subframe_rail_y0": 50.0,
    "subframe_rail_y1": 236.0,
    "subframe_rail_z1": 25.5,
    "subframe_pad_out": 212.5,
    "subframe_pad_w": 28.0,
    "subframe_pad_h": 6.0,
    "subframe_cross_y0": 228.0,
    "subframe_cross_y1": 236.0,
    "subframe_cross_z0": 34.5,
    "subframe_cross_z1": 43.0,
    "subframe_spine_in": 12.0,
    "subframe_spine_out": 19.0,
    "subframe_spine_y0": 112.0,
    "subframe_spine_z1": 41.5,
}
# UHK insert and cable stations in the manufacturer's local planes.
STATIONS = {
    "L": [(-60, -35.1), (-60, 19.9), (36, -58.6), (34, 42.4)],
    "R": [(69.4, -35.1), (69.4, 23.9), (-45.6, -58.6), (-33.6, 42.4)],
}
# Carrier-to-subframe mounting ear stations (name, x, y, target) in carrier local frame.
SUBFRAME_EARS = {
    "L": [
        ("front_out", -85.5, -54.5, "rail"),  # shifted 1 mm outboard to clear P1 plate
        ("rear_out", -54.0, 76.5, "crossbar"),
        ("inner", 80.0, -2.0, "spine"),
    ],
    "R": [
        ("front_out", 82.5, -54.5, "rail"),
        ("rear_out", 63.5, 76.5, "crossbar"),
        ("inner", -89.5, -2.0, "spine"),
    ],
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
        for i, (name, ex, ey, _) in enumerate(SUBFRAME_EARS[side]):
            # F3: separate clearance bore (ear) and M3x4.0 insert pocket (subframe pad)
            ear_base = plane @ [ex, ey, -p["carrier_depth"] - 0.5, 1]
            tools.append(
                command(
                    "solid.cylinder",
                    name=f"{side} subframe ear {name}",
                    body_name=f"sub_ear_{side}_{i}",
                    axis=plane[:3, 2].tolist(),
                    base=ear_base[:3].tolist(),
                    diameter="controls.subframe_bolt_d",
                    height="controls.subframe_ear_t + 1 mm",
                )
            )
            ins_depth = p["subframe_insert_depth"]
            ins_base = plane @ [ex, ey, -p["carrier_depth"] - ins_depth, 1]
            tools.append(
                command(
                    "solid.cylinder",
                    name=f"{side} subframe insert {name}",
                    body_name=f"sub_ins_{side}_{i}",
                    axis=plane[:3, 2].tolist(),
                    base=ins_base[:3].tolist(),
                    diameter="controls.subframe_insert_d",
                    height="controls.subframe_insert_depth + 0.5 mm",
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
    ear_w = p["subframe_ear_w"]
    ear_ov = p["subframe_ear_overlap"]
    ear_t = p["subframe_ear_t"]
    for name, ex, ey, _ in SUBFRAME_EARS[side]:
        if name == "rear_out":
            x0, x1 = ex - ear_w / 2, ex + ear_w / 2
            y0, y1 = length / 2 - ear_ov, ey + ear_w / 2
        elif ex < 0:
            x0, x1 = ex - ear_w / 2, -width / 2 + ear_ov
            y0, y1 = ey - ear_w / 2, ey + ear_w / 2
        else:
            x0, x1 = width / 2 - ear_ov, ex + ear_w / 2
            y0, y1 = ey - ear_w / 2, ey + ear_w / 2
        commands.append(
            command(
                "solid.box",
                name=f"Mount ear {name}",
                corner=[x0, y0, -depth],
                length=x1 - x0,
                width=y1 - y0,
                height=ear_t,
                operation="join",
                participants=[body],
            )
        )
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
    # F10: local 1.2 mm underside relief over Duo lid front corner (preserves 10.5 mm rim
    # and all 4 M4 screw seats, raising carrier_l -> Duo lid nominal gap >= 2.1 mm)
    rx0, rx1 = (-60.0, 10.0) if side == "L" else (-10.0, 60.0)
    commands.append(
        command(
            "solid.box",
            name="Lid corner relief",
            corner=[rx0, -66.0, -depth - 0.1],
            length=rx1 - rx0,
            width=21.0,  # Y_local = [-66.0, -45.0]
            height=1.3,  # Z_local = [-10.6, -9.3] (leaves 1.8 mm floor)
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
            tools=[f"axis_{side}_{i}" for i in range(len(STATIONS[side]))]
            + [f"sub_ear_{side}_{i}" for i in range(len(SUBFRAME_EARS[side]))],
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


def subframe(p):
    """Open structural bridge bolted to Lower_RL/RR and supporting carrier_l/r."""
    body = "Subframe"
    floor_z = float(p["base_z"]) + float(p["floor_t"])
    r_in = float(p["subframe_rail_in"])
    r_out = float(p["subframe_rail_out"])
    r_y0 = float(p["subframe_rail_y0"])
    r_y1 = float(p["subframe_rail_y1"])
    r_z1 = float(p["subframe_rail_z1"])
    pad_out = float(p["subframe_pad_out"])
    pad_w = float(p["subframe_pad_w"])
    pad_h = float(p["subframe_pad_h"])
    cx_y0 = float(p["subframe_cross_y0"])
    cx_y1 = float(p["subframe_cross_y1"])
    cx_z0 = float(p["subframe_cross_z0"])
    cx_z1 = float(p["subframe_cross_z1"])
    sp_in = float(p["subframe_spine_in"])
    sp_out = float(p["subframe_spine_out"])
    sp_y0 = float(p["subframe_spine_y0"])
    sp_z1 = float(p["subframe_spine_z1"])
    pad_t = float(p["subframe_pad_t"])
    ear_w = float(p["subframe_ear_w"])
    depth = float(p["carrier_depth"])
    commands = []

    def add_box(name, x0, y0, z0, x1, y1, z1):
        op = {} if not commands else {"operation": "join", "participants": [body]}
        bname = {"body_name": body} if not commands else {}
        commands.append(
            command(
                "solid.box",
                name=name,
                corner=[x0, y0, z0],
                length=x1 - x0,
                width=y1 - y0,
                height=z1 - z0,
                **bname,
                **op,
            )
        )

    add_box("Rear crossbar", -r_out, cx_y0, cx_z0, r_out, cx_y1, cx_z1)
    for side, sgn in (("l", -1.0), ("r", 1.0)):
        rx0, rx1 = sorted((sgn * r_in, sgn * r_out))
        add_box(f"Side rail {side}", rx0, r_y0, floor_z, rx1, r_y1, r_z1)
        add_box(f"Rear riser {side}", rx0, cx_y0, r_z1 - 0.5, rx1, cx_y1, cx_z1)
        px0, px1 = sorted((sgn * (r_out - 0.5), sgn * pad_out))
        for i in (1, 2):
            by = float(p[f"subframe_bolt_y{i}"])
            add_box(
                f"Floor pad {side}{i}",
                px0,
                by - pad_w / 2,
                floor_z,
                px1,
                by + pad_w / 2,
                floor_z + pad_h,
            )
        sx0, sx1 = sorted((sgn * sp_in, sgn * sp_out))
        add_box(f"Inner spine {side}", sx0, sp_y0, cx_z0, sx1, cx_y0 + 1.0, sp_z1)

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        plane = frame(p, side)
        n = plane[:3, 2]
        for name, ex, ey, kind in SUBFRAME_EARS[side]:
            pad_name = f"Mount pad {side} {name}"
            commands.append(
                command(
                    "solid.box",
                    name=pad_name,
                    body_name=pad_name,
                    corner=[ex - ear_w / 2, ey - ear_w / 2, -depth - pad_t],
                    length=ear_w,
                    width=ear_w,
                    height=pad_t,
                )
            )
            commands.append(
                command(
                    "solid.move",
                    bodies=[pad_name],
                    matrix=plane.tolist(),
                    name=f"Place {pad_name}",
                )
            )
            pb = plane @ [ex, ey, -depth, 1.0]
            px, py, pz = float(pb[0]), float(pb[1]), float(pb[2])
            if kind == "rail":
                x0, x1 = sorted((sgn * r_in, sgn * r_out))
                y0, y1 = py - 4.0, py + 4.0
                z0 = r_z1 - 1.0
            elif kind == "crossbar":
                x0, x1 = px - 4.0, px + 4.0
                y0, y1 = py - 4.0, py + 4.0
                add_box(
                    f"Rear tongue {side}",
                    px - 5.0,
                    min(y0, cx_y0),
                    cx_z0,
                    px + 5.0,
                    cx_y0 + 1.0,
                    cx_z1 - 0.5,
                )
                z0 = cx_z0 + 1.0
            else:
                x0, x1 = px - 4.0, px + 4.0
                y0, y1 = py - 4.0, py + 4.0
                ax0, ax1 = sorted((sgn * sp_in, px + sgn * 4.5))
                add_box(
                    f"Front arm {side}",
                    ax0,
                    y0 - 0.5,
                    cx_z0,
                    ax1,
                    y1 + 0.5,
                    sp_z1,
                )
                z0 = cx_z0 + 1.0
            # Stop the vertical post 0.5 mm below the tilted pad's lowest corner
            # over the post XY box so it never pokes above the carrier seat plane.
            plane_zs = [
                pz - (n[0] * (cx - px) + n[1] * (cy - py)) / n[2]
                for cx in (x0, x1)
                for cy in (y0, y1)
            ]
            z1 = min(plane_zs) - 0.5
            add_box(f"Post {side} {name}", x0, y0, z0, x1, y1, z1)
            commands.append(
                command(
                    "solid.combine",
                    target=body,
                    tools=[pad_name],
                    operation="join",
                    name=f"Join {pad_name}",
                )
            )

    pin_names = [f"controls_subframe_{s}_{i}" for s in ("l", "r") for i in (1, 2)] + [
        f"sub_ins_{s}_{i}" for s in SUBFRAME_EARS for i in range(len(SUBFRAME_EARS[s]))
    ]
    commands.append(
        command(
            "solid.combine",
            target=body,
            keep_tools=True,
            tools=pin_names,
            operation="cut",
            name="Through scaffold mounting pins",
        )
    )
    # F3: M3x4.0 heat-set insert pockets from underside of the 4 floor pads
    for side, sgn in (("l", -1.0), ("r", 1.0)):
        for i in (1, 2):
            commands.append(
                command(
                    "solid.cylinder",
                    name=f"Floor pad insert {side}{i}",
                    base=[
                        sgn * float(p["subframe_bolt_x"]),
                        float(p[f"subframe_bolt_y{i}"]),
                        floor_z - 0.1,
                    ],
                    diameter="controls.subframe_insert_d",
                    height="controls.subframe_insert_depth + 0.1 mm",
                    operation="cut",
                    participants=[body],
                )
            )
    return commands


def build(p, out):
    parts = {"carrier_" + s.lower(): carrier(p, s) for s in STATIONS}
    parts["subframe"] = subframe(p)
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

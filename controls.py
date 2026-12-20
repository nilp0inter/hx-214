"""Keyboard frames and carrier tools, in the stowed chassis coordinate system."""

from collections.abc import Iterator
from typing import Any

import numpy as np
from scipy.spatial.transform import Rotation

import keyboard_stock
from solidcraft import cmd as command

DEFAULTS = keyboard_stock.DEFAULTS

# UHK insert and cable stations in the manufacturer's local planes.
STATIONS = {
    "L": [(-60, -35.1), (-60, 19.9), (36, -58.6), (34, 42.4)],
    "R": [(69.4, -35.1), (69.4, 23.9), (-45.6, -58.6), (-33.6, 42.4)],
}
# Carrier mounting stations (name, local x, local y, supporting span).
SUBFRAME_EARS = {
    "L": [
        ("front_out", -86.5, -54.5, "rail"),  # clear the P1 rail plate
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


def _sign(side):
    return -1.0 if side.upper() == "L" else 1.0


def _interval(sign, a, b):
    return tuple(sorted((sign * a, sign * b)))


def _box(name, corner, size, body=None, operation=None):
    corner = np.asarray(corner, dtype=float).tolist()
    size = np.asarray(size, dtype=float).tolist()
    params: dict[str, object] = {
        "corner": corner,
        "length": size[0],
        "width": size[1],
        "height": size[2],
    }
    if body is not None:
        params["body_name"] = body
    if operation is not None:
        params.update(operation)
    return command("solid.box", name=name, **params)


def _join_box(body, name, corner, size):
    return _box(
        name,
        corner,
        size,
        operation={"operation": "join", "participants": [body]},
    )


def _cut_box(body, name, corner, size):
    return _box(
        name,
        corner,
        size,
        operation={"operation": "cut", "participants": [body]},
    )


def _cylinder(name, base, diameter, height, axis=(0, 0, 1), body=None):
    params: dict[str, object] = {
        "base": np.asarray(base, dtype=float).tolist(),
        "axis": np.asarray(axis, dtype=float).tolist(),
        "diameter": diameter if isinstance(diameter, str) else float(diameter),
        "height": float(height),
    }
    if body is not None:
        params["body_name"] = body
    return command("solid.cylinder", name=name, **params)


def _cut_tools(body, tools):
    return command(
        "solid.combine",
        target=body,
        keep_tools=True,
        tools=tools,
        operation="cut",
        name=f"Cut {tools[0]}",
    )


def _rear_z(p):
    return p["rear_screw_z"]


def _mounts(p) -> list[dict[str, Any]]:
    """Derived carrier-adapter datums; all moving axes follow deck pitch."""
    result: list[dict[str, Any]] = []
    depth = p["carrier_depth"]
    for side in ("L", "R"):
        sign = _sign(side)
        plane = frame(p, side)
        for index, (name, ex, ey, kind) in enumerate(SUBFRAME_EARS[side]):
            stem = f"keyboard_adapter_{side.lower()}_{name}"
            seat = (plane @ [ex, ey, -depth, 1])[:3]
            pad = (plane @ [ex, ey, -depth - p["adapter_pad_t"] / 2, 1])[:3]
            if kind == "crossbar":
                foot = np.array(
                    [
                        seat[0] + sign * p["adapter_rear_screw_offset"],
                        p["rear_span_y0"] - p["adapter_foot_t"] / 2,
                        _rear_z(p),
                    ]
                )
                span_z0 = p["rear_span_z0"]
                span_t = p["rear_span_t"]
                web_z0 = p["adapter_rear_web_z0"]
                web_z1 = p["adapter_rear_web_z1"]
                x_bounds = (-p["rear_span_x"], p["rear_span_x"])
            else:
                foot = (plane @ [ex, ey + p["adapter_foot_offset"], -depth, 1])[:3]
                if kind == "rail":
                    foot[0] += sign * p["adapter_foot_outboard"]
                    span_z0 = p["side_span_z0"]
                    span_t = p["side_span_t"]
                    web_z1 = p["adapter_side_web_z1"]
                    x_bounds = _interval(
                        sign, p["side_span_x_in"], p["side_span_x_out"]
                    )
                else:
                    foot[0] -= sign * p["adapter_foot_outboard"]
                    span_z0 = p["inner_span_z0"]
                    span_t = p["inner_span_t"]
                    web_z1 = p["adapter_inner_web_z1"]
                    x_bounds = _interval(sign, p["inner_span_x0"], p["inner_span_x1"])
                foot[2] = span_z0 + span_t + p["adapter_foot_t"] / 2
                web_z0 = span_z0 + span_t
            result.append(
                {
                    "stem": stem,
                    "side": side,
                    "index": index,
                    "name": name,
                    "kind": kind,
                    "plane": plane,
                    "ex": ex,
                    "ey": ey,
                    "seat": seat,
                    "pad": pad,
                    "foot": foot,
                    "span_z0": span_z0,
                    "span_t": span_t,
                    "web_z0": web_z0,
                    "web_z1": web_z1,
                    "x_bounds": x_bounds,
                }
            )
    return result


def _floor_stations(p) -> Iterator[dict[str, Any]]:
    floor_z = p["base_z"] + p["floor_t"]
    for side in ("l", "r"):
        sign = _sign(side)
        for index in (1, 2):
            yield {
                "stem": f"keyboard_floor_adapter_{side}_{index}",
                "side": side,
                "index": index,
                "x": sign * p["subframe_bolt_x"],
                "y": p[f"subframe_bolt_y{index}"],
                "floor_z": floor_z,
            }


def _rear_risers(p) -> Iterator[dict[str, Any]]:
    for side in ("l", "r"):
        sign = _sign(side)
        yield {
            "stem": f"keyboard_rear_riser_{side}",
            "side": side,
            "x": sign * p["rear_riser_screw_x"],
            "y": p["rear_riser_screw_y"],
        }


def _inner_joins(p) -> Iterator[dict[str, Any]]:
    for side in ("l", "r"):
        sign = _sign(side)
        yield {
            "stem": f"keyboard_inner_join_{side}",
            "side": side,
            "x": sign * p["inner_join_screw_x"],
            "y": p["inner_join_screw_y"],
            "rear_x": sign * p["inner_join_rear_screw_x"],
        }


def _vertical_pins(stem, x, y, span_z0, span_t, adapter_z1):
    support_z1 = span_z0 + span_t
    return [
        _cylinder(
            stem + "_clear",
            [x, y, support_z1 - 0.1],
            "controls.subframe_bolt_d",
            adapter_z1 - support_z1 + 0.2,
            body=stem + "_clear",
        ),
        _cylinder(
            stem + "_tap",
            [x, y, span_z0 - 0.1],
            "controls.tap_d",
            span_t + 0.2,
            body=stem + "_tap",
        ),
    ]


def _rear_pins(stem, x, z, p):
    foot_y0 = p["rear_span_y0"] - p["adapter_foot_t"]
    return [
        _cylinder(
            stem + "_clear",
            [x, foot_y0 - 0.1, z],
            "controls.subframe_bolt_d",
            p["adapter_foot_t"] + 0.2,
            axis=(0, 1, 0),
            body=stem + "_clear",
        ),
        _cylinder(
            stem + "_tap",
            [x, p["rear_span_y0"] - 0.1, z],
            "controls.tap_d",
            p["rear_span_t"] + 0.2,
            axis=(0, 1, 0),
            body=stem + "_tap",
        ),
    ]


def pins(p):
    tools = []
    for side, stations in STATIONS.items():
        plane = frame(p, side)
        for i, (x, y) in enumerate(stations):
            base = plane @ [x, y, -p["carrier_depth"] - 1, 1]
            tools.append(
                command(
                    "solid.cylinder",
                    name=f"{side} mount {i + 1}",
                    body_name=f"axis_{side}_{i}",
                    axis=plane[:3, 2].tolist(),
                    base=base[:3].tolist(),
                    diameter="controls.insert_clearance",
                    height="controls.carrier_plate_t + 2 mm",
                )
            )
        for i, (name, ex, ey, _) in enumerate(SUBFRAME_EARS[side]):
            ear_base = plane @ [ex, ey, -p["carrier_depth"] - 0.5, 1]
            tools.append(
                command(
                    "solid.cylinder",
                    name=f"{side} carrier ear {name}",
                    body_name=f"sub_ear_{side}_{i}",
                    axis=plane[:3, 2].tolist(),
                    base=ear_base[:3].tolist(),
                    diameter="controls.subframe_bolt_d",
                    height="controls.carrier_plate_t + 1 mm",
                )
            )
            ins_depth = p["subframe_insert_depth"]
            ins_base = plane @ [ex, ey, -p["carrier_depth"] - ins_depth, 1]
            tools.append(
                command(
                    "solid.cylinder",
                    name=f"{side} adapter insert {name}",
                    body_name=f"sub_ins_{side}_{i}",
                    axis=plane[:3, 2].tolist(),
                    base=ins_base[:3].tolist(),
                    diameter="controls.subframe_insert_d",
                    height="controls.subframe_insert_depth + 0.5 mm",
                )
            )
    for datum in _mounts(p):
        if datum["kind"] == "crossbar":
            tools.extend(_rear_pins(datum["stem"], datum["foot"][0], _rear_z(p), p))
        else:
            tools.extend(
                _vertical_pins(
                    datum["stem"],
                    datum["foot"][0],
                    datum["foot"][1],
                    datum["span_z0"],
                    datum["span_t"],
                    datum["web_z1"],
                )
            )
    for station in _floor_stations(p):
        stem = station["stem"]
        x, y = station["x"], station["y"]
        tools.extend(
            [
                _cylinder(
                    stem + "_span_clear",
                    [x, y, p["side_span_z0"] - 0.1],
                    "controls.subframe_bolt_d",
                    p["side_span_t"] + 0.2,
                    body=stem + "_span_clear",
                ),
                _cylinder(
                    stem + "_pilot",
                    [x, y, station["floor_z"] - 0.1],
                    "controls.subframe_bolt_d",
                    p["side_span_z0"] - station["floor_z"] + 0.2,
                    body=stem + "_pilot",
                ),
                _cylinder(
                    stem + "_insert",
                    [x, y, station["floor_z"] - 0.1],
                    "controls.subframe_insert_d",
                    p["subframe_insert_depth"] + 0.2,
                    body=stem + "_insert",
                ),
            ]
        )
    for station in _rear_risers(p):
        tools.extend(
            _vertical_pins(
                station["stem"] + "_bottom",
                station["x"],
                station["y"],
                p["side_span_z0"],
                p["side_span_t"],
                p["side_span_z0"] + p["side_span_t"] + p["adapter_foot_t"],
            )
        )
        tools.extend(_rear_pins(station["stem"] + "_rear", station["x"], _rear_z(p), p))
    for station in _inner_joins(p):
        tools.extend(
            _vertical_pins(
                station["stem"] + "_bottom",
                station["x"],
                station["y"],
                p["inner_span_z0"],
                p["inner_span_t"],
                p["inner_span_z0"] + p["inner_span_t"] + p["adapter_foot_t"],
            )
        )
        tools.extend(
            _rear_pins(station["stem"] + "_rear", station["rear_x"], _rear_z(p), p)
        )
    return tools


def carrier(p, side):
    """Flat laser-cut carrier; the former tray pocket and rim are deleted."""
    body = "carrier_" + side.lower()
    width = p[body]
    length = p["carrier_span"]
    depth = p["carrier_depth"]
    thickness = p["carrier_plate_t"]
    commands = []

    def rounded(name, x, y, z, w, d, h, radius):
        commands.append(_box(name, [x, y, z], [w, d, h], body=name))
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

    rounded(
        body,
        -width / 2,
        -length / 2,
        -depth,
        width,
        length,
        thickness,
        "corner_r",
    )
    x, y, w, d = PORTS[side]
    rounded(
        "module_port",
        x,
        y,
        -depth - 1,
        w,
        d,
        thickness + 2,
        "port_r",
    )
    ear_w = p["subframe_ear_w"]
    ear_ov = p["subframe_ear_overlap"]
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
            _join_box(
                body,
                f"Mount ear {name}",
                [x0, y0, -depth],
                [x1 - x0, y1 - y0, thickness],
            )
        )
    commands.append(
        command(
            "solid.cylinder",
            name="Harness passage",
            base=[12 if side == "L" else -12, 47, -depth - 1],
            height=thickness + 2,
            diameter="controls.harness_d",
            operation="cut",
            participants=[body],
        )
    )
    # Laser-cut through window over the Duo lid; no blind milling operation.
    rx0, rx1 = (-60.0, 10.0) if side == "L" else (-10.0, 60.0)
    rounded(
        "lid_window",
        rx0,
        -66.0,
        -depth - 1,
        rx1 - rx0,
        21.0,
        thickness + 2,
        "lid_window_r",
    )
    plane = frame(p, side)
    commands.append(
        command(
            "solid.move", bodies=[body], matrix=plane.tolist(), name="Carrier datum"
        )
    )
    commands.append(
        _cut_tools(
            body,
            [f"axis_{side}_{i}" for i in range(len(STATIONS[side]))]
            + [f"sub_ear_{side}_{i}" for i in range(len(SUBFRAME_EARS[side]))],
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


def _centered_interval(center, width, bounds):
    return (
        max(center - width / 2, bounds[0]),
        min(center + width / 2, bounds[1]),
    )


def _web_interval(datum, p):
    pad, foot = datum["pad"], datum["foot"]
    margin = p["adapter_web_margin"]
    x0 = max(min(pad[0], foot[0]) - margin, datum["x_bounds"][0])
    x1 = min(max(pad[0], foot[0]) + margin, datum["x_bounds"][1])
    y0 = min(pad[1], foot[1]) - margin
    y1 = max(pad[1], foot[1]) + margin
    if datum["kind"] == "crossbar":
        y1 = min(y1, p["rear_span_y0"])
    return x0, x1, y0, y1


def _cut_cylinder(body, name, base, diameter, height, axis=(0, 0, 1)):
    return command(
        "solid.cylinder",
        name=name,
        base=np.asarray(base, dtype=float).tolist(),
        axis=list(axis),
        diameter=diameter,
        height=float(height),
        operation="cut",
        participants=[body],
    )


def _countersink(body, name, base, axis):
    return command(
        "solid.cone",
        name=name,
        base=np.asarray(base, dtype=float).tolist(),
        axis=list(axis),
        diameter="controls.csk_d",
        top_diameter="controls.subframe_bolt_d",
        height="controls.csk_h",
        operation="cut",
        participants=[body],
    )


def _counterbore(body, name, base, axis):
    return command(
        "solid.cylinder",
        name=name,
        base=np.asarray(base, dtype=float).tolist(),
        axis=list(axis),
        diameter="controls.rear_cbore_d",
        height="controls.rear_cbore_depth",
        operation="cut",
        participants=[body],
    )


def side_span(p, side):
    stem = f"keyboard_span_{side}"
    sign = _sign(side)
    x0, x1 = _interval(sign, p["side_span_x_in"], p["side_span_x_out"])
    z0 = p["side_span_z0"]
    commands = [
        _box(
            stem,
            [x0, p["side_span_y0"], z0],
            [
                x1 - x0,
                p["side_span_y1"] - p["side_span_y0"],
                p["side_span_t"],
            ],
            body=stem,
        )
    ]
    tools = []
    for station in _floor_stations(p):
        if station["side"] != side:
            continue
        tools.append(station["stem"] + "_span_clear")
        commands.append(
            _countersink(
                stem,
                f"Floor countersink {station['index']}",
                [station["x"], station["y"], z0 + p["side_span_t"]],
                (0, 0, -1),
            )
        )
    for datum in _mounts(p):
        if datum["side"].lower() == side and datum["kind"] == "rail":
            tools.append(datum["stem"] + "_tap")
    for station in _rear_risers(p):
        if station["side"] == side:
            tools.append(station["stem"] + "_bottom_tap")
    commands.insert(1, _cut_tools(stem, tools))
    return commands


def rear_span(p):
    body = "Subframe"
    half_x = p["rear_span_x"]
    commands = [
        _box(
            "Rear flat span",
            [-half_x, p["rear_span_y0"], p["rear_span_z0"]],
            [
                2 * half_x,
                p["rear_span_t"],
                p["rear_span_z1"] - p["rear_span_z0"],
            ],
            body=body,
        )
    ]
    tools = [
        datum["stem"] + "_tap" for datum in _mounts(p) if datum["kind"] == "crossbar"
    ]
    tools += [station["stem"] + "_rear_tap" for station in _rear_risers(p)]
    tools += [station["stem"] + "_rear_tap" for station in _inner_joins(p)]
    commands.append(_cut_tools(body, tools))
    return commands


def inner_span(p, side):
    stem = f"keyboard_inner_span_{side}"
    sign = _sign(side)
    x0, x1 = _interval(sign, p["inner_span_x0"], p["inner_span_x1"])
    commands = [
        _box(
            stem,
            [x0, p["inner_span_y0"], p["inner_span_z0"]],
            [
                x1 - x0,
                p["inner_span_y1"] - p["inner_span_y0"],
                p["inner_span_t"],
            ],
            body=stem,
        )
    ]
    tools = [
        datum["stem"] + "_tap"
        for datum in _mounts(p)
        if datum["side"].lower() == side and datum["kind"] == "spine"
    ]
    tools += [
        station["stem"] + "_bottom_tap"
        for station in _inner_joins(p)
        if station["side"] == side
    ]
    commands.append(_cut_tools(stem, tools))
    return commands


def floor_adapter(p, station):
    stem = station["stem"]
    sign = _sign(station["side"])
    x0, x1 = _interval(sign, p["floor_adapter_x0"], p["floor_adapter_x1"])
    y0 = station["y"] - p["floor_adapter_yw"] / 2
    z0 = station["floor_z"]
    z1 = p["side_span_z0"]
    commands = [
        _box(
            stem,
            [x0, y0, z0],
            [x1 - x0, p["floor_adapter_yw"], z1 - z0],
            body=stem,
        ),
        _cut_tools(stem, [stem + "_insert"]),
        _cut_tools(stem, [stem + "_pilot"]),
    ]
    trap = p["floor_nut_trap"]
    trap_y0 = station["y"] - trap / 2
    trap_y1 = station["y"] + p["floor_adapter_yw"] / 2 + 0.1
    trap_z1 = z1 - p["floor_nut_shoulder"]
    commands.append(
        _cut_box(
            stem,
            "Side-loaded captive square nut trap",
            [station["x"] - trap / 2, trap_y0, trap_z1 - p["floor_nut_trap_depth"]],
            [trap, trap_y1 - trap_y0, p["floor_nut_trap_depth"]],
        )
    )
    return commands


def rear_riser(p, station):
    stem = station["stem"]
    sign = _sign(station["side"])
    x0, x1 = _interval(sign, p["rear_riser_x0"], p["rear_riser_x1"])
    side_z1 = p["side_span_z0"] + p["side_span_t"]
    foot_y0 = p["rear_span_y0"] - p["adapter_foot_t"]
    foot_y1 = foot_y0 + 0.5
    commands = [
        _box(
            stem,
            [x0, p["rear_riser_foot_y0"], side_z1],
            [x1 - x0, foot_y1 - p["rear_riser_foot_y0"], p["adapter_foot_t"]],
            body=stem,
        ),
        _join_box(
            stem,
            "Rear riser web",
            [x0, foot_y0, side_z1],
            [x1 - x0, p["adapter_foot_t"], p["adapter_rear_z1"] - side_z1],
        ),
        _cut_tools(stem, [stem + "_bottom_clear", stem + "_rear_clear"]),
        _countersink(
            stem,
            "Bottom countersink",
            [station["x"], station["y"], side_z1 + p["adapter_foot_t"]],
            (0, 0, -1),
        ),
        _counterbore(
            stem,
            "Rear counterbore",
            [station["x"], foot_y0, _rear_z(p)],
            (0, 1, 0),
        ),
    ]
    return commands


def inner_join(p, station):
    stem = station["stem"]
    sign = _sign(station["side"])
    x0, x1 = _interval(sign, p["inner_join_x0"], p["inner_join_x1"])
    fx0, fx1 = _interval(sign, p["inner_join_x0"], p["inner_join_foot_x1"])
    inner_z1 = p["inner_span_z0"] + p["inner_span_t"]
    foot_y0 = p["rear_span_y0"] - p["adapter_foot_t"]
    foot_y1 = foot_y0 + 0.5
    commands = [
        _box(
            stem,
            [fx0, p["inner_join_foot_y0"], inner_z1],
            [
                fx1 - fx0,
                foot_y1 - p["inner_join_foot_y0"],
                p["adapter_foot_t"],
            ],
            body=stem,
        ),
        _join_box(
            stem,
            "Inner joint riser",
            [x0, foot_y0, p["rear_span_z0"]],
            [
                x1 - x0,
                p["adapter_foot_t"],
                p["adapter_rear_z1"] - p["rear_span_z0"],
            ],
        ),
        _cut_tools(stem, [stem + "_bottom_clear", stem + "_rear_clear"]),
        _countersink(
            stem,
            "Bottom countersink",
            [station["x"], station["y"], inner_z1 + p["adapter_foot_t"]],
            (0, 0, -1),
        ),
        _counterbore(
            stem,
            "Rear counterbore",
            [station["rear_x"], foot_y0, _rear_z(p)],
            (0, 1, 0),
        ),
    ]
    return commands


def carrier_adapter(p, datum):
    """One printable angled seat, separately bolted to its flat span."""
    stem = datum["stem"]
    plane = datum["plane"]
    ex, ey = datum["ex"], datum["ey"]
    pad_w = p["subframe_ear_w"]
    commands = [
        _box(
            stem,
            [
                ex - pad_w / 2,
                ey - pad_w / 2,
                -p["carrier_depth"] - p["adapter_pad_t"],
            ],
            [pad_w, pad_w, p["adapter_pad_t"]],
            body=stem,
        ),
        command(
            "solid.move",
            bodies=[stem],
            matrix=plane.tolist(),
            name="Carrier adapter datum",
        ),
    ]
    wx0, wx1, wy0, wy1 = _web_interval(datum, p)
    if datum["kind"] == "crossbar":
        foot_w = p["adapter_rear_foot_w"]
        fx0, fx1 = _centered_interval(datum["foot"][0], foot_w, datum["x_bounds"])
        foot_y0 = p["rear_span_y0"] - p["adapter_foot_t"]
        commands.append(
            _join_box(
                stem,
                "Rear bolted foot",
                [fx0, foot_y0, p["rear_span_z0"]],
                [
                    fx1 - fx0,
                    p["adapter_foot_t"],
                    p["adapter_rear_z1"] - p["rear_span_z0"],
                ],
            )
        )
    else:
        fx0, fx1 = _centered_interval(
            datum["foot"][0], p["adapter_foot_w"], datum["x_bounds"]
        )
        fy0 = datum["foot"][1] - p["adapter_foot_d"] / 2
        support_z1 = datum["span_z0"] + datum["span_t"]
        commands.append(
            _join_box(
                stem,
                "Span bolted foot",
                [fx0, fy0, support_z1],
                [
                    fx1 - fx0,
                    p["adapter_foot_d"],
                    p["adapter_foot_t"],
                ],
            )
        )
    commands.extend(
        [
            _join_box(
                stem,
                "Adapter web",
                [wx0, wy0, datum["web_z0"]],
                [wx1 - wx0, wy1 - wy0, datum["web_z1"] - datum["web_z0"]],
            ),
            _cut_tools(stem, [f"sub_ins_{datum['side']}_{datum['index']}"]),
            _cut_tools(stem, [stem + "_clear"]),
        ]
    )
    if datum["kind"] == "crossbar":
        foot_y0 = p["rear_span_y0"] - p["adapter_foot_t"]
        commands.extend(
            [
                _cut_cylinder(
                    stem,
                    "Rear driver access",
                    [datum["foot"][0], wy0 - 0.1, _rear_z(p)],
                    "controls.rear_cbore_d",
                    foot_y0 - wy0 + 0.2,
                    axis=(0, 1, 0),
                ),
                _counterbore(
                    stem,
                    "Rear counterbore",
                    [datum["foot"][0], foot_y0, _rear_z(p)],
                    (0, 1, 0),
                ),
            ]
        )
    else:
        support_z1 = datum["span_z0"] + datum["span_t"]
        foot_z1 = support_z1 + p["adapter_foot_t"]
        if datum["web_z1"] > foot_z1:
            commands.append(
                _cut_cylinder(
                    stem,
                    "Vertical driver access",
                    [datum["foot"][0], datum["foot"][1], foot_z1],
                    "controls.csk_d",
                    datum["web_z1"] - foot_z1 + 0.1,
                )
            )
        commands.append(
            _countersink(
                stem,
                "Span countersink",
                [datum["foot"][0], datum["foot"][1], foot_z1],
                (0, 0, -1),
            )
        )
    return commands


def build(p, out):
    parts = {"carrier_" + s.lower(): carrier(p, s) for s in STATIONS}
    parts["subframe"] = rear_span(p)
    for side in ("l", "r"):
        parts[f"keyboard_span_{side}"] = side_span(p, side)
        parts[f"keyboard_inner_span_{side}"] = inner_span(p, side)
    for station in _floor_stations(p):
        parts[station["stem"]] = floor_adapter(p, station)
    for station in _rear_risers(p):
        parts[station["stem"]] = rear_riser(p, station)
    for station in _inner_joins(p):
        parts[station["stem"]] = inner_join(p, station)
    for datum in _mounts(p):
        parts[datum["stem"]] = carrier_adapter(p, datum)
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

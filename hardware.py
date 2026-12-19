"""Off-the-shelf hardware. Dimensions here belong only to the stock items."""

import math

from solidcraft import cmd

DUO_WIDTH = 313.5
DUO_DEPTH = 217.9
DUO_FRONT = 81
DUO_BOTTOM = 16
LOWER_T = 10.5
GAP = 0.2
LID_T = 5.1
LID_STEP = 1
LID_AXIS = (DUO_FRONT + DUO_DEPTH - LID_STEP / 2, DUO_BOTTOM + LOWER_T + GAP / 2)


def duo(upper):
    body = "Duo lid" if upper else "Duo base"
    d = DUO_DEPTH - (LID_STEP if upper else 0)
    t = LID_T if upper else LOWER_T
    bottom = DUO_BOTTOM + (LOWER_T + GAP if upper else 0)
    y = DUO_FRONT + d / 2
    z = bottom + t / 2
    commands = [
        cmd(
            "solid.box",
            name=body,
            body_name=body,
            center=[0, y, z],
            length=DUO_WIDTH,
            width=d,
            height=t,
        ),
        cmd(
            "solid.fillet",
            body=body,
            name="Chassis corners",
            radius=5,
            edges=[
                [x, b, z]
                for x in (-DUO_WIDTH / 2, DUO_WIDTH / 2)
                for b in (DUO_FRONT, DUO_FRONT + d)
            ],
        ),
    ]

    def inset(name, face, height, w, h):
        commands.append(
            cmd(
                "solid.box",
                name=name + " bed",
                center=[0, y, face],
                length=w,
                width=h,
                height=2 * abs(height),
                operation="cut",
                participants=[body],
            )
        )
        commands.append(
            cmd(
                "solid.box",
                name=name,
                body_name=name,
                center=[0, y, face + height / 2],
                length=w - 0.2,
                width=h - 0.2,
                height=abs(height),
            )
        )
        commands.append(cmd("appearance.assign", bodies=[name], color="#151820"))

    inset(
        "Upper OLED" if upper else "Lower OLED",
        bottom if upper else bottom + t,
        0.6 if upper else -0.6,
        301.7481969042093,
        188.6676230651308,
    )
    if upper:
        inset("Duo cover", bottom + t, -0.2, 292, 195)
    return commands


KEY_GEOMETRY = {"yk_t_l": 3.8, "yk_t_r": 4.0, "yk_eye": 60, "yk_top": -1.32}


def key_frames(offset):
    import numpy as np

    a = math.radians(62.2)
    s, c = math.sin(a), math.cos(a)
    frames = {}
    for side, sign in [("L", -1), ("R", 1)]:
        frame = np.array(
            [
                [sign, 0, 0, 0],
                [0, sign * c, -s, 28.7],
                [0, sign * s, c, 51.15],
                [0, 0, 0, 1],
            ]
        )
        frame[:3, 3] += frame[:3, :3] @ [offset, -sign * 3.6677, -0.012]
        frames[side] = frame
    return frames


def key_pins(p, prefix):
    # Different device thicknesses, coplanar touch surfaces.
    result = []
    for side in "LR":
        frame = p["yk_frames"][side]
        pos = frame @ [p["yk_eye"], 0, p["yk_top"] - p["yk_t_" + side.lower()], 1]
        result.append(
            cmd(
                "solid.cylinder",
                name="M3 " + side,
                body_name=prefix + "_eye_" + side,
                base=pos[:3].tolist(),
                axis=frame[:3, 2].tolist(),
                diameter=prefix + ".bolt_clearance",
                height=10,
            )
        )
    return result


def keys(p):
    devices = {}
    for side, sign in [("L", -1), ("R", 1)]:
        paths = sorted((p["library"] / "keys").glob(f"*-{side}.step"))
        devices["yubikey_" + side.lower()] = [
            cmd(
                "file.insert_step",
                path=str(path),
                name=path.stem,
                flatten=True,
                translate=[sign * p["yk_offset"], 0, 0],
            )
            for path in paths
        ]
    return devices

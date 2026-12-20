"""Native joints at the hardware axes. Stowed is the zero configuration."""

from collections import defaultdict
from math import cos, degrees, hypot, radians, sin

from scipy.optimize import root

import deployment
import front
import pivot_stock
import slide_stock
from hardware import DUO_BOTTOM, DUO_FRONT, LID_AXIS, LOWER_T
from solidcraft import cmd


def joint(name, kind, a, b, point, z, limits, x=None):
    frame = {"point": point, "z": z}
    if x is not None:
        frame["x"] = x
    return cmd(
        "joint.create",
        name=name,
        type=kind,
        a={"occurrence": a, **frame},
        b={"occurrence": b, **frame},
        flip=True,
        limits=limits,
        quiet=True,
    )


def handle(chassis, p):
    grip = "hb101_handle:1"
    f = front.DEFAULTS
    height = (
        p["base_z"]
        + p["floor_t"]
        + p["guide_height"]
        + f["plate_t"]
        + f["arm_clearance"]
        + f["arm_t"] / 2
    )
    ops = [
        joint(
            "Handle_Slide",
            "slider",
            chassis,
            grip,
            [0, p["bay_d"] / 2, height],
            [0, -1, 0],
            [[0, f["stroke"]]],
        )
    ]
    for side, sign in [("l", -1), ("r", 1)]:
        arm = f"hb101_arm_{side}:1"
        ops.append(
            joint(
                "Handle_Pin_" + side,
                "revolute",
                grip,
                arm,
                [sign * p["grip_axis"], f["bore_y"], height],
                [0, 0, 1],
                [None],
            )
        )
    for side, sign in [("l", -1), ("r", 1)]:
        dx = sign * (f["slot_x2"] - f["pin_x"])
        dy = f["slot_y2"] - f["pin_y"]
        length = hypot(dx, dy)
        ops.append(
            joint(
                "Cam_Slot_" + side,
                "pin_slot",
                chassis,
                f"hb101_arm_{side}:1",
                [sign * f["pin_x"], f["pin_y"], height],
                [0, 0, 1],
                [None, [0, length]],
                x=[dx / length, dy / length, 0],
            )
        )
    ops.append(
        cmd(
            "joint.rigid_group",
            occurrences=[
                grip,
                "hb101_pivot_pin_l:1",
                "hb101_pivot_pin_r:1",
                "hb101_pivot_eclip_l:1",
                "hb101_pivot_eclip_r:1",
            ],
        )
    )
    for side in ("l", "r"):
        ops.append(
            cmd(
                "joint.rigid_group",
                occurrences=[f"hb101_arm_{side}:1", f"hb101_cam_screw_{side}:1"],
            )
        )
    ops.append(
        cmd(
            "motion.study",
            name="Handle",
            steps=40,
            keys=[
                {
                    "joint": "Handle_Slide",
                    "points": [[0, 0], [20, f["stroke"]], [40, 0]],
                }
            ],
        )
    )
    return ops


def dock_angles(p, d, travel):
    # Solve the two link rotations at full extension. Seat the lower edge
    # on the sill, with the base centre plane midway between the lips.
    dy = d["oem_hinge_y"] - p["pivot_y"]
    dz = d["oem_hinge_z"] - p["pivot_z"]
    front = DUO_FRONT - d["oem_hinge_y"]
    bottom = DUO_BOTTOM - d["oem_hinge_z"]
    slot = (
        d["lip_front_cy"]
        + d["lip_front_d"] / 2
        + d["lip_rear_cy"]
        - d["lip_rear_d"] / 2
    ) / 2
    seat = d["sill_cz"] + d["sill_h"] / 2

    def error(q):
        a, b = q
        y = p["pivot_y"] + travel + d["stage2_stroke"] + dy * cos(a) - dz * sin(a)
        z = p["pivot_z"] + dy * sin(a) + dz * cos(a)
        return (
            y + front * cos(b) - (bottom + LOWER_T / 2) * sin(b) - slot,
            z + front * sin(b) + bottom * cos(b) - seat,
        )

    solution = root(error, [radians(103), radians(62)])
    if not solution.success or max(abs(v) for v in solution.fun) > 1e-5:
        raise ValueError("The stand cannot reach the dock")
    a, b = solution.x
    return degrees(a), degrees(b - a)


def mechanism(parts, p):
    groups = {
        **deployment.GROUPS,
        **slide_stock.GROUPS,
        **pivot_stock.GROUPS,
        "duo_base": 4,
        "duo_lid": 5,
    }
    members = defaultdict(list)
    for part in parts:
        if part.stem.startswith(
            ("hb101_handle", "hb101_arm_", "hb101_cam_screw_", "hb101_pivot_")
        ):
            continue
        members[groups.get(part.stem, 0)].append(part.stem + ":1")
    commands = [
        cmd("joint.rigid_group", occurrences=items)
        for items in members.values()
        if len(items) > 1
    ]
    fixed, drawer, shuttle, stand, laptop, lid = (members[i][0] for i in range(6))
    commands.extend(handle(fixed, p))
    d = {**p, **deployment.DEFAULTS}
    px = [0, p["pivot_y"], p["pivot_z"]]
    oem = [0, d["oem_hinge_y"], d["oem_hinge_z"]]
    travel = p["detent_dock_y"] - p["detent_home_y"]
    lift, tilt = dock_angles(p, d, travel)
    opening = -164
    slide = [0, 1, 0]
    axis = [1, 0, 0]
    commands.extend(
        [
            joint("Drawer_Slide", "slider", fixed, drawer, px, slide, [[0, travel]]),
            joint(
                "Shuttle_travel",
                "slider",
                drawer,
                shuttle,
                px,
                slide,
                [[0, d["stage2_stroke"]]],
            ),
            joint("Link_lift", "revolute", shuttle, stand, px, axis, [[0, lift]]),
            joint("OEM_stand_hinge", "revolute", stand, laptop, oem, axis, [[-90, 0]]),
            joint(
                "Duo_Lid_Hinge",
                "revolute",
                laptop,
                lid,
                [0, *LID_AXIS],
                axis,
                [[opening, 0]],
            ),
        ]
    )

    # Raise the rear edge before the shuttle crosses the pull beam.
    # Open the stand only once the laptop has cleared the rear wall.
    def at(angle):
        return 160 + 60 * (angle - 21) / (lift - 21)

    tracks = {
        "Drawer_Slide": [(0, 0), (60, travel)],
        "Shuttle_travel": [
            (0, 0),
            (70, 0),
            (110, 60),
            (120, 68),
            (160, d["stage2_stroke"]),
        ],
        "Link_lift": [
            (0, 0),
            (60, 0),
            (70, 3.2),
            (110, 5.4),
            (120, 7),
            (160, 21),
            (220, lift),
        ],
        # Approach above the rear lip before settling on the connector.
        "OEM_stand_hinge": [
            (0, 0),
            (at(35), 0),
            (at(90), tilt),
            (217, tilt - 0.55),
            (220, tilt),
        ],
        "Duo_Lid_Hinge": [(0, 0), (220, 0), (255, opening)],
    }
    commands.append(
        cmd(
            "motion.study",
            name="Deploy",
            steps=255,
            keys=[{"joint": name, "points": points} for name, points in tracks.items()],
        )
    )
    return commands, [cmd("motion.play", study="Deploy", step=255, quiet=True)]

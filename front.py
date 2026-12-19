"""HB101 handle, swing arms and guide plates: E11 features 119-136.

The guide plates bolt onto the base's guide bosses, so their mounting holes take
their centres from p['guides'] (E11 ids 15-20, the same scaffold pin coordinates
base.py uses); the plate plane sits on the guide-boss tops and the arms sit on
the plates. The pivot bores, clevis cuts and arm bores share the grip_axis
offset from p, so pulling the handle swings both arms about the E11 pivot at
(+/- 65, 12, 15.9) while the arm pins ride the guide-plate slots.

Consumed from p: grip_axis, bolt_clearance, hnd_gap, plate_margin_out,
plate_margin_in, guides (E11 ids 15-20).
"""

from solidcraft import cmd

DEFAULTS = {
    "plate_y_front": 22.5,  # plate edge in front of the guide-boss row
    "plate_y_rear": 4,  # plate edge behind the guide-boss row
    "plate_corner_r": 2,  # guide-plate corner radius
    "plate_t": 2.2,  # guide-plate thickness
    "cam_slot_w": 4.4,  # pin-ride slot width in the guide plate
    "slot_x2": 90.78,  # pulled slot-end centre offset from X=0
    "slot_y2": 11.75,  # pulled slot-end centre along Y
    "pin_x": 112,  # arm pin offset from X=0 (slot stowed end)
    "pin_y": 24,  # arm pin along Y
    "pin_z0": 11.5,  # arm pin bottom
    "pin_h": 6.5,  # arm pin height
    "pin_d": 4,  # arm pin and pivot-bore diameter
    "arm_t": 3,  # arm thickness
    "arm_bore_r": 2.1,  # arm pivot bore radius
    "bore_y": 12,  # pivot axis along Y
    "bore_z0": 8,  # pivot bore bottom
    "bore_h": 16,  # pivot bore height
    "stroke": 42,
    "nose_r": 5,  # handle nose roll radius
    "rear_r": 2.7,  # handle rear corner radius
    "clevis_len": 19,  # clevis slot length across X
    "clevis_w": 16,  # clevis slot width across Y
    "clevis_front": 5,  # clevis slot front face along Y
}

# E11 handle cross-section, drawn on the YZ plane as (Y, Z) pairs.
HANDLE_PROFILE = [(0, 10.5), (0, 21), (19.2, 31.29), (19.2, 12.5), (4, 7.5)]

# E11 arm outlines in the XY plane, left then mirrored right.
ARM_OUTLINES = {
    "L": [
        (-117.8, 25.29),
        (-93.88, 40.5),
        (-74.76, 38.17),
        (-59.29, 10.37),
        (-66.63, 6.29),
        (-80.02, 30.35),
        (-91.92, 31.8),
        (-113.29, 18.2),
    ],
    "R": [
        (113.29, 18.2),
        (91.92, 31.8),
        (80.02, 30.35),
        (66.63, 6.29),
        (59.29, 10.37),
        (74.76, 38.17),
        (93.88, 40.5),
        (117.8, 25.29),
    ],
}


def _stations(p):
    """Guide-boss geometry the plates align to, per side: (inner, outer) boss
    centres and the plate plane height on the boss tops."""
    local = lambda key: p.get(key, DEFAULTS[key])
    out = {}
    for side, sign in (("L", -1), ("R", 1)):
        pins = sorted(
            (g for g in p["guides"][:4] if g[0] * sign > 0), key=lambda g: abs(g[0])
        )
        inner, outer = pins[0], pins[1]
        boss_y = inner[1]
        plate_z = inner[2] + inner[3]
        outer_edge = outer[0] + sign * p["plate_margin_out"]
        inner_edge = inner[0] - sign * p["plate_margin_in"]
        out[side] = {
            "sign": sign,
            "inner": inner[0],
            "outer": outer[0],
            "boss_y": boss_y,
            "plate_lo": min(outer_edge, inner_edge),
            "plate_hi": max(outer_edge, inner_edge),
            "plate_y0": boss_y - local("plate_y_front"),
            "plate_y1": boss_y + local("plate_y_rear"),
            "plate_z": plate_z,
            "arm_z": plate_z + local("plate_t"),
            "pivot_cz": plate_z + local("plate_t") + local("arm_t") / 2,
        }
    return out


def _plate(p, side):
    st = _stations(p)[side]
    sign = st["sign"]
    corner_r = p.get("plate_corner_r", DEFAULTS["plate_corner_r"])
    # Fully constrain the 12 free dofs: outline, slot and hole positions as
    # distances to the sketch origin (unsigned, geometry drawn on its side).
    dims = [
        (
            "a1.center",
            st["plate_lo"] + corner_r if sign < 0 else -(st["plate_lo"] + corner_r),
            st["plate_y0"] + corner_r,
        ),
        (
            "a3.center",
            st["plate_hi"] - corner_r if sign < 0 else -(st["plate_hi"] - corner_r),
            st["plate_y1"] - corner_r,
        ),
        ("a6.center", DEFAULTS["pin_x"], DEFAULTS["pin_y"]),
        ("a5.center", DEFAULTS["slot_x2"], DEFAULTS["slot_y2"]),
        ("c1.center", st["inner"] * sign, st["boss_y"]),
        ("c2.center", st["outer"] * sign, st["boss_y"]),
    ]
    commands = [
        cmd(
            "sketch.create",
            plane="XY",
            offset=st["plate_z"],
            name=f"Guide_Plate_{side}_Sketch",
        ),
        cmd(
            "sketch.rectangle.rounded",
            p0=[st["plate_lo"], st["plate_y0"]],
            p1=[st["plate_hi"], st["plate_y1"]],
            radius="front.plate_corner_r",
        ),
        cmd(
            "sketch.slot.center_to_center",
            p0=[sign * DEFAULTS["pin_x"], DEFAULTS["pin_y"]],
            p1=[sign * DEFAULTS["slot_x2"], DEFAULTS["slot_y2"]],
            width="front.cam_slot_w",
        ),
        cmd(
            "sketch.circle.center",
            center=[st["inner"], st["boss_y"]],
            radius="front.bolt_clearance / 2",
        ),
        cmd(
            "sketch.circle.center",
            center=[st["outer"], st["boss_y"]],
            radius="front.bolt_clearance / 2",
        ),
    ]
    for point, x, y in dims:
        commands.append(
            cmd(
                "sketch.dimension",
                entities=["origin", point],
                type="horizontal",
                value=round(abs(x), 6),
            )
        )
        commands.append(
            cmd(
                "sketch.dimension",
                entities=["origin", point],
                type="vertical",
                value=round(abs(y), 6),
            )
        )
    commands += [
        cmd("sketch.finish"),
        cmd(
            "solid.extrude",
            name=f"Guide_Plate_{side}_Body",
            body_name=f"HB101_Guide_Plate_{side}",
            distance="front.plate_t",
        ),
    ]
    return commands


def _arm(p, side):
    st = _stations(p)[side]
    sign = st["sign"]
    sx = "-" if sign < 0 else ""
    outline = [list(pt) for pt in ARM_OUTLINES[side]]
    commands = [
        cmd(
            "sketch.create",
            plane="XY",
            offset=st["arm_z"],
            name=f"HB101_Arm_{side}_Sketch",
        ),
        cmd("sketch.line", points=outline, closed=True),
        cmd(
            "sketch.circle.center",
            center=[f"{sx}front.grip_axis", "front.bore_y"],
            radius="front.arm_bore_r",
        ),
    ]
    # Fully constrain: every outline vertex as an unsigned distance to the
    # origin; the pivot bore centre is already bound to grip_axis and bore_y by
    # its expression coordinates.
    for i, (x, y) in enumerate(outline):
        commands.append(
            cmd(
                "sketch.dimension",
                entities=["origin", f"l{i + 1}.start"],
                type="horizontal",
                value=round(abs(x), 6),
            )
        )
        commands.append(
            cmd(
                "sketch.dimension",
                entities=["origin", f"l{i + 1}.start"],
                type="vertical",
                value=round(abs(y), 6),
            )
        )
    commands += [
        cmd("sketch.finish"),
        cmd(
            "solid.extrude",
            name=f"HB101_Arm_{side}_Body",
            body_name=f"HB101_Arm_{side}",
            distance="front.arm_t",
        ),
        cmd(
            "solid.cylinder",
            name=f"HB101_Arm_{side}_Pin",
            base=[f"{sx}front.pin_x", "front.pin_y", "front.pin_z0"],
            height="front.pin_h",
            diameter="front.pin_d",
            operation="join",
            participants=[f"HB101_Arm_{side}"],
        ),
    ]
    return commands


def _handle(p):
    st = _stations(p)["L"]
    body = "HB101_Handle_Grip"
    profile = [list(pt) for pt in HANDLE_PROFILE]
    commands = [
        cmd("sketch.create", plane="YZ", name="HB101_Handle_Profile_YZ"),
        cmd("sketch.line", points=profile, closed=True),
        # l1 and l3 are the two vertical profile edges; l1 lies on the sketch's
        # vertical axis (Y=0), so two axis constraints and seven dimensions
        # pin the 10 free dofs without a zero-valued dimension.
        cmd("sketch.constraint.vertical", line="l1"),
        cmd("sketch.constraint.vertical", line="l3"),
        cmd("sketch.constraint.vertical", points=["origin", "l1.start"]),
    ]
    for i, (y, z) in enumerate(profile):
        point = f"l{i + 1}.start"
        if i < 2:
            dims = [("vertical", z)]  # x pinned by the axis constraints
        elif i == 2:
            dims = [("horizontal", y), ("vertical", z)]
        elif i == 3:
            dims = [("vertical", z)]  # x shared with l3 through l3
        else:
            dims = [("horizontal", y), ("vertical", z)]
        for kind, value in dims:
            commands.append(
                cmd(
                    "sketch.dimension",
                    entities=["origin", point],
                    type=kind,
                    value=round(abs(value), 6),
                )
            )
    commands += [
        cmd("sketch.finish"),
        cmd(
            "solid.extrude",
            name="HB101_Handle_Extrude",
            body_name=body,
            distance="front.grip_len",
            direction="symmetric",
        ),
        cmd(
            "solid.fillet",
            name="HB101_Handle_NoseRoll",
            body=body,
            edges=[[0, 0, HANDLE_PROFILE[1][1]]],
            radius="front.nose_r",
        ),
        cmd(
            "solid.fillet",
            name="HB101_Handle_RearCorners",
            body=body,
            edges=[[-p["grip_len"] / 2, 19.2, 22], [p["grip_len"] / 2, 19.2, 22]],
            radius="front.rear_r",
        ),
    ]
    for side, sign in (("L", -1), ("R", 1)):
        sx = "-" if sign < 0 else ""
        commands.append(
            cmd(
                "solid.box",
                name=f"HB101_Clevis_Cut_{side}",
                center=[
                    f"{sx}front.grip_axis",
                    "front.clevis_front + front.clevis_w / 2",
                    st["pivot_cz"],
                ],
                length="front.clevis_len",
                width="front.clevis_w",
                height="front.arm_t + front.hnd_gap",
                operation="cut",
                participants=[body],
            )
        )
        commands.append(
            cmd(
                "solid.cylinder",
                name=f"HB101_PivotBore_{side}",
                base=[f"{sx}front.grip_axis", "front.bore_y", "front.bore_z0"],
                height="front.bore_h",
                diameter="front.pin_d",
                operation="cut",
                participants=[body],
            )
        )
    return commands


def build(p, out):
    parts = {f"hb101_guide_plate_{s.lower()}": _plate(p, s) for s in ("L", "R")}
    parts.update({f"hb101_arm_{s.lower()}": _arm(p, s) for s in ("L", "R")})
    parts["hb101_handle"] = _handle(p)
    return parts

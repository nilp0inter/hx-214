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
    "pin_z0": 9.8,  # F4: extended 2.4 mm below plate bottom Z=12.2 (2.8 mm above floor)
    "pin_h": 8.2,  # arm pin height (Z=9.8..18.0)
    "pin_d": 4,  # arm pin and pivot-bore diameter
    "pin_groove_d": 3.2,  # DIN 6799 RS 3.2 groove diameter
    "pin_groove_w": 0.64,  # DIN 6799 RS 3.2 groove width
    "pin_groove_z0": 11.0,  # groove right below plate underside (12.2)
    "eclip_od": 7.3,  # DIN 6799 RS 3.2 max OD
    "eclip_t": 0.60,  # DIN 6799 RS 3.2 thickness
    "guide_csk_d": 5.9,  # ISO 7046 M3 head max 5.6 + 0.3 for 0.15 mm recess
    "guide_csk_h": 1.80,  # leaves 0.40 mm land in 2.2 mm plate, flush-below Z=14.4
    "guide_screw_len": 8.0,  # M3 x 8 into guide insert Z=5.8..12.3
    "arm_t": 3,  # arm thickness
    "arm_bore_r": 2.1,  # arm pivot bore radius
    "bore_y": 12,  # pivot axis along Y
    "bore_z0": 8,  # pivot bore bottom
    "bore_h": 16,  # pivot bore height
    "stroke": 41,  # F4: matches cam slot kinematics (t=24.18/24.50 mm; 42 leaves slot)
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
    # F4: flush-below ISO 7046 M3 countersinks so HB101_Arm clears screw heads
    for idx, sx in enumerate((st["inner"], st["outer"])):
        commands.append(
            cmd(
                "solid.cone",
                name=f"Guide_Plate_{side}_CSK_{idx}",
                base=[
                    sx,
                    st["boss_y"],
                    st["plate_z"]
                    + p.get("plate_t", DEFAULTS["plate_t"])
                    - p.get("guide_csk_h", DEFAULTS["guide_csk_h"]),
                ],
                diameter="front.bolt_clearance",
                top_diameter="front.guide_csk_d",
                height="front.guide_csk_h",
                operation="cut",
                participants=[f"HB101_Guide_Plate_{side}"],
            )
        )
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
        # F4: cam pin with DIN 6799 RS 3.2 groove built bottom-up as 1 solid
        cmd(
            "solid.cylinder",
            name=f"HB101_Arm_{side}_PinUpper",
            base=[
                f"{sx}front.pin_x",
                "front.pin_y",
                "front.pin_groove_z0 + front.pin_groove_w",
            ],
            height="front.pin_z0 + front.pin_h - (front.pin_groove_z0 + front.pin_groove_w)",
            diameter="front.pin_d",
            operation="join",
            participants=[f"HB101_Arm_{side}"],
        ),
        cmd(
            "solid.cylinder",
            name=f"HB101_Arm_{side}_PinGrooveCore",
            base=[f"{sx}front.pin_x", "front.pin_y", "front.pin_groove_z0"],
            height="front.pin_groove_w",
            diameter="front.pin_groove_d",
            operation="join",
            participants=[f"HB101_Arm_{side}"],
        ),
        cmd(
            "solid.cylinder",
            name=f"HB101_Arm_{side}_PinTip",
            base=[f"{sx}front.pin_x", "front.pin_y", "front.pin_z0"],
            height="front.pin_groove_z0 - front.pin_z0",
            diameter="front.pin_d",
            operation="join",
            participants=[f"HB101_Arm_{side}"],
        ),
    ]
    return commands


def _eclip_z(body, x, y, z0):
    """DIN 6799 RS 3.2 E-clip oriented with its axis along Z."""
    t = DEFAULTS["eclip_t"]
    gd = DEFAULTS["pin_groove_d"]
    od = DEFAULTS["eclip_od"]
    return [
        cmd(
            "solid.cylinder",
            name=body,
            body_name=body,
            base=[x, y, z0],
            diameter=od,
            height=t,
        ),
        cmd(
            "solid.cylinder",
            name=f"{body} bore",
            base=[x, y, z0 - 0.1],
            diameter=gd,
            height=t + 0.2,
            operation="cut",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name=f"{body} mouth",
            center=[x, y - 2.5, z0 + t / 2.0],
            length=2.9,  # narrower than 3.2 mm groove for radial snap capture
            width=4.0,
            height=t + 0.2,
            operation="cut",
            participants=[body],
        ),
    ]


def _pivot_pin(p, side):
    """F4: Ø3.96 headed stainless clevis pin retaining HB101_Arm inside handle."""
    sign = -1 if side == "L" else 1
    x = sign * p["grip_axis"]
    y = DEFAULTS["bore_y"]
    body = f"HB101_Pivot_Pin_{side}"
    return [
        cmd(
            "solid.cylinder",
            name=f"{body} head",
            body_name=body,
            base=[x, y, 19.3],
            diameter=6.0,
            height=1.2,
        ),
        cmd(
            "solid.cylinder",
            name=f"{body} shaft",
            base=[x, y, 12.8],
            diameter=3.96,
            height=6.5,
            operation="join",
            participants=[body],
        ),
        cmd(
            "solid.cylinder",
            name=f"{body} groove",
            base=[x, y, 12.16],
            diameter=3.2,
            height=0.64,
            operation="join",
            participants=[body],
        ),
        cmd(
            "solid.cylinder",
            name=f"{body} tip",
            base=[x, y, 11.5],
            diameter=3.96,
            height=0.66,
            operation="join",
            participants=[body],
        ),
    ]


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
        # F4: pin head counterbore (top) and RS 3.2 E-clip recess (bottom)
        commands.append(
            cmd(
                "solid.cylinder",
                name=f"HB101_PivotHeadCB_{side}",
                base=[f"{sx}front.grip_axis", "front.bore_y", 19.3],
                height=9.0,
                diameter=6.4,
                operation="cut",
                participants=[body],
            )
        )
        commands.append(
            cmd(
                "solid.cylinder",
                name=f"HB101_PivotEclipPocket_{side}",
                base=[f"{sx}front.grip_axis", "front.bore_y", 9.0],
                height=4.0,
                diameter=7.8,
                operation="cut",
                participants=[body],
            )
        )
    return commands


def build(p, out):
    parts = {f"hb101_guide_plate_{s.lower()}": _plate(p, s) for s in ("L", "R")}
    parts.update({f"hb101_arm_{s.lower()}": _arm(p, s) for s in ("L", "R")})
    parts["hb101_handle"] = _handle(p)
    st = _stations(p)
    for s, sign in (("L", -1), ("R", 1)):
        sl = s.lower()
        parts[f"hb101_cam_eclip_{sl}"] = _eclip_z(
            f"HB101_Cam_Eclip_{s}",
            sign * DEFAULTS["pin_x"],
            DEFAULTS["pin_y"],
            DEFAULTS["pin_groove_z0"] + 0.02,
        )
        parts[f"hb101_pivot_pin_{sl}"] = _pivot_pin(p, s)
        parts[f"hb101_pivot_eclip_{sl}"] = _eclip_z(
            f"HB101_Pivot_Eclip_{s}",
            sign * p["grip_axis"],
            DEFAULTS["bore_y"],
            12.18,
        )
        # Modeled flush-below ISO 7046 M3 x 8 guide plate screws (fixed to chassis)
        z_top = st[s]["plate_z"] + DEFAULTS["plate_t"]
        csk_h = DEFAULTS["guide_csk_h"]
        for idx, sx in enumerate((st[s]["inner"], st[s]["outer"])):
            sbody = f"HB101_Guide_Screw_{s}_{idx}"
            parts[f"hb101_guide_screw_{sl}_{idx}"] = [
                cmd(
                    "solid.cone",
                    name=f"{sbody} head",
                    body_name=sbody,
                    base=[sx, st[s]["boss_y"], z_top - csk_h],
                    diameter=2.95,
                    top_diameter=5.6,
                    height=1.65,
                ),
                cmd(
                    "solid.cylinder",
                    name=f"{sbody} shank",
                    base=[sx, st[s]["boss_y"], z_top - DEFAULTS["guide_screw_len"]],
                    diameter=2.45,
                    height=DEFAULTS["guide_screw_len"] - csk_h,
                    operation="join",
                    participants=[sbody],
                ),
            ]
    return parts

"""E11 deployment rail system - native parametric SolidCraft parts (stowed).

Adapted from 08-footless/E11/build_e11_rails.py (JLCPCB CNC + HIWIN MGN12H/MGN9C
two-stage deployment) plus the HX-214-E11 document's native features: dock sill
(feature ids 333-337), OEM stand brackets (444-451), OEM stand leaves (462-475)
and the detent seats that are present (L/R Home, Dock and fixed drills; the
runner/keeper/magnet/window features are suppressed in the document and are not
rebuilt).

Stowed layout per side (mirrored across X=0), identical to the original E11
coordinates.  Z stack derived from the scaffold: floor top = base_z + floor_t.

  Floor top:         Z = base_z + floor_t                     (7.0)
  MGN12H carriage:   X = rail_x +/- 13.5 (W=27),  Y = mgn12h_y0..+45.4,  Z = floor..floor+10
  MGN12 rail (280):  X = rail_x +/- 6.0  (Wr=12), Y = mgn12_y0..+280,    Z = floor+5..floor+13
  P1 CNC plate (4):  X = inner_rail_x-9 .. rail_x+4.5, Y = mgn12_y0..+280, Z = floor+13..+17
  MGN9 rail (240):   X = inner_rail_x +/- 4.5 (Wr=9), Y = mgn9_y0..+240, Z = plate bottom-6.5..plate bottom
  MGN9C carriage:    X = inner_rail_x +/- 10 (W=20),  Y = mgn9c_y0..+28.9, Z = plate bottom-10..plate bottom
  P2 pivot (M4 shoulder bolt, Ø7 H7 hub bore): (Y = pivot_y, Z = pivot_z) = (26.0, 13.3)
  OEM stand hinge (leaf barrel axis):          (Y = oem_hinge_y, Z = oem_hinge_z) = (221.0, 11.8)

Stroke check (study 338 requires 350.0 mm total pivot travel):
  Stage 1 max = mgn12_len - mgn12h_l = 234.6 mm (deployed uses stage1_stroke =
  detent_dock_y - detent_home_y = 164.0, master-derived)
  Stage 2 max = mgn9_len  - mgn9c_l  = 211.1 mm (deployed uses stage2_stroke = 185.99266789813)

Kinematic group chain (the assembly owns the transforms; GROUPS below):
  1 stage-1/drawer: +stage1_stroke along +Y
  2 shuttle:        +stage2_stroke along +Y, child of group 1
  3 link:           revolute about (0, pivot_y, pivot_z), child of group 2
  4 brackets:       revolute about (0, oem_hinge_y, oem_hinge_z), child of group 3
  stationary (not in GROUPS): MGN12H carriages (bolted to the scaffold floor),
  Dock-sill, Contact envelope.

The scaffold hole patterns (8x MGN12H carriage M3 bolts: heads in the
carriage's H1 counterbores into the scaffold floor; 6x Ø4.15 detent seats at
±160.5, y = 16/180/290) are master-owned: pins(p) moved to the master scaffold
and cuts them there.  Convention if re-derived: [x, y, z, diameter, height]
with z the entry-face height and height the drill depth downward (-Z).
"""

_PREFIX = "deployment."

# Shared parameters supplied by the parent scaffold in p (mm / degrees); never
# duplicated in DEFAULTS.  This module reads: base_z, floor_t, hinge_span,
# hinge_screw_pitch, pivot_y, pivot_z, rail_x, inner_rail_x, bolt_clearance,
# mgn12h_y0, mgn12h_l.  (detent_x/home_y/dock_y/fixed_y/d, mgn12h_b/c and
# detent_depth are master parameters consumed by the master's pins().)

# Local parameter defaults (simple snake_case keys; native expressions use
# "deployment.<key>", Python p["<key>"] overrides).
DEFAULTS = {
    # Motion (reported to the assembly); stage1_stroke is master-derived as
    # detent_dock_y - detent_home_y and is not a local parameter
    "stage2_stroke": 185.99266789813,  # group 2 / Shuttle_travel travel
    # OEM stand hinge axis (stowed)
    "oem_hinge_y": 221.0,
    "oem_hinge_z": 11.8,
    # P1 carrier plate
    "plate_t": 4.0,
    "plate_r": 3.0,
    "plate_in_margin": 9.0,  # inner edge inboard of the MGN9 hole line
    "plate_out_margin": 4.5,  # outer edge outboard of the MGN12 hole line
    "m3_tap_d": 2.5,
    "mgn12_pitch": 25.0,
    "mgn12_row_margin": 15.0,
    "mgn9_pitch": 20.0,
    "dimple_x": 179.0,
    "dimple_home_dy": 20.0,
    "dimple_dock_dy": 184.0,
    "dimple_out_dy": 254.0,
    "dimple_d": 3.2,
    "dimple_depth": 1.2,
    "flange_y": 295.0,
    # HIWIN MG catalog envelopes (mm)
    "mgn12h_h": 13.0,
    "mgn12h_h1": 3.0,
    "mgn12h_w": 27.0,
    # mgn12h_b / mgn12h_c / mgn12h_l / mgn12h_y0 are master parameters
    "mgn12_wr": 12.0,
    "mgn12_hr": 8.0,
    "mgn12_len": 280.0,
    "mgn12_y0": 20.0,
    "mgn9_wr": 9.0,
    "mgn9_hr": 6.5,
    "mgn9_len": 240.0,
    "mgn9_y0": 20.0,
    "mgn9c_w": 20.0,
    "mgn9c_h": 10.0,
    "mgn9c_b": 15.0,
    "mgn9c_c": 10.0,
    "mgn9c_l": 28.9,
    "mgn9c_y0": 20.0,
    # P2 twin link
    "yoke_half_len": 150.0,  # outboard half length of crossbar/arms
    "yoke_arm_in": 138.0,  # inboard face of the side arms/hubs
    "yoke_pad_half_h": 3.0,  # arm/crossbar half height about oem_hinge_z
    "hub_half_h": 5.8,  # hub half height about pivot_z (2.3 wall on Ø7 bore)
    "hub_front_dy": 6.0,  # hub front face forward of pivot_y
    "hub_rear_dy": 10.0,  # hub rear face behind pivot_y
    "pivot_bore_d": 7.0,
    "cross_front_dy": 13.0,  # crossbar front face forward of oem_hinge_y
    "cross_rear_dy": 7.0,  # crossbar rear face behind oem_hinge_y
    "pad_half_w": 8.0,  # hinge pad half width about +/-hinge_span/2
    "pad_front_dy": 12.5,  # pad front face forward of oem_hinge_y
    "pad_rear_dy": 6.5,  # pad rear face behind oem_hinge_y
    "pad_r": 1.5,
    "hinge_pad_offset_y": 6.5,  # hinge axis forward to the screw row
    "pad_tap_d": 2.05,  # M2.5 tap drill
    "pad_tap_stickout": 0.3,  # tap drill start below the pad bottom
    "pad_tap_depth": 8.0,
    "neck_slot_half_w": 2.2,
    "neck_slot_y0": 215.5,
    "neck_slot_y1": 229.0,
    "neck_slot_dz0": -0.6,  # slot bottom relative to oem_hinge_z
    "neck_slot_top_clr": 0.5,  # slot top above the pad top
    "yoke_r": 3.0,
    "hub_r": 2.5,
    # Pivot lug
    "lug_saddle_z0": 7.5,
    "lug_saddle_z1": 10.0,
    "lug_ear_gap": 0.5,  # hub outer face to ear inner face
    "lug_ear_rear_dy": 9.0,  # ear rear face behind pivot_y
    "lug_r": 1.5,
    "shoulder_hole_d": 4.2,
    "shoulder_hole_len": 8.0,
    "mgn9c_hole_stickout": 0.3,  # drill stickout below the saddle
    "mgn9c_hole_top": 0.4,  # drill stickout above the saddle
    # Pull beam
    "beam_y0": 300.0,
    "beam_d": 6.0,
    "beam_z0": 14.0,
    "beam_z1": 28.0,
    "beam_r": 1.5,
    "tab_fwd": 10.0,
    # Dock sill (document features 333-337)
    "lip_front_cy": 246.0,
    "lip_front_d": 10.8,
    "lip_rear_cy": 266.0,
    "lip_rear_d": 2.8,
    "lip_h": 3.4,
    "lip_cz": 81.7,
    "pocket_len": 47.0,
    "pocket_cy": 259.0,
    "pocket_cz": 79.0,
    "pocket_d": 5.0,
    "pocket_h": 4.0,
    "env_len": 46.6,
    "env_cy": 259.0,
    "env_cz": 78.5,
    "env_d": 4.6,
    "env_h": 3.0,
    # OEM stand leaves (document features 462-475, reference hardware)
    "hinge_leaf_w": 13.5,
    "hinge_leaf_d": 7.0,
    "hinge_leaf_t": 1.2,
    "hinge_slot_w": 4.4,
    "hinge_barrel_r": 2.1,
    "hinge_barrel_len": 3.8,
    "hinge_leaf_hole_d": 3.0,
    "strap_gap": 0.4,  # leaf strap top below the yoke pad bottom
    # OEM stand brackets (document features 444-451, reference hardware)
    "hinge_bracket_t": 2.0,
    "hinge_bracket_r": 4.2,
    "bracket_ear_gap": 0.25,
    "bracket_bore_clr": 0.5,
    "bracket_bridge_w": 2.8,
    "bracket_bridge_h": 0.8,
    "bracket_bridge_dz": 3.6,  # bridge centre above oem_hinge_z
    "bracket_bridge_overhang": 0.5,
}

# Moving parts only: 1 stage-1/drawer, 2 shuttle, 3 link+leaves, 4 brackets.
GROUPS = {
    "p1_carrier_plate_l": 1,
    "p1_carrier_plate_r": 1,
    "mgn12_rail_280_l": 1,
    "mgn12_rail_280_r": 1,
    "mgn9_rail_240_l": 1,
    "mgn9_rail_240_r": 1,
    "pull_beam": 1,
    "mgn9c_carriage_l": 2,
    "mgn9c_carriage_r": 2,
    "pivot_lug_l": 2,
    "pivot_lug_r": 2,
    "p2_twin_link": 3,
    "oem_leaf_l": 3,
    "oem_leaf_r": 3,
    "oem_bracket_l": 4,
    "oem_bracket_r": 4,
}


def _loc(p, name):
    """Local parameter value: p overrides DEFAULTS."""
    if name in p:
        return float(p[name])
    return float(DEFAULTS[name])


def _sh(p, name):
    """Shared parameter value (supplied by the parent scaffold)."""
    return float(p[name])


def _r(name):
    """Native expression reference to this module's parameter."""
    return _PREFIX + name


def _s(expr, s):
    """Signed expression: expr for the right side, -(expr) for the left."""
    return expr if s > 0 else f"-({expr})"


def _box(
    body_name,
    corner=None,
    center=None,
    length=None,
    width=None,
    height=None,
    operation="new",
    participants=None,
    name=None,
):
    params = {}
    if corner is not None:
        params["corner"] = corner
    if center is not None:
        params["center"] = center
    params["length"] = length
    params["width"] = width
    params["height"] = height
    params["operation"] = operation
    if participants:
        params["participants"] = participants
    if body_name:
        params["body_name"] = body_name
    if name:
        params["name"] = name
    return {"command": "solid.box", "params": params}


def _cyl(
    body_name=None,
    base=None,
    axis=None,
    diameter=None,
    height=None,
    operation="new",
    participants=None,
    name=None,
):
    params = {}
    if base is not None:
        params["base"] = base
    if axis is not None:
        params["axis"] = axis
    params["diameter"] = diameter
    params["height"] = height
    params["operation"] = operation
    if participants:
        params["participants"] = participants
    if body_name:
        params["body_name"] = body_name
    if name:
        params["name"] = name
    return {"command": "solid.cylinder", "params": params}


def _fillet(body, edges, radius, name):
    return {
        "command": "solid.fillet",
        "params": {
            "body": body,
            "edges": edges,
            "radius": radius,
            "name": name,
        },
    }


def _combine(target, tools, name):
    return {
        "command": "solid.combine",
        "params": {
            "target": target,
            "tools": tools,
            "operation": "join",
            "touching": "one_body",
            "name": name,
        },
    }


def _pattern(feature, dir1, count1, spacing1, name):
    return {
        "command": "solid.pattern.rectangular",
        "params": {
            "features": [feature],
            "dir1": dir1,
            "count1": count1,
            "spacing1": spacing1,
            "name": name,
        },
    }


def _v_edges(x0, x1, y0, y1, zm):
    """Vertical-edge midpoint picks of an axis-aligned box (x0 < x1)."""
    return [[x0, y0, zm], [x1, y0, zm], [x1, y1, zm], [x0, y1, zm]]


def build(p, out):
    """E11 rail system parts in the stowed position.

    p: flat dict of floats (mm/deg) with the shared scaffold parameters; local
       parameters may override DEFAULTS.  out: directory for generated
       geometry (unused here: every part is native SolidCraft work).
    Returns {part stem: [SolidCraft commands]}.
    """
    del out  # no STEP fallbacks needed
    sgn = {"l": -1.0, "r": 1.0}

    # Shared anchors
    base_z = _sh(p, "base_z")
    floor_t = _sh(p, "floor_t")
    floor_top = base_z + floor_t
    rail_x = _sh(p, "rail_x")
    inner_rail_x = _sh(p, "inner_rail_x")
    pivot_y = _sh(p, "pivot_y")
    pivot_z = _sh(p, "pivot_z")
    hinge_span = _sh(p, "hinge_span")
    hy = _loc(p, "oem_hinge_y")
    hz = _loc(p, "oem_hinge_z")

    # Z stack (native expressions follow the scaffold)
    floor_top_e = f"{_r('base_z')} + {_r('floor_t')}"
    plate_z0_e = f"{floor_top_e} + {_r('mgn12h_h')}"
    plate_z1_e = f"{plate_z0_e} + {_r('plate_t')}"
    plate_z0 = floor_top + _loc(p, "mgn12h_h")
    plate_z1 = plate_z0 + _loc(p, "plate_t")

    # Plate X extents
    plate_x0 = inner_rail_x - _loc(p, "plate_in_margin")
    plate_x1 = rail_x + _loc(p, "plate_out_margin")
    plate_len_e = (
        f"({_r('rail_x')} + {_r('plate_out_margin')}) - "
        f"({_r('inner_rail_x')} - {_r('plate_in_margin')})"
    )

    parts = {}

    # --- P1 carrier plates (CNC 6061, per side) ------------------------------
    for side in ("l", "r"):
        s = sgn[side]
        body = f"P1-Carrier-Plate-{side.upper()}"
        y0 = _loc(p, "mgn12_y0")
        y1 = y0 + _loc(p, "mgn12_len")
        tap_z0_e = f"{plate_z0_e} - 0.5 mm"
        tap_h_e = f"{_r('plate_t')} + 1 mm"
        cmds = [
            _box(
                body,
                corner=[
                    f"{_r('inner_rail_x')} - {_r('plate_in_margin')}"
                    if s > 0
                    else f"-({_r('rail_x')} + {_r('plate_out_margin')})",
                    _r("mgn12_y0"),
                    plate_z0_e,
                ],
                length=plate_len_e,
                width=_r("mgn12_len"),
                height=_r("plate_t"),
                name="P1 plate",
            ),
            _fillet(
                body,
                _v_edges(
                    min(s * plate_x0, s * plate_x1),
                    max(s * plate_x0, s * plate_x1),
                    y0,
                    y1,
                    plate_z0 + _loc(p, "plate_t") / 2.0,
                ),
                _loc(p, "plate_r"),
                "P1 plate corners",
            ),
        ]
        # MGN12 rail M3 tap row along rail_x
        cmds.append(
            _cyl(
                base=[
                    _s(_r("rail_x"), s),
                    f"{_r('mgn12_y0')} + {_r('mgn12_row_margin')}",
                    tap_z0_e,
                ],
                diameter=_r("m3_tap_d"),
                height=tap_h_e,
                operation="cut",
                participants=[body],
                name="MGN12 tap 1",
            )
        )
        cmds.append(
            _pattern(
                "MGN12 tap 1", [0.0, 1.0, 0.0], 11, _r("mgn12_pitch"), "MGN12 taps"
            )
        )
        # MGN9 rail M3 tap row along inner_rail_x (first hole one pitch in,
        # last at the rail's rear end - original layout)
        cmds.append(
            _cyl(
                base=[
                    _s(_r("inner_rail_x"), s),
                    f"{_r('mgn9_y0')} + {_r('mgn9_pitch')}",
                    tap_z0_e,
                ],
                diameter=_r("m3_tap_d"),
                height=tap_h_e,
                operation="cut",
                participants=[body],
                name="MGN9 tap 1",
            )
        )
        cmds.append(
            _pattern("MGN9 tap 1", [0.0, 1.0, 0.0], 12, _r("mgn9_pitch"), "MGN9 taps")
        )
        # M5 ball spring plunger detent dimples (Home / Dock / Out)
        for nm, dy in (
            ("home", "dimple_home_dy"),
            ("dock", "dimple_dock_dy"),
            ("out", "dimple_out_dy"),
        ):
            cmds.append(
                _cyl(
                    base=[
                        _s(_r("dimple_x"), s),
                        f"{_r('mgn12_y0')} + {_r(dy)}",
                        f"{plate_z1_e} - {_r('dimple_depth')}",
                    ],
                    diameter=_r("dimple_d"),
                    height=f"{_r('dimple_depth')} + 0.3 mm",
                    operation="cut",
                    participants=[body],
                    name=f"{nm} dimple",
                )
            )
        # Rear M3 pull-beam flange bolt holes
        for nm, xe in (
            ("in", _r("inner_rail_x")),
            ("out", f"{_r('rail_x')} - {_r('plate_out_margin')}"),
        ):
            cmds.append(
                _cyl(
                    base=[_s(xe, s), _r("flange_y"), tap_z0_e],
                    diameter=_r("bolt_clearance"),
                    height=tap_h_e,
                    operation="cut",
                    participants=[body],
                    name=f"flange bolt {nm}",
                )
            )
        parts[f"p1_carrier_plate_{side}"] = cmds

    # --- P2 twin link (U-frame yoke, one part) -------------------------------
    body = "P2-Twin-Link"
    half_len = _loc(p, "yoke_half_len")
    arm_in = _loc(p, "yoke_arm_in")
    arm_h = _loc(p, "yoke_pad_half_h")
    hub_h = _loc(p, "hub_half_h")
    hub_y0 = pivot_y - _loc(p, "hub_front_dy")
    hub_y1 = pivot_y + _loc(p, "hub_rear_dy")
    cross_y0 = hy - _loc(p, "cross_front_dy")
    cross_y1 = hy + _loc(p, "cross_rear_dy")
    arm_y1 = cross_y1
    bracket_r = _loc(p, "hinge_bracket_r")
    pad_z0 = hz - arm_h
    pad_z1 = hz + bracket_r
    pad_zm = (pad_z0 + pad_z1) / 2.0
    pad_y0 = hy - _loc(p, "pad_front_dy")
    pad_y1 = hy + _loc(p, "pad_rear_dy")
    cmds = [
        _box(
            body,
            center=[0.0, f"{_r('oem_hinge_y')} - 3 mm", _r("oem_hinge_z")],
            length=f"2 * {_r('yoke_half_len')}",
            width=f"{_loc(p, 'cross_front_dy') + _loc(p, 'cross_rear_dy')} mm",
            height=f"{2 * arm_h} mm",
            name="Yoke crossbar",
        ),
        _fillet(
            body,
            _v_edges(-half_len, half_len, cross_y0, cross_y1, hz),
            _loc(p, "yoke_r"),
            "Yoke crossbar corners",
        ),
    ]
    arm_bodies = []
    for side in ("l", "r"):
        s = sgn[side]
        xa_in, xa_out = s * arm_in, s * half_len
        x0, x1 = min(xa_in, xa_out), max(xa_in, xa_out)
        arm = f"Yoke arm {side.upper()}"
        arm_bodies.append(arm)
        cmds += [
            _box(
                arm,
                center=[(x0 + x1) / 2.0, (hub_y0 + arm_y1) / 2.0, hz],
                length=x1 - x0,
                width=arm_y1 - hub_y0,
                height=f"{2 * arm_h} mm",
                name=arm,
            ),
            _fillet(
                arm,
                _v_edges(x0, x1, hub_y0, arm_y1, hz),
                _loc(p, "yoke_r"),
                f"{arm} corners",
            ),
        ]
        hub = f"Yoke hub {side.upper()}"
        arm_bodies.append(hub)
        cmds += [
            _box(
                hub,
                center=[(x0 + x1) / 2.0, (hub_y0 + hub_y1) / 2.0, pivot_z],
                length=x1 - x0,
                width=hub_y1 - hub_y0,
                height=f"{2 * hub_h} mm",
                name=hub,
            ),
            _fillet(
                hub,
                _v_edges(x0, x1, hub_y0, hub_y1, pivot_z),
                _loc(p, "hub_r"),
                f"{hub} corners",
            ),
        ]
    for side in ("l", "r"):
        s = sgn[side]
        px = s * hinge_span / 2.0
        pad = f"Yoke pad {side.upper()}"
        arm_bodies.append(pad)
        cmds += [
            _box(
                pad,
                center=[
                    _s(f"{_r('hinge_span')} / 2", s),
                    (pad_y0 + pad_y1) / 2.0,
                    f"{_r('oem_hinge_z')} + ({_r('hinge_bracket_r')} - {_r('yoke_pad_half_h')}) / 2",
                ],
                length=f"2 * {_r('pad_half_w')}",
                width=pad_y1 - pad_y0,
                height=f"{_r('hinge_bracket_r')} + {_r('yoke_pad_half_h')}",
                name=pad,
            ),
            _fillet(
                pad,
                _v_edges(
                    px - _loc(p, "pad_half_w"),
                    px + _loc(p, "pad_half_w"),
                    pad_y0,
                    pad_y1,
                    pad_zm,
                ),
                _loc(p, "pad_r"),
                f"{pad} corners",
            ),
        ]
    cmds.append(_combine(body, arm_bodies, "Yoke fuse"))
    # Rear pivot bores (Ø7 H7 for iglidur GFM-0507-05, M4 shoulder bolt)
    bore_len = 2 * (half_len - arm_in) + 2.0
    for side in ("l", "r"):
        s = sgn[side]
        cmds.append(
            _cyl(
                base=[s * (arm_in - 1.0), pivot_y, pivot_z],
                axis=[s, 0.0, 0.0],
                diameter=_r("pivot_bore_d"),
                height=f"{bore_len} mm",
                operation="cut",
                participants=[body],
                name=f"{'L' if s < 0 else 'R'} pivot bore",
            )
        )
    # Hinge pad M2.5 tap holes (OEM leaf screws pass through) + neck slots
    for side in ("l", "r"):
        s = sgn[side]
        for nm, dsp in (("inner", -1.0), ("outer", 1.0)):
            cmds.append(
                _cyl(
                    base=[
                        _s(
                            f"{_r('hinge_span')} / 2 {'-' if dsp < 0 else '+'} "
                            f"{_r('hinge_screw_pitch')} / 2",
                            s,
                        ),
                        f"{_r('oem_hinge_y')} - {_r('hinge_pad_offset_y')}",
                        f"{_r('oem_hinge_z')} - {_r('yoke_pad_half_h')} - {_r('pad_tap_stickout')}",
                    ],
                    diameter=_r("pad_tap_d"),
                    height=_r("pad_tap_depth"),
                    operation="cut",
                    participants=[body],
                    name=f"{'L' if s < 0 else 'R'} pad tap {nm}",
                )
            )
        slot_h_e = (
            f"{_r('hinge_bracket_r')} + {_r('neck_slot_top_clr')} - "
            f"{_r('neck_slot_dz0')}"
        )
        slot_dy = (_loc(p, "neck_slot_y0") + _loc(p, "neck_slot_y1")) / 2.0 - hy
        cmds.append(
            _box(
                None,
                center=[
                    _s(f"{_r('hinge_span')} / 2", s),
                    f"{_r('oem_hinge_y')} + {slot_dy} mm",
                    f"{_r('oem_hinge_z')} + {_r('neck_slot_dz0')} + ({slot_h_e}) / 2",
                ],
                length=f"2 * {_r('neck_slot_half_w')}",
                width=f"{_r('neck_slot_y1')} - {_r('neck_slot_y0')}",
                height=f"({slot_h_e})",
                operation="cut",
                participants=[body],
                name=f"{'L' if s < 0 else 'R'} neck slot",
            )
        )
    parts["p2_twin_link"] = cmds

    # --- Pivot lugs (bolted under the MGN9C carriages) -----------------------
    m9cw = _loc(p, "mgn9c_w")
    m9cl = _loc(p, "mgn9c_l")
    m9cy0 = _loc(p, "mgn9c_y0")
    sad_z0 = _loc(p, "lug_saddle_z0")
    sad_z1 = _loc(p, "lug_saddle_z1")
    ear_gap = _loc(p, "lug_ear_gap")
    ear_x_in = half_len + ear_gap
    ear_x_out = inner_rail_x - m9cw / 2.0
    ear_y0 = pivot_y - _loc(p, "hub_front_dy")
    ear_y1 = pivot_y + _loc(p, "lug_ear_rear_dy")
    for side in ("l", "r"):
        s = sgn[side]
        body = f"Pivot-Lug-{side.upper()}"
        ear = f"{body} ear"
        zm = (sad_z0 + sad_z1) / 2.0
        cmds = [
            _box(
                body,
                center=[_s(_r("inner_rail_x"), s), m9cy0 + m9cl / 2.0, zm],
                length=_r("mgn9c_w"),
                width=_r("mgn9c_l"),
                height=f"{sad_z1 - sad_z0} mm",
                name="Lug saddle",
            ),
            _fillet(
                body,
                _v_edges(
                    min(
                        s * (inner_rail_x - m9cw / 2.0), s * (inner_rail_x + m9cw / 2.0)
                    ),
                    max(
                        s * (inner_rail_x - m9cw / 2.0), s * (inner_rail_x + m9cw / 2.0)
                    ),
                    m9cy0,
                    m9cy0 + m9cl,
                    zm,
                ),
                _loc(p, "lug_r"),
                "Lug saddle corners",
            ),
            _box(
                ear,
                center=[
                    _s(
                        f"({_r('inner_rail_x')} - {_r('mgn9c_w')} / 2) - "
                        f"{(ear_x_out - ear_x_in) / 2.0}",
                        s,
                    ),
                    (ear_y0 + ear_y1) / 2.0,
                    pivot_z,
                ],
                length=f"{ear_x_out - ear_x_in} mm",
                width=f"{ear_y1 - ear_y0} mm",
                height=f"{2 * hub_h} mm",
                name="Lug ear",
            ),
            _fillet(
                ear,
                _v_edges(
                    min(s * ear_x_in, s * ear_x_out),
                    max(s * ear_x_in, s * ear_x_out),
                    ear_y0,
                    ear_y1,
                    pivot_z,
                ),
                _loc(p, "lug_r"),
                "Lug ear corners",
            ),
            _combine(body, [ear], "Lug fuse"),
        ]
        hole_z0 = sad_z0 - _loc(p, "mgn9c_hole_stickout")
        hole_h = (
            (sad_z1 - sad_z0)
            + _loc(p, "mgn9c_hole_stickout")
            + _loc(p, "mgn9c_hole_top")
        )
        for xm_nm, dsp in (("in", -1.0), ("out", 1.0)):
            for ym_nm, dyp in (("front", -1.0), ("rear", 1.0)):
                dy_e = (
                    f"{_r('mgn9c_y0')} + {_r('mgn9c_l')} / 2 "
                    f"{'-' if dyp < 0 else '+'} {_r('mgn9c_c')} / 2"
                )
                cmds.append(
                    _cyl(
                        base=[
                            _s(
                                f"{_r('inner_rail_x')} {'-' if dsp < 0 else '+'} "
                                f"{_r('mgn9c_b')} / 2",
                                s,
                            ),
                            dy_e,
                            f"{hole_z0} mm",
                        ],
                        diameter=_r("bolt_clearance"),
                        height=f"{hole_h} mm",
                        operation="cut",
                        participants=[body],
                        name=f"Lug M9C hole {xm_nm} {ym_nm}",
                    )
                )
        cmds.append(
            _cyl(
                base=[_s(_r("yoke_half_len"), s), pivot_y, pivot_z],
                axis=[s, 0.0, 0.0],
                diameter=_r("shoulder_hole_d"),
                height=_r("shoulder_hole_len"),
                operation="cut",
                participants=[body],
                name="Lug shoulder hole",
            )
        )
        parts[f"pivot_lug_{side}"] = cmds

    # --- Pull beam (rear crossbar behind the stowed laptop) ------------------
    body = "Pull-Beam"
    by0 = _loc(p, "beam_y0")
    bz0 = _loc(p, "beam_z0")
    bz1 = _loc(p, "beam_z1")
    bx_out = plate_x1
    tab_y0 = by0 - _loc(p, "tab_fwd")
    tab_z0 = plate_z1
    bzmid = (bz0 + bz1) / 2.0
    cmds = [
        _box(
            body,
            corner=[
                f"-({_r('rail_x')} + {_r('plate_out_margin')})",
                _r("beam_y0"),
                _r("beam_z0"),
            ],
            length=f"2 * ({_r('rail_x')} + {_r('plate_out_margin')})",
            width=_r("beam_d"),
            height=f"{bz1 - bz0} mm",
            name="Beam bar",
        ),
        _fillet(
            body,
            _v_edges(-bx_out, bx_out, by0, by0 + _loc(p, "beam_d"), bzmid),
            _loc(p, "beam_r"),
            "Beam bar corners",
        ),
    ]
    tab_bodies = []
    for side in ("l", "r"):
        s = sgn[side]
        tab = f"Beam tab {side.upper()}"
        tab_bodies.append(tab)
        x0 = min(s * plate_x0, s * plate_x1)
        x1 = max(s * plate_x0, s * plate_x1)
        cmds += [
            _box(
                tab,
                corner=[
                    _s(f"{_r('inner_rail_x')} - {_r('plate_in_margin')}", s)
                    if s > 0
                    else f"-({_r('rail_x')} + {_r('plate_out_margin')})",
                    f"{_r('beam_y0')} - {_r('tab_fwd')}",
                    plate_z1_e,
                ],
                length=plate_len_e,
                width=f"{_r('tab_fwd')} + {_r('beam_d')}",
                height=f"{_r('beam_z1')} - ({plate_z1_e})",
                name=tab,
            ),
            _fillet(
                tab,
                _v_edges(x0, x1, tab_y0, by0 + _loc(p, "beam_d"), (tab_z0 + bz1) / 2.0),
                _loc(p, "beam_r"),
                f"{tab} corners",
            ),
        ]
    cmds.append(_combine(body, tab_bodies, "Beam fuse"))
    for side in ("l", "r"):
        s = sgn[side]
        for nm, xe in (
            ("in", _r("inner_rail_x")),
            ("out", f"{_r('rail_x')} - {_r('plate_out_margin')}"),
        ):
            cmds.append(
                _cyl(
                    base=[_s(xe, s), _r("flange_y"), f"{plate_z1_e} - 0.5 mm"],
                    diameter=_r("bolt_clearance"),
                    height=f"{_r('plate_t')} + 1 mm",
                    operation="cut",
                    participants=[body],
                    name=f"Beam bolt {side} {nm}",
                )
            )
    parts["pull_beam"] = cmds

    # --- HIWIN catalog envelopes (stowed stations) ---------------------------
    for side in ("l", "r"):
        s = sgn[side]
        parts[f"mgn12h_carriage_{side}"] = [
            _box(
                f"MGN12H-Carriage-{side.upper()}",
                center=[
                    _s(_r("rail_x"), s),
                    f"{_r('mgn12h_y0')} + {_r('mgn12h_l')} / 2",
                    f"{floor_top_e} + ({_r('mgn12h_h')} - {_r('mgn12h_h1')}) / 2",
                ],
                length=_r("mgn12h_w"),
                width=_r("mgn12h_l"),
                height=f"{_r('mgn12h_h')} - {_r('mgn12h_h1')}",
                name="MGN12H carriage",
            )
        ]
        parts[f"mgn12_rail_280_{side}"] = [
            _box(
                f"MGN12-Rail-280-{side.upper()}",
                center=[
                    _s(_r("rail_x"), s),
                    f"{_r('mgn12_y0')} + {_r('mgn12_len')} / 2",
                    f"{floor_top_e} + {_r('mgn12h_h')} - {_r('mgn12_hr')} / 2",
                ],
                length=_r("mgn12_wr"),
                width=_r("mgn12_len"),
                height=_r("mgn12_hr"),
                name="MGN12 rail",
            )
        ]
        parts[f"mgn9_rail_240_{side}"] = [
            _box(
                f"MGN9-Rail-240-{side.upper()}",
                center=[
                    _s(_r("inner_rail_x"), s),
                    f"{_r('mgn9_y0')} + {_r('mgn9_len')} / 2",
                    f"{plate_z0_e} - {_r('mgn9_hr')} / 2",
                ],
                length=_r("mgn9_wr"),
                width=_r("mgn9_len"),
                height=_r("mgn9_hr"),
                name="MGN9 rail",
            )
        ]
        parts[f"mgn9c_carriage_{side}"] = [
            _box(
                f"MGN9C-Carriage-{side.upper()}",
                center=[
                    _s(_r("inner_rail_x"), s),
                    f"{_r('mgn9c_y0')} + {_r('mgn9c_l')} / 2",
                    f"{plate_z0_e} - {_r('mgn9c_h')} / 2",
                ],
                length=_r("mgn9c_w"),
                width=_r("mgn9c_l"),
                height=_r("mgn9c_h"),
                name="MGN9C carriage",
            )
        ]

    # --- Dock sill (document features 333-337) -------------------------------
    body = "Dock-sill"
    parts["dock_sill"] = [
        _box(
            body,
            center=[0.0, _r("sill_cy"), _r("sill_cz")],
            length=_r("sill_len"),
            width=_r("sill_d"),
            height=_r("sill_h"),
            name="Dock-sill",
        ),
        _box(
            None,
            center=[0.0, _r("lip_front_cy"), _r("lip_cz")],
            length=_r("sill_len"),
            width=_r("lip_front_d"),
            height=_r("lip_h"),
            operation="join",
            participants=[body],
            name="Front retaining lip",
        ),
        _box(
            None,
            center=[0.0, _r("lip_rear_cy"), _r("lip_cz")],
            length=_r("sill_len"),
            width=_r("lip_rear_d"),
            height=_r("lip_h"),
            operation="join",
            participants=[body],
            name="Rear retaining lip",
        ),
        _box(
            None,
            center=[0.0, _r("pocket_cy"), _r("pocket_cz")],
            length=_r("pocket_len"),
            width=_r("pocket_d"),
            height=_r("pocket_h"),
            operation="cut",
            participants=[body],
            name="Connector pocket",
        ),
    ]

    # --- Pogo contact envelope reference (document feature 337) --------------
    parts["contact_envelope"] = [
        _box(
            "Contact envelope",
            center=[0.0, _r("env_cy"), _r("env_cz")],
            length=_r("env_len"),
            width=_r("env_d"),
            height=_r("env_h"),
            name="Contact envelope",
        ),
    ]

    # --- OEM stand leaves (document features 462-475, per side) --------------
    strap_y_e = f"{_r('oem_hinge_y')} - {_r('hinge_pad_offset_y')}"
    strap_z1_e = f"{_r('oem_hinge_z')} - {_r('yoke_pad_half_h')} - {_r('strap_gap')}"
    for side in ("l", "r"):
        s = sgn[side]
        body = f"OEM hinge leaf {side.upper()}"
        hx_e = _s(f"{_r('hinge_span')} / 2", s)
        strap_cz_e = f"{strap_z1_e} - {_r('hinge_leaf_t')} / 2"
        neck_dy_e = (
            f"{_r('oem_hinge_y')} - ({_r('hinge_pad_offset_y')} - "
            f"{_r('hinge_leaf_d')} / 2 + 0.6 mm) / 2"
        )
        cmds = [
            _box(
                body,
                center=[hx_e, strap_y_e, strap_cz_e],
                length=f"{_r('hinge_leaf_w')} - {_r('hinge_leaf_d')}",
                width=_r("hinge_leaf_d"),
                height=_r("hinge_leaf_t"),
                name="Leaf strap",
            ),
            _cyl(
                base=[
                    f"{hx_e} - ({_r('hinge_leaf_w')} - {_r('hinge_leaf_d')}) / 2",
                    strap_y_e,
                    f"{strap_z1_e} - {_r('hinge_leaf_t')}",
                ],
                diameter=_r("hinge_leaf_d"),
                height=_r("hinge_leaf_t"),
                operation="join",
                participants=[body],
                name="Leaf round end -1",
            ),
            _cyl(
                base=[
                    f"{hx_e} + ({_r('hinge_leaf_w')} - {_r('hinge_leaf_d')}) / 2",
                    strap_y_e,
                    f"{strap_z1_e} - {_r('hinge_leaf_t')}",
                ],
                diameter=_r("hinge_leaf_d"),
                height=_r("hinge_leaf_t"),
                operation="join",
                participants=[body],
                name="Leaf round end 1",
            ),
            _box(
                None,
                center=[hx_e, neck_dy_e, f"{_r('oem_hinge_z')} - 1.7 mm"],
                length=f"{_r('hinge_slot_w')} - 0.6 mm",
                width=f"{_r('hinge_pad_offset_y')} - {_r('hinge_leaf_d')} / 2 + 0.6 mm",
                height="3.8 mm",
                operation="join",
                participants=[body],
                name="Leaf neck",
            ),
            _cyl(
                base=[
                    f"{hx_e} - {_r('hinge_barrel_len')} / 2",
                    _r("oem_hinge_y"),
                    _r("oem_hinge_z"),
                ],
                axis=[1.0, 0.0, 0.0],
                diameter=f"2 * {_r('hinge_barrel_r')}",
                height=_r("hinge_barrel_len"),
                operation="join",
                participants=[body],
                name="Leaf barrel",
            ),
        ]
        for nm, dsp in (("inner", -1.0), ("outer", 1.0)):
            cmds.append(
                _cyl(
                    base=[
                        _s(
                            f"{_r('hinge_span')} / 2 {'-' if dsp < 0 else '+'} "
                            f"{_r('hinge_screw_pitch')} / 2",
                            s,
                        ),
                        strap_y_e,
                        floor_top_e,
                    ],
                    diameter=_r("hinge_leaf_hole_d"),
                    height=f"{_r('hinge_leaf_t')} + 0.4 mm",
                    operation="cut",
                    participants=[body],
                    name=f"Leaf screw hole {nm}",
                )
            )
        parts[f"oem_leaf_{side}"] = cmds

    # --- OEM stand brackets (document features 444-451, per side) ------------
    # Two ears straddle the leaf barrel with bracket_ear_gap clearance; a top
    # bridge ties them and a bore passes the barrel.  All cylinders run +X, so
    # each base is the low-X end of its span; the left bracket is the exact
    # mirror (span ends negated, ear roles swapped with them, as in the doc).
    ear_gap = _loc(p, "bracket_ear_gap")
    near_lo_e = (
        f"{_r('hinge_span')} / 2 - {_r('hinge_barrel_len')} / 2 - "
        f"{ear_gap} mm - {_r('hinge_bracket_t')}"
    )
    near_hi_e = f"{_r('hinge_span')} / 2 - {_r('hinge_barrel_len')} / 2 - {ear_gap} mm"
    far_lo_e = f"{_r('hinge_span')} / 2 + {_r('hinge_barrel_len')} / 2 + {ear_gap} mm"
    far_hi_e = (
        f"{_r('hinge_span')} / 2 + {_r('hinge_barrel_len')} / 2 + "
        f"{ear_gap} mm + {_r('hinge_bracket_t')}"
    )
    for side in ("l", "r"):
        s = sgn[side]
        body = f"OEM hinge bracket {side.upper()}"
        hx_e = _s(f"{_r('hinge_span')} / 2", s)
        if s > 0:
            out_e, in_e = near_lo_e, far_lo_e
            bore_e = f"{near_lo_e} - {_r('bracket_bridge_overhang')}"
        else:
            out_e, in_e = f"-({far_hi_e})", f"-({near_hi_e})"
            bore_e = f"-({far_hi_e} + {_r('bracket_bridge_overhang')})"
        cmds = [
            _cyl(
                body,
                base=[out_e, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=f"2 * {_r('hinge_bracket_r')}",
                height=_r("hinge_bracket_t"),
                name="Bracket outboard ear",
            ),
            _cyl(
                None,
                base=[in_e, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=f"2 * {_r('hinge_bracket_r')}",
                height=_r("hinge_bracket_t"),
                operation="join",
                participants=[body],
                name="Bracket inboard ear",
            ),
            _box(
                None,
                center=[
                    hx_e,
                    _r("oem_hinge_y"),
                    f"{_r('oem_hinge_z')} + {_r('bracket_bridge_dz')}",
                ],
                length=(
                    f"{_r('hinge_barrel_len')} + 2 * {_r('hinge_bracket_t')} + "
                    f"2 * {_r('bracket_ear_gap')}"
                ),
                width=_r("bracket_bridge_w"),
                height=_r("bracket_bridge_h"),
                operation="join",
                participants=[body],
                name="Bracket top bridge",
            ),
            _cyl(
                None,
                base=[bore_e, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=f"2 * {_r('hinge_barrel_r')} + {_r('bracket_bore_clr')}",
                height=(
                    f"{_r('hinge_barrel_len')} + 2 * {_r('hinge_bracket_t')} + "
                    f"2 * {_r('bracket_ear_gap')} + "
                    f"2 * {_r('bracket_bridge_overhang')}"
                ),
                operation="cut",
                participants=[body],
                name="Bracket bore",
            ),
        ]
        parts[f"oem_bracket_{side}"] = cmds

    return parts

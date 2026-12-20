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
    "mgn12_row_margin": 10.0,  # HIWIN MGNR12 catalog E=10, P=25, L=280 -> 11 holes
    "mgn9_pitch": 20.0,
    "mgn9_row_margin": 10.0,  # symmetric cut MGNR9 L=240: E=10, P=20 -> 12 holes (Y=30..250)
    "dimple_x": 181.5,  # F7: aligned with master detent_x (clear lane 177.7..185.5)
    "dimple_home_dy": 184.0,  # Y=204.0 engages plunger at Drawer_Slide=0
    "dimple_dock_dy": 20.0,  # Y=40.0 engages plunger at Drawer_Slide=164
    "dimple_d": 3.2,
    "dimple_depth": 1.2,
    "flange_y": 295.0,
    "flange_bolt_in_x": 164.0,  # F5: inboard of MGN12 rail (185.5), clear below Z=20
    "flange_bolt_out_x": 179.0,  # F5: 6.5 mm inboard of MGN12 rail edge (185.5)
    "beam_csk_d": 6.8,  # ISO 10642 M3 max dk=6.72 + 0.08 clr
    "beam_csk_h": 1.86,  # ISO 10642 M3 head height
    "beam_screw_len": 8.0,  # tip flush at P1 bottom Z=20.0 (4.0 mm thread)
    # F6: retractable rear stabilizer glide legs bolted to Pull-Beam rear face
    "stab_x_in": 159.0,
    "stab_x_out": 177.0,
    "stab_flange_t": 3.0,
    "stab_leg_y0": 308.3,  # 0.3 mm clear behind chassis rear wall Y=308
    "stab_leg_y1": 313.8,
    "stab_pad_y1": 315.8,  # rear support edge: 479.8 mm deployed (step 60..255)
    "stab_pad_z0": 0.2,  # 0.2 mm static hover above desk Z=0.0
    "stab_pad_h": 2.0,
    "stab_bolt_z": 21.0,
    "stab_bolt_xs": (163.0, 173.0),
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
    "yoke_pad_half_h": 1.2,  # yoke bottom sits at oem_hinge_z - 1.2 = 10.6 (F2)
    "yoke_bar_h": 5.0,  # crossbar & arm thickness (Z = 10.6..15.6)
    "hub_half_h": 5.8,  # hub half height about pivot_z (2.3 wall on Ø7 bore)
    "hub_front_dy": 6.0,  # hub front face forward of pivot_y
    "hub_rear_dy": 10.0,  # hub rear face behind pivot_y
    "pivot_bore_d": 7.0,
    "cross_front_dy": 24.6,  # crossbar front face forward of oem_hinge_y
    "cross_rear_dy": -4.6,  # crossbar rear face relative to oem_hinge_y (clears hinge sweep)
    "pad_half_w": 8.0,  # hinge pad half width about +/-hinge_span/2
    "pad_front_dy": 12.8,  # pad front face forward of oem_hinge_y
    "pad_rear_dy": -4.6,  # pad rear face relative to oem_hinge_y (clears hinge sweep)
    "pad_r": 1.5,
    "hinge_pad_offset_y": 8.2,  # hinge axis forward to the screw row (clears ears & clip)
    "pad_tap_d": 2.05,  # M2.5 tap drill
    "pad_tap_stickout": 0.3,  # tap drill start below the pad bottom
    "pad_tap_depth": 4.7,  # stops at Z=15.0 (1.0 mm wall under pad top Z=16.0)
    "yoke_r": 3.0,
    "hub_r": 2.5,
    # Pivot lug (F2: 2.2 mm saddle at Z=7.8..10.0, 0.80 mm floor clearance)
    "lug_saddle_z0": 7.8,
    "lug_saddle_z1": 10.0,
    "lug_saddle_w": 21.4,  # 3.2 mm edge margin on B=15, 0.50 mm clear of plunger boss
    "lug_ear_gap": 0.5,  # hub outer face to ear inner face
    "lug_ear_rear_dy": 9.0,  # ear rear face behind pivot_y
    "lug_r": 1.5,
    "shoulder_hole_d": 4.2,
    "shoulder_hole_len": 8.0,
    "mgn9c_hole_stickout": 0.3,  # drill stickout below the saddle
    "mgn9c_hole_top": 0.4,  # drill stickout above the saddle
    "mgn9c_tap_d": 2.5,  # HIWIN MGN9C M3 x 3.0 tap drill
    "mgn9c_tap_depth": 3.0,
    "lug_csk_d": 5.7,  # ISO 7046 (DIN 965) M3 head max 5.6 + 0.1 clr
    "lug_csk_h": 1.65,  # ISO 7046 M3 head height (leaves 0.55 mm land in 2.2 saddle)
    "lug_screw_len": 5.0,  # M3 x 5: 2.8 mm thread in 3.0 mm MGN9C hole
    # Pull beam (shifted to Y=301.8..307.3 to clear laptop_cradle rear lip)
    "beam_y0": 301.8,
    "beam_d": 5.5,
    "beam_z0": 14.0,
    "beam_z1": 28.0,
    "beam_r": 1.5,
    "tab_fwd": 12.5,
    # Dock sill (document features 333-337)
    "lip_front_cy": 246.0,
    "lip_front_d": 10.8,
    "lip_rear_cy": 266.0,
    "lip_rear_d": 2.8,
    "lip_h": 3.4,
    "lip_dz": 3.7,
    "pocket_len": 47.0,
    "pocket_cy": 258.5,  # F8: widened/shifted to house angled pogo connector
    "pocket_dz": 1.0,
    "pocket_d": 7.0,
    "pocket_h": 4.0,
    "env_len": 46.6,
    "env_cy": 259.412,  # F8: contact face center on Duo front face (z_local=3.6)
    "env_cz": 88.861,
    "env_d": 4.6,
    "env_h": 3.0,  # rigid housing + compressed pins (1.90 mm free, 0.75 mm travel)
    "env_z_local": 3.6,  # seat station up Duo base front face from bottom corner
    "env_tilt_deg": 31.1342,  # perpendicular to Duo base front face (90 - 58.8658)
    # OEM stand leaves (F1/F2: 2.2 mm strap clamped directly to pad Z=10.6)
    "hinge_leaf_w": 15.0,
    "hinge_leaf_d": 7.0,
    "hinge_leaf_t": 2.2,
    "hinge_slot_w": 4.4,
    "hinge_barrel_r": 2.1,
    "hinge_barrel_len": 3.8,
    "hinge_leaf_hole_d": 2.8,  # M2.5 clearance hole
    "hinge_leaf_csk_d": 5.9,  # ISO 10642 M2.5 max dk=5.88
    "hinge_leaf_csk_h": 1.69,  # leaves 0.51 mm cylindrical land in 2.2 mm strap
    "hinge_screw_len": 6.0,  # M2.5 x 6: 3.8 mm thread engagement in Z=10.6..16.0 pad
    "strap_gap": 0.0,  # F2: closed metal-to-metal contact with yoke pad
    # F1 non-destructive laptop cradle + double-shear clevis + headed pin & E-clip
    "cradle_inner_half_w": 156.95,  # DUO_WIDTH/2 (156.75) + 0.20 slip fit
    "cradle_wall_t": 2.5,  # outer X=159.45 (3.05 mm inside MGN9 rail at 162.5)
    "cradle_y0": 217.5,  # 1.1 mm clear behind P2 yoke pad rear face (216.4)
    "cradle_y1": 300.9,  # 0.9 mm clear ahead of Pull-Beam (301.8)
    "cradle_pan_z0": 14.0,
    "cradle_pan_z1": 16.0,  # DUO_BOTTOM = 16.0
    "cradle_lip_y0": 299.0,  # 0.1 mm clear behind Duo base rear (298.9)
    "cradle_lip_z1": 21.0,  # 0.74 mm below Duo lid -164 deg sweep (21.74)
    "cradle_side_z1": 19.5,  # 0.5 mm below P1 plate underside (20.0)
    "cradle_ear_t": 2.2,
    "cradle_ear_r": 3.7,
    "cradle_ear_gap": 0.20,
    "hinge_pin_d": 3.96,  # Ø4.0 H7 slip-fit clevis pin
    "hinge_pin_bore_d": 4.0,
    "hinge_pin_head_d": 6.0,
    "hinge_pin_head_t": 1.2,
    "hinge_groove_d": 3.2,  # DIN 6799 RS 3.2 groove diameter
    "hinge_groove_w": 0.64,  # DIN 6799 RS 3.2 groove width
    "hinge_pin_tip": 0.66,  # pin length outboard of groove
    "eclip_od": 7.3,  # DIN 6799 RS 3.2 max OD
    "eclip_t": 0.60,  # DIN 6799 RS 3.2 thickness
}

# Moving parts only: 1 stage-1/drawer, 2 shuttle, 3 link+leaves+pins+screws, 4 cradle.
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
    "hinge_pin_l": 3,
    "hinge_pin_r": 3,
    "hinge_eclip_l": 3,
    "hinge_eclip_r": 3,
    "laptop_cradle": 4,
    "stabilizer_foot_l": 1,
    "stabilizer_foot_r": 1,
}
for _side in ("l", "r"):
    for _pos in ("in", "out"):
        GROUPS[f"hinge_screw_{_side}_{_pos}"] = 3
        GROUPS[f"beam_screw_{_side}_{_pos}"] = 1
    for _xm in ("in", "out"):
        for _ym in ("front", "rear"):
            GROUPS[f"lug_screw_{_side}_{_xm}_{_ym}"] = 2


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
        # MGN9 rail M3 tap row along inner_rail_x (F5: symmetric E=10, P=20 -> Y=30..250)
        cmds.append(
            _cyl(
                base=[
                    _s(_r("inner_rail_x"), s),
                    f"{_r('mgn9_y0')} + {_r('mgn9_row_margin')}",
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
        # F7: M5 ball spring plunger detent dimples on P1 UNDERSIDE (Home/Dock)
        for nm, dy in (
            ("home", "dimple_home_dy"),
            ("dock", "dimple_dock_dy"),
        ):
            cmds.append(
                _cyl(
                    base=[
                        _s(_r("dimple_x"), s),
                        f"{_r('mgn12_y0')} + {_r(dy)}",
                        f"{plate_z0_e} - 0.1 mm",
                    ],
                    diameter=_r("dimple_d"),
                    height=f"{_r('dimple_depth')} + 0.1 mm",
                    operation="cut",
                    participants=[body],
                    name=f"{nm} dimple",
                )
            )
        # F7: Stage-1 positive hard stops contacting plunger boss (|X|=178.2..184.8, Y=200.7..207.3)
        # Bottom Z=17.4 clears MGN12H carriage top (17.0) while engaging boss (Z=19.8)
        for nm, sy0, sy1 in (
            ("s1_front", 32.6, 36.6),  # stops at 200.6 (0.1 mm shy of boss at 164 mm)
            ("s1_rear", 207.4, 211.4),  # stops at 207.4 (0.1 mm shy of boss at 0 mm)
        ):
            sx0, sx1 = sorted((s * 179.0, s * 184.0))
            cmds.append(
                _box(
                    None,
                    center=[
                        (sx0 + sx1) / 2.0,
                        (sy0 + sy1) / 2.0,
                        (17.4 + plate_z0 + 0.2) / 2.0,
                    ],
                    length=sx1 - sx0,
                    width=sy1 - sy0,
                    height=(plate_z0 + 0.2) - 17.4,
                    operation="join",
                    participants=[body],
                    name=f"Stop {nm}",
                )
            )
        # F7: Stage-2 positive hard stops contacting MGN9C outer shoulder (|X|=172.0..176.5)
        sx0, sx1 = sorted((s * 172.0, s * 176.5))
        cmds.append(
            _box(
                None,
                center=[(sx0 + sx1) / 2.0, 237.0, (12.0 + plate_z0 + 0.2) / 2.0],
                length=sx1 - sx0,
                width=4.0,  # Y=235.0..239.0 (stops MGN9C rear 234.89 at 185.99 mm)
                height=(plate_z0 + 0.2) - 12.0,
                operation="join",
                participants=[body],
                name="Stop s2_rear",
            )
        )
        cmds.append(
            _box(
                None,
                center=[(sx0 + sx1) / 2.0, 18.5, (plate_z0 + plate_z1) / 2.0],
                length=sx1 - sx0,
                width=4.0,  # tab Y=16.5..20.5 tying front stop into P1 plate
                height=plate_z1 - plate_z0,
                operation="join",
                participants=[body],
                name="Stop s2_front_tab",
            )
        )
        cmds.append(
            _box(
                None,
                center=[(sx0 + sx1) / 2.0, 18.2, (14.5 + plate_z0 + 0.2) / 2.0],
                length=sx1 - sx0,
                width=3.4,  # Y=16.5..19.9 (clears spring_boss Z<=13.5, stops MGN9C at 0 mm)
                height=(plate_z0 + 0.2) - 14.5,
                operation="join",
                participants=[body],
                name="Stop s2_front",
            )
        )
        # F5: Rear M3 pull-beam flange tapped holes (both clear of MGN12 rail 185.5)
        for nm, xe in (
            ("in", _r("flange_bolt_in_x")),
            ("out", _r("flange_bolt_out_x")),
        ):
            cmds.append(
                _cyl(
                    base=[_s(xe, s), _r("flange_y"), tap_z0_e],
                    diameter=_r("m3_tap_d"),
                    height=tap_h_e,
                    operation="cut",
                    participants=[body],
                    name=f"flange tap {nm}",
                )
            )
        parts[f"p1_carrier_plate_{side}"] = cmds

    # --- P2 twin link (U-frame yoke, one part) -------------------------------
    body = "P2-Twin-Link"
    half_len = _loc(p, "yoke_half_len")
    arm_in = _loc(p, "yoke_arm_in")
    bar_h = _loc(p, "yoke_bar_h")
    pad_half_h = _loc(p, "yoke_pad_half_h")
    bar_cz = hz - pad_half_h + bar_h / 2.0  # Z = [10.6, 15.6]
    hub_h = _loc(p, "hub_half_h")
    hub_y1 = pivot_y + _loc(p, "hub_rear_dy")
    cross_y0 = hy - _loc(p, "cross_front_dy")
    cross_y1 = hy + _loc(p, "cross_rear_dy")
    arm_y1 = cross_y1
    ear_r = _loc(p, "cradle_ear_r")
    pad_z0 = hz - pad_half_h  # 10.6
    pad_z1 = hz + ear_r  # 16.0
    pad_zm = (pad_z0 + pad_z1) / 2.0
    pad_y0 = hy - _loc(p, "pad_front_dy")
    pad_y1 = hy + _loc(p, "pad_rear_dy")
    cmds = [
        _box(
            body,
            center=[
                0.0,
                f"{_r('oem_hinge_y')} + ({_r('cross_rear_dy')} - {_r('cross_front_dy')}) / 2",
                f"{_r('oem_hinge_z')} - {_r('yoke_pad_half_h')} + {_r('yoke_bar_h')} / 2",
            ],
            length=f"2 * {_r('yoke_half_len')}",
            width=f"{_r('cross_front_dy')} + {_r('cross_rear_dy')}",
            height=_r("yoke_bar_h"),
            name="Yoke crossbar",
        ),
        _fillet(
            body,
            _v_edges(-half_len, half_len, cross_y0, cross_y1, bar_cz),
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
                center=[(x0 + x1) / 2.0, (pivot_y + arm_y1) / 2.0, bar_cz],
                length=x1 - x0,
                width=arm_y1 - pivot_y,
                height=_r("yoke_bar_h"),
                name=arm,
            ),
            _fillet(
                arm,
                _v_edges(x0, x1, pivot_y, arm_y1, bar_cz),
                _loc(p, "yoke_r"),
                f"{arm} corners",
            ),
        ]
        hub = f"Yoke hub {side.upper()}"
        arm_bodies.append(hub)
        cmds += [
            _box(
                hub,
                center=[(x0 + x1) / 2.0, (pivot_y + hub_y1) / 2.0, pivot_z],
                length=x1 - x0,
                width=hub_y1 - pivot_y,
                height=f"{2 * hub_h} mm",
                name=hub,
            ),
            _fillet(
                hub,
                [[x0, hub_y1, pivot_z], [x1, hub_y1, pivot_z]],
                _loc(p, "hub_r"),
                f"{hub} corners",
            ),
            _cyl(
                base=[x0, pivot_y, pivot_z],
                axis=[1.0, 0.0, 0.0],
                diameter=f"2 * {_r('hub_half_h')}",
                height=f"{x1 - x0} mm",
                operation="join",
                participants=[hub],
                name=f"{hub} nose",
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
                    f"{_r('oem_hinge_z')} + ({_r('cradle_ear_r')} - {_r('yoke_pad_half_h')}) / 2",
                ],
                length=f"2 * {_r('pad_half_w')}",
                width=pad_y1 - pad_y0,
                height=f"{_r('cradle_ear_r')} + {_r('yoke_pad_half_h')}",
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
    # Hinge pad M2.5 tap holes (OEM leaf screws pass through)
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
    parts["p2_twin_link"] = cmds

    # --- Pivot lugs (bolted under the MGN9C carriages) -----------------------
    sad_w = _loc(p, "lug_saddle_w")
    m9cl = _loc(p, "mgn9c_l")
    m9cy0 = _loc(p, "mgn9c_y0")
    sad_z0 = _loc(p, "lug_saddle_z0")
    sad_z1 = _loc(p, "lug_saddle_z1")
    ear_gap = _loc(p, "lug_ear_gap")
    ear_x_in = half_len + ear_gap
    ear_x_out = inner_rail_x - sad_w / 2.0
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
                length=_r("lug_saddle_w"),
                width=_r("mgn9c_l"),
                height=f"{sad_z1 - sad_z0} mm",
                name="Lug saddle",
            ),
            _fillet(
                body,
                _v_edges(
                    min(
                        s * (inner_rail_x - sad_w / 2.0),
                        s * (inner_rail_x + sad_w / 2.0),
                    ),
                    max(
                        s * (inner_rail_x - sad_w / 2.0),
                        s * (inner_rail_x + sad_w / 2.0),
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
                        f"({_r('inner_rail_x')} - {_r('lug_saddle_w')} / 2) - "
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
                hx_e = _s(
                    f"{_r('inner_rail_x')} {'-' if dsp < 0 else '+'} "
                    f"{_r('mgn9c_b')} / 2",
                    s,
                )
                cmds.append(
                    _cyl(
                        base=[hx_e, dy_e, f"{hole_z0} mm"],
                        diameter=_r("bolt_clearance"),
                        height=f"{hole_h} mm",
                        operation="cut",
                        participants=[body],
                        name=f"Lug M9C hole {xm_nm} {ym_nm}",
                    )
                )
                cmds.append(
                    {
                        "command": "solid.cone",
                        "params": {
                            "base": [hx_e, dy_e, _r("lug_saddle_z0")],
                            "diameter": _r("lug_csk_d"),
                            "top_diameter": _r("bolt_clearance"),
                            "height": _r("lug_csk_h"),
                            "operation": "cut",
                            "participants": [body],
                            "name": f"Lug M9C csk {xm_nm} {ym_nm}",
                        },
                    }
                )
                # Modeled ISO 7046 M3 x 5 flush countersunk fastener (Group 2)
                sbody = f"Lug-Screw-{side.upper()}-{xm_nm}-{ym_nm}"
                parts[f"lug_screw_{side}_{xm_nm}_{ym_nm}"] = [
                    {
                        "command": "solid.cone",
                        "params": {
                            "base": [hx_e, dy_e, _r("lug_saddle_z0")],
                            "diameter": f"{_r('lug_csk_d')} - 0.1 mm",
                            "top_diameter": "2.95 mm",
                            "height": _r("lug_csk_h"),
                            "body_name": sbody,
                            "name": f"{sbody} head",
                        },
                    },
                    _cyl(
                        base=[
                            hx_e,
                            dy_e,
                            f"{_r('lug_saddle_z0')} + {_r('lug_csk_h')}",
                        ],
                        diameter="2.95 mm",
                        height=f"{_r('lug_saddle_z1')} - ({_r('lug_saddle_z0')} + {_r('lug_csk_h')})",
                        operation="join",
                        participants=[sbody],
                        name=f"{sbody} shank",
                    ),
                    _cyl(
                        base=[hx_e, dy_e, _r("lug_saddle_z1")],
                        diameter="2.45 mm",  # M3 minor diameter inside Ø2.5 tap bore
                        height=f"{_r('lug_screw_len')} - ({_r('lug_saddle_z1')} - {_r('lug_saddle_z0')})",
                        operation="join",
                        participants=[sbody],
                        name=f"{sbody} thread",
                    ),
                ]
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
        # F5: ISO 10642 M3 x 8 countersunk bolts into tapped P1 plate (both clear of MGN12)
        for nm, xe in (
            ("in", _r("flange_bolt_in_x")),
            ("out", _r("flange_bolt_out_x")),
        ):
            bx_e = _s(xe, s)
            cmds.append(
                _cyl(
                    base=[bx_e, _r("flange_y"), f"{plate_z1_e} - 0.5 mm"],
                    diameter=_r("bolt_clearance"),
                    height=f"{_r('beam_z1')} - ({plate_z1_e}) + 1 mm",
                    operation="cut",
                    participants=[body],
                    name=f"Beam bolt {side} {nm}",
                )
            )
            cmds.append(
                {
                    "command": "solid.cone",
                    "params": {
                        "base": [
                            bx_e,
                            _r("flange_y"),
                            f"{_r('beam_z1')} - {_r('beam_csk_h')}",
                        ],
                        "diameter": _r("bolt_clearance"),
                        "top_diameter": _r("beam_csk_d"),
                        "height": _r("beam_csk_h"),
                        "operation": "cut",
                        "participants": [body],
                        "name": f"Beam bolt csk {side} {nm}",
                    },
                }
            )
            sbody = f"Beam-Screw-{side.upper()}-{nm}"
            parts[f"beam_screw_{side}_{nm}"] = [
                {
                    "command": "solid.cone",
                    "params": {
                        "base": [
                            bx_e,
                            _r("flange_y"),
                            f"{_r('beam_z1')} - {_r('beam_csk_h')}",
                        ],
                        "diameter": "2.95 mm",
                        "top_diameter": f"{_r('beam_csk_d')} - 0.1 mm",
                        "height": _r("beam_csk_h"),
                        "body_name": sbody,
                        "name": f"{sbody} head",
                    },
                },
                _cyl(
                    base=[bx_e, _r("flange_y"), plate_z1_e],
                    diameter="2.95 mm",
                    height=f"{_r('beam_z1')} - {_r('beam_csk_h')} - ({plate_z1_e})",
                    operation="join",
                    participants=[sbody],
                    name=f"{sbody} shank",
                ),
                _cyl(
                    base=[bx_e, _r("flange_y"), plate_z0_e],
                    diameter="2.45 mm",  # M3 minor diameter inside Ø2.5 P1 tap hole
                    height=f"{_r('plate_t')}",
                    operation="join",
                    participants=[sbody],
                    name=f"{sbody} thread",
                ),
            ]
        # F6: Rear M3 tap holes for retractable stabilizer glide legs
        for bi, bx in enumerate(DEFAULTS["stab_bolt_xs"]):
            cmds.append(
                _cyl(
                    base=[s * bx, by0 - 0.2, _loc(p, "stab_bolt_z")],
                    axis=[0.0, 1.0, 0.0],
                    diameter=_r("m3_tap_d"),
                    height=_loc(p, "beam_d") + 0.4,
                    operation="cut",
                    participants=[body],
                    name=f"Stab tap {side} {bi}",
                )
            )
    parts["pull_beam"] = cmds

    # --- F6: Retractable rear stabilizer glide legs (Group 1, on Pull-Beam) --
    st_in = _loc(p, "stab_x_in")
    st_out = _loc(p, "stab_x_out")
    st_ft = _loc(p, "stab_flange_t")
    st_ly0 = _loc(p, "stab_leg_y0")
    st_ly1 = _loc(p, "stab_leg_y1")
    st_py1 = _loc(p, "stab_pad_y1")
    st_pz0 = _loc(p, "stab_pad_z0")
    st_ph = _loc(p, "stab_pad_h")
    beam_y1 = by0 + _loc(p, "beam_d")
    for side in ("l", "r"):
        s = sgn[side]
        sbody = f"Stabilizer-Foot-{side.upper()}"
        x0, x1 = sorted((s * st_in, s * st_out))
        px0, px1 = sorted((s * (st_in - 2.0), s * (st_out + 2.0)))
        scmds = [
            _box(
                sbody,
                center=[(x0 + x1) / 2.0, beam_y1 + st_ft / 2.0, (bz0 + 27.0) / 2.0],
                length=x1 - x0,
                width=st_ft,
                height=27.0 - bz0,
                name="Stab flange",
            ),
            _box(
                None,
                center=[
                    (x0 + x1) / 2.0,
                    (st_ly0 + st_ly1) / 2.0,
                    (st_pz0 + st_ph + bz0 + 0.5) / 2.0,
                ],
                length=x1 - x0,
                width=st_ly1 - st_ly0,
                height=(bz0 + 0.5) - (st_pz0 + st_ph),
                operation="join",
                participants=[sbody],
                name="Stab leg",
            ),
            _box(
                None,
                center=[
                    (px0 + px1) / 2.0,
                    (st_ly0 + st_py1) / 2.0,
                    st_pz0 + st_ph / 2.0,
                ],
                length=px1 - px0,
                width=st_py1 - st_ly0,
                height=st_ph,
                operation="join",
                participants=[sbody],
                name="Stab PTFE pad",
            ),
        ]
        for bi, bx in enumerate(DEFAULTS["stab_bolt_xs"]):
            scmds.append(
                _cyl(
                    base=[s * bx, beam_y1 - 0.2, _loc(p, "stab_bolt_z")],
                    axis=[0.0, 1.0, 0.0],
                    diameter=_r("bolt_clearance"),
                    height=st_ft + 0.4,
                    operation="cut",
                    participants=[sbody],
                    name=f"Stab bolt {bi}",
                )
            )
        parts[f"stabilizer_foot_{side}"] = scmds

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
        m9c_body = f"MGN9C-Carriage-{side.upper()}"
        m9c_cmds = [
            _box(
                m9c_body,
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
        for xm_nm, dsp in (("in", -1.0), ("out", 1.0)):
            for ym_nm, dyp in (("front", -1.0), ("rear", 1.0)):
                m9c_cmds.append(
                    _cyl(
                        base=[
                            _s(
                                f"{_r('inner_rail_x')} {'-' if dsp < 0 else '+'} "
                                f"{_r('mgn9c_b')} / 2",
                                s,
                            ),
                            (
                                f"{_r('mgn9c_y0')} + {_r('mgn9c_l')} / 2 "
                                f"{'-' if dyp < 0 else '+'} {_r('mgn9c_c')} / 2"
                            ),
                            f"{plate_z0_e} - {_r('mgn9c_h')} - 0.1 mm",
                        ],
                        diameter=_r("mgn9c_tap_d"),
                        height=f"{_r('mgn9c_tap_depth')} + 0.1 mm",
                        operation="cut",
                        participants=[m9c_body],
                        name=f"MGN9C M3 tap {xm_nm} {ym_nm}",
                    )
                )
        parts[f"mgn9c_carriage_{side}"] = m9c_cmds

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
            center=[0.0, _r("lip_front_cy"), f"{_r('sill_cz')} + {_r('lip_dz')}"],
            length=_r("sill_len"),
            width=_r("lip_front_d"),
            height=_r("lip_h"),
            operation="join",
            participants=[body],
            name="Front retaining lip",
        ),
        _box(
            None,
            center=[0.0, _r("lip_rear_cy"), f"{_r('sill_cz')} + {_r('lip_dz')}"],
            length=_r("sill_len"),
            width=_r("lip_rear_d"),
            height=_r("lip_h"),
            operation="join",
            participants=[body],
            name="Rear retaining lip",
        ),
        _box(
            None,
            center=[0.0, _r("pocket_cy"), f"{_r('sill_cz')} + {_r('pocket_dz')}"],
            length=_r("pocket_len"),
            width=_r("pocket_d"),
            height=_r("pocket_h"),
            operation="cut",
            participants=[body],
            name="Connector pocket",
        ),
    ]

    # --- F8: Compliant pogo-pin contact envelope (Mill-Max 854/855 class) ----
    # Oriented normal to Duo base front face at Deploy step 220 so the contact
    # plane meets Duo base at 0.000 mm with zero lateral scrub (0.75 mm working
    # compression out of 1.40 mm max stroke, 1.90 mm free height from housing).
    import math as _math

    import numpy as _np
    from scipy.optimize import root as _root

    from hardware import DUO_BOTTOM as _DB
    from hardware import DUO_FRONT as _DF
    from hardware import LOWER_T as _LT

    _travel = p["detent_dock_y"] - p["detent_home_y"]
    _dy = hy - pivot_y
    _dz = hz - pivot_z
    _front_off = _DF - hy
    _bot_off = _DB - hz
    _slot_y = (
        _loc(p, "lip_front_cy")
        + _loc(p, "lip_front_d") / 2.0
        + _loc(p, "lip_rear_cy")
        - _loc(p, "lip_rear_d") / 2.0
    ) / 2.0
    _seat_z = p["sill_cz"] + p["sill_h"] / 2.0

    def _dock_err(q):
        a, b = q
        y = (
            pivot_y
            + _travel
            + _loc(p, "stage2_stroke")
            + _dy * _math.cos(a)
            - _dz * _math.sin(a)
        )
        z = pivot_z + _dy * _math.sin(a) + _dz * _math.cos(a)
        return (
            y
            + _front_off * _math.cos(b)
            - (_bot_off + _LT / 2.0) * _math.sin(b)
            - _slot_y,
            z + _front_off * _math.sin(b) + _bot_off * _math.cos(b) - _seat_z,
        )

    _sol = _root(_dock_err, [_math.radians(103), _math.radians(62)])
    assert _sol.success
    _abs_b = float(_sol.x[1])
    _cb, _sb = _math.cos(_abs_b), _math.sin(_abs_b)
    _a_m, _b_m = float(_sol.x[0]), float(_sol.x[1])
    _fb_y = (
        pivot_y
        + _travel
        + _loc(p, "stage2_stroke")
        + _dy * _math.cos(_a_m)
        - _dz * _math.sin(_a_m)
        + _front_off * _cb
        - _bot_off * _sb
    )
    _fb_z = (
        pivot_z
        + _dy * _math.sin(_a_m)
        + _dz * _math.cos(_a_m)
        + _front_off * _sb
        + _bot_off * _cb
    )
    _zl = _loc(p, "env_z_local")
    _env_h = _loc(p, "env_h")
    # Center of top mating face sits _zl up the front face (-sin b, +cos b).
    _top_y = _fb_y - _zl * _sb
    _top_z = _fb_z + _zl * _cb
    # Box local Z axis points inward into Duo base: (+cos b, +sin b).
    # Rotate local frame by (_abs_b - pi/2) about +X so local Z = (0, cos b, sin b).
    _theta = _abs_b - _math.pi / 2.0
    _ct, _st = _math.cos(_theta), _math.sin(_theta)
    _m_env = _np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, _ct, -_st, _top_y],
            [0.0, _st, _ct, _top_z],
            [0.0, 0.0, 0.0, 1.0],
        ]
    )
    parts["contact_envelope"] = [
        _box(
            "Contact envelope",
            center=[0.0, 0.0, -_env_h / 2.0],
            length=_r("env_len"),
            width=_r("env_d"),
            height=_r("env_h"),
            name="Contact envelope",
        ),
        {
            "command": "solid.move",
            "params": {
                "bodies": ["Contact envelope"],
                "matrix": _m_env.tolist(),
                "name": "Align contact envelope to dock angle",
            },
        },
    ]

    # --- OEM stand leaves (F1/F2: clamped to pad Z=10.6, Ø4.0 pin bore) -----
    strap_y_e = f"{_r('oem_hinge_y')} - {_r('hinge_pad_offset_y')}"
    strap_z1_e = f"{_r('oem_hinge_z')} - {_r('yoke_pad_half_h')} - {_r('strap_gap')}"
    strap_z0_e = f"{strap_z1_e} - {_r('hinge_leaf_t')}"
    for side in ("l", "r"):
        s = sgn[side]
        body = f"OEM hinge leaf {side.upper()}"
        hx_e = _s(f"{_r('hinge_span')} / 2", s)
        strap_cz_e = f"{strap_z1_e} - {_r('hinge_leaf_t')} / 2"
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
                    strap_z0_e,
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
                    strap_z0_e,
                ],
                diameter=_r("hinge_leaf_d"),
                height=_r("hinge_leaf_t"),
                operation="join",
                participants=[body],
                name="Leaf round end 1",
            ),
            _box(
                None,
                center=[
                    hx_e,
                    f"{_r('oem_hinge_y')} - 5.7 mm",
                    f"{strap_z0_e} + {_r('hinge_leaf_t')} / 2",
                ],
                length=f"{_r('hinge_slot_w')} - 0.6 mm",
                width="2.6 mm",  # Y=214.0..216.6 under yoke pad (Z<=10.6)
                height=_r("hinge_leaf_t"),
                operation="join",
                participants=[body],
                name="Leaf strap bridge",
            ),
            _box(
                None,
                center=[
                    hx_e,
                    f"{_r('oem_hinge_y')} - 2.25 mm",
                    f"{strap_z0_e} + 1.9 mm",
                ],
                length=f"{_r('hinge_slot_w')} - 0.6 mm",
                width="4.5 mm",  # Y=216.5..221.0 strictly behind pad rear face 216.4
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
            # Pierce barrel Ø4.0 H7 for clevis hinge pin (F1)
            _cyl(
                base=[
                    f"{hx_e} - {_r('hinge_barrel_len')} / 2 - 0.5 mm",
                    _r("oem_hinge_y"),
                    _r("oem_hinge_z"),
                ],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_pin_bore_d"),
                height=f"{_r('hinge_barrel_len')} + 1.0 mm",
                operation="cut",
                participants=[body],
                name="Leaf barrel pin bore",
            ),
        ]
        for nm, dsp in (("inner", -1.0), ("outer", 1.0)):
            sx_e = _s(
                f"{_r('hinge_span')} / 2 {'-' if dsp < 0 else '+'} "
                f"{_r('hinge_screw_pitch')} / 2",
                s,
            )
            cmds.append(
                _cyl(
                    base=[sx_e, strap_y_e, f"{strap_z0_e} - 0.2 mm"],
                    diameter=_r("hinge_leaf_hole_d"),
                    height=f"{_r('hinge_leaf_t')} + 0.4 mm",
                    operation="cut",
                    participants=[body],
                    name=f"Leaf screw hole {nm}",
                )
            )
            cmds.append(
                {
                    "command": "solid.cone",
                    "params": {
                        "base": [sx_e, strap_y_e, strap_z0_e],
                        "diameter": _r("hinge_leaf_csk_d"),
                        "top_diameter": _r("hinge_leaf_hole_d"),
                        "height": _r("hinge_leaf_csk_h"),
                        "operation": "cut",
                        "participants": [body],
                        "name": f"Leaf screw csk {nm}",
                    },
                }
            )
            # Modeled ISO 10642 M2.5 x 6 flush countersunk fastener (Group 3)
            sbody = f"Hinge-Screw-{side.upper()}-{nm}"
            parts[f"hinge_screw_{side}_{nm}"] = [
                {
                    "command": "solid.cone",
                    "params": {
                        "base": [sx_e, strap_y_e, strap_z0_e],
                        "diameter": f"{_r('hinge_leaf_csk_d')} - 0.1 mm",
                        "top_diameter": "2.45 mm",
                        "height": _r("hinge_leaf_csk_h"),
                        "body_name": sbody,
                        "name": f"{sbody} head",
                    },
                },
                _cyl(
                    base=[sx_e, strap_y_e, f"{strap_z0_e} + {_r('hinge_leaf_csk_h')}"],
                    diameter="2.45 mm",
                    height=f"{_r('hinge_leaf_t')} - {_r('hinge_leaf_csk_h')}",
                    operation="join",
                    participants=[sbody],
                    name=f"{sbody} shank",
                ),
                _cyl(
                    base=[sx_e, strap_y_e, strap_z1_e],
                    diameter="2.00 mm",  # M2.5 minor diameter inside Ø2.05 tap bore
                    height=f"{_r('hinge_screw_len')} - {_r('hinge_leaf_t')}",
                    operation="join",
                    participants=[sbody],
                    name=f"{sbody} thread",
                ),
            ]
        parts[f"oem_leaf_{side}"] = cmds

    # --- F1 non-destructive laptop cradle (Group 4, integral clevis ears) ----
    c_in = _loc(p, "cradle_inner_half_w")
    c_t = _loc(p, "cradle_wall_t")
    c_out = c_in + c_t
    c_y0 = _loc(p, "cradle_y0")
    c_y1 = _loc(p, "cradle_y1")
    c_pz0 = _loc(p, "cradle_pan_z0")
    c_pz1 = _loc(p, "cradle_pan_z1")
    c_ly0 = _loc(p, "cradle_lip_y0")
    c_lz1 = _loc(p, "cradle_lip_z1")
    c_sz1 = _loc(p, "cradle_side_z1")
    ear_t = _loc(p, "cradle_ear_t")
    ear_r = _loc(p, "cradle_ear_r")
    ear_gap = _loc(p, "cradle_ear_gap")
    b_len = _loc(p, "hinge_barrel_len")
    cbody = "Laptop-Cradle"
    ccmds = [
        _box(
            cbody,
            center=[0.0, (c_y0 + c_y1) / 2.0, (c_pz0 + c_pz1) / 2.0],
            length=2.0 * c_out,
            width=c_y1 - c_y0,
            height=c_pz1 - c_pz0,
            name="Cradle pan",
        ),
        _box(
            None,
            center=[0.0, (c_ly0 + c_y1) / 2.0, (c_pz0 + c_lz1) / 2.0],
            length=2.0 * c_in,  # stop inboard of P1-Carrier-Plate (|X|=158.0)
            width=c_y1 - c_ly0,
            height=c_lz1 - c_pz0,
            operation="join",
            participants=[cbody],
            name="Cradle rear heel lip",
        ),
    ]
    for side in ("l", "r"):
        s = sgn[side]
        sx0, sx1 = sorted((s * c_in, s * c_out))
        ccmds.append(
            _box(
                None,
                center=[(sx0 + sx1) / 2.0, (c_y0 + c_y1) / 2.0, (c_pz0 + c_sz1) / 2.0],
                length=c_t,
                width=c_y1 - c_y0,
                height=c_sz1 - c_pz0,
                operation="join",
                participants=[cbody],
                name=f"Cradle side rail {side.upper()}",
            )
        )
        # Removable 3M micro-suction / Command strip recess on pan top
        ccmds.append(
            _box(
                None,
                center=[s * 60.0, 260.0, c_pz1 - 0.15],
                length=60.0,
                width=20.0,
                height=0.35,
                operation="cut",
                participants=[cbody],
                name=f"Cradle pad recess {side.upper()}",
            )
        )
        # Clearances through the pan for rotating barrel, E-clip, and pin head
        in_lo = hinge_span / 2.0 - b_len / 2.0 - ear_gap - ear_t
        out_lo = hinge_span / 2.0 + b_len / 2.0 + ear_gap
        slot_y0 = c_y0 - 0.1
        slot_y1 = hy + ear_r + 0.3
        for slot_nm, x_lo_abs, x_hi_abs in (
            (
                "barrel",
                hinge_span / 2.0 - b_len / 2.0 - ear_gap,
                hinge_span / 2.0 + b_len / 2.0 + ear_gap,
            ),
            (
                "eclip",
                in_lo - _loc(p, "hinge_groove_w") - _loc(p, "hinge_pin_tip") - 0.2,
                in_lo,
            ),
            (
                "head",
                out_lo + ear_t,
                out_lo + ear_t + _loc(p, "hinge_pin_head_t") + 0.3,
            ),
        ):
            sx_lo, sx_hi = sorted((s * x_lo_abs, s * x_hi_abs))
            ccmds.append(
                _box(
                    None,
                    center=[
                        (sx_lo + sx_hi) / 2.0,
                        (slot_y0 + slot_y1) / 2.0,
                        (c_pz0 + c_pz1) / 2.0,
                    ],
                    length=sx_hi - sx_lo,
                    width=slot_y1 - slot_y0,
                    height=c_pz1 - c_pz0 + 0.4,
                    operation="cut",
                    participants=[cbody],
                    name=f"Cradle {slot_nm} relief {side.upper()}",
                )
            )
        # Integral double-shear clevis ears straddling the leaf barrel
        for nm, lo_abs in (("in", in_lo), ("out", out_lo)):
            x_start = s * lo_abs if s > 0 else -(lo_abs + ear_t)
            x_mid = x_start + ear_t / 2.0
            ccmds.append(
                _cyl(
                    base=[x_start, _r("oem_hinge_y"), _r("oem_hinge_z")],
                    axis=[1.0, 0.0, 0.0],
                    diameter=2.0 * ear_r,
                    height=ear_t,
                    operation="join",
                    participants=[cbody],
                    name=f"Cradle ear {side.upper()} {nm}",
                )
            )
            ccmds.append(
                _box(
                    None,
                    center=[x_mid, hy, (hz + c_pz0 + 0.5) / 2.0],
                    length=ear_t,
                    width=2.0 * ear_r,
                    height=(c_pz0 + 0.5) - hz,
                    operation="join",
                    participants=[cbody],
                    name=f"Cradle ear neck {side.upper()} {nm}",
                )
            )
        bore_x0 = in_lo - 0.5 if s > 0 else -(out_lo + ear_t + 0.5)
        bore_len = b_len + 2.0 * ear_gap + 2.0 * ear_t + 1.0
        ccmds.append(
            _cyl(
                base=[bore_x0, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_pin_bore_d"),
                height=bore_len,
                operation="cut",
                participants=[cbody],
                name=f"Cradle clevis bore {side.upper()}",
            )
        )
        # Headed Ø3.96 clevis pin + DIN 6799 RS 3.2 groove (Group 3)
        head_t = _loc(p, "hinge_pin_head_t")
        g_w = _loc(p, "hinge_groove_w")
        tip_l = _loc(p, "hinge_pin_tip")
        span_ears = b_len + 2.0 * ear_gap + 2.0 * ear_t  # 8.60 mm
        pbody = f"Hinge-Pin-{side.upper()}"
        # Head on outboard end, groove + tip on inboard end
        in_face_abs = in_lo  # 70.70
        out_face_abs = out_lo + ear_t  # 79.30
        if s > 0:
            x_head = out_face_abs
            x_shaft = in_face_abs
            x_groove = in_face_abs - g_w
            x_tip = x_groove - tip_l
        else:
            x_head = -(out_face_abs + head_t)
            x_shaft = -out_face_abs
            x_groove = -in_face_abs
            x_tip = -in_face_abs + g_w
        parts[f"hinge_pin_{side}"] = [
            _cyl(
                pbody,
                base=[x_head, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_pin_head_d"),
                height=head_t,
                name="Pin head",
            ),
            _cyl(
                base=[x_shaft, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_pin_d"),
                height=span_ears,
                operation="join",
                participants=[pbody],
                name="Pin shaft",
            ),
            _cyl(
                base=[x_groove, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_groove_d"),
                height=g_w,
                operation="join",
                participants=[pbody],
                name="Pin RS3.2 groove",
            ),
            _cyl(
                base=[x_tip, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_pin_d"),
                height=tip_l,
                operation="join",
                participants=[pbody],
                name="Pin tip",
            ),
        ]
        # DIN 6799 RS 3.2 E-clip seated in the groove (Group 3)
        ec_t = _loc(p, "eclip_t")
        ec_x = x_groove + (g_w - ec_t) / 2.0
        ebody = f"Hinge-Eclip-{side.upper()}"
        parts[f"hinge_eclip_{side}"] = [
            _cyl(
                ebody,
                base=[ec_x, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("eclip_od"),
                height=ec_t,
                name="E-clip body",
            ),
            _cyl(
                base=[ec_x - 0.1, _r("oem_hinge_y"), _r("oem_hinge_z")],
                axis=[1.0, 0.0, 0.0],
                diameter=_r("hinge_groove_d"),
                height=ec_t + 0.2,
                operation="cut",
                participants=[ebody],
                name="E-clip bore",
            ),
            _box(
                None,
                center=[ec_x + ec_t / 2.0, hy, hz + 2.5],
                length=ec_t + 0.2,
                width=2.9,  # narrower than 3.2 mm groove for radial snap retention
                height=4.0,
                operation="cut",
                participants=[ebody],
                name="E-clip mouth",
            ),
        ]
    parts["laptop_cradle"] = ccmds

    return parts

"""Lower base halves: E11 features 1-56 (rebuilt per half), 213-220 (deployment
cutouts), 389/390/392/402/403/405 (detent drills and seats) and 852-865 (bevel
backing and underside inset combined from the E07 liner/draft tools).

One SolidCraft command list per half, self-contained: the E11 timeline builds a
single hollow body and splits it at X=0, while each half here is extruded from
its own half planform and shelled with both the top and the X=0 face open, which
leaves the two halves identical to the split result without a cross-part split
feature. The liner and draft tools are lofted shapes SolidCraft cannot rebuild
parametrically, so they are generated with OCP as STEP files that the halves
import (link=False, they are not committed) and combine, exactly as E11
features 852-865 did. Every tool plan dimension derives from width, depth and
bay_w; only the bevel band heights and clip clearances stay as offsets.

Consumed from p: width, depth, base_z, lower_h, wall, bay_w, bay_d,
bolt_clearance, insert_d, spring_x, detent_x, detent_home_y, detent_dock_y,
detent_fixed_y, detent_d, detent_depth, floor_t, bosses (E11 ids 27-34),
guides (E11 ids 15-20).
Position lists come from the parent scaffold pins, so the perimeter holes and
guide inserts always align with the master scaffold.
"""

import math
import re
from pathlib import Path

from solidcraft import cmd

DEFAULTS = {
    "bay_r": 3.5,  # handle-bay inner corner radius
    "cheek_r": 2,  # handle-bay mouth corner radius
    "mouth_w": 10,  # rear mouth cut across Y
    "mouth_h": 4,  # rear mouth cut height
    "scoop_len": 136,  # finger scoop length across X (both halves)
    "scoop_cy": 27.5,  # finger scoop centre along Y
    "scoop_roof_w": 16,  # finger scoop roof depth across Y
    "scoop_roof_h": 2.4,  # finger scoop roof thickness
    "scoop_roof_cz": 11.0,  # finger scoop roof centre height
    "scoop_wall_h": 6,  # scoop side and rear wall height
    "scoop_wall_cz": 9.0,  # scoop side and rear wall centre height
    "scoop_cut_len": 128,  # scoop opening length across X (both halves)
    "scoop_cut_w": 15,  # scoop opening depth across Y
    "scoop_cut_h": 6,  # scoop opening height
    "scoop_cut_cy": 26.0,  # scoop opening centre along Y
    "scoop_cut_cz": 6.8,  # scoop opening centre height
    "boss_d": 9.5,  # perimeter boss diameter
    "hole_z0": 3.5,  # perimeter bolt hole bottom
    "hole_h": 12,  # perimeter bolt hole height
    "guide_boss_d": 9,  # guide and spring boss diameter
    "insert_z0": 5.8,  # F4: 0.6 mm bottom margin for ISO 7046 M3x8 screw (tip Z=6.4)
    "spring_insert_z0": 7.5,  # spring insert bore bottom
    "insert_h": 6.5,  # insert bore height
    "foot_x": 174,  # foot pocket centre offset from X=0
    "foot_len": 54,  # foot pocket length across X
    "foot_w": 16,  # foot pocket width across Y
    "foot_t": 1.2,  # foot pocket depth into the floor
    "foot_ys": [48, 266],  # foot pocket centres along Y, front then rear
    "seat_len": 46,  # guide seat cut length across X
    "seat_w": 30,  # guide seat cut width across Y
    "seat_h": 5.5,  # F4: bottom Z=14.5+0.45-2.75=12.20 matches guide boss top
    "seat_lip": 0.45,  # guide seat cut top above the rim
    "cam_len": 29,  # cam arm travel cut length across X
    "cam_w": 25,  # cam arm travel cut width across Y
    "cam_h": 4.2,  # cam arm travel cut height
    "cam_cx": 68,  # cam arm travel cut centre offset from X=0
    "cam_cy_drop": 2,  # cam arm travel cut centre below the bay wall
    "cam_cz": 16.0,  # cam arm travel cut centre height
    "toe_len": 74,  # carriage toe cut length across X
    "toe_w": 5,  # carriage toe cut width across Y
    "toe_h": 16.8,  # carriage toe cut height
    "toe_cx": 36,  # carriage toe cut centre offset from X=0
    "toe_cy": 36.75,  # carriage toe cut centre along Y
    "toe_cz": 16.0,  # carriage toe cut centre height
    "exit_len": 180.4,  # rear rail exit cut length across X (clears MGN9C at 177)
    "exit_w": 11,  # rear rail exit cut width across Y
    "exit_h": 16.0,  # rear rail exit cut height (bottom flush with floor top Z=7.0)
    "exit_cx": 90,  # rear rail exit cut centre offset from X=0
    "exit_lip": 0.5,  # rear rail exit cut top above the rim
    "detent_h": 3,  # detent bore height
    "plunger_boss_d": 6.6,  # Ø6.6 boss clears MGN9C (177.0) and MGN12 (185.5)
    "plunger_boss_h": 12.8,  # Z = 7.0..19.8 (0.2 mm below P1 underside 20.0)
}

# p['bosses'] order: front, mid-1, mid-2, rear, each left then right (E11 27-34).
BOSS_STEMS = ("fl", "fr", "ml1", "mr1", "ml2", "mr2", "rl", "rr")
# p['detent_home_y'], p['detent_dock_y'], p['detent_fixed_y'] in that order
# (E11 390/392/389 and 403/405/402).
DETENT_YS = ("detent_home_y", "detent_dock_y", "detent_fixed_y")
DETENT_NAMES = ("Home seat", "Dock seat", "fixed drill")


def _s(s, expr):
    """Negate an expression for the left (-) half, keep it for the right (+)."""
    return f"-({expr})" if s < 0 else expr


def _outline(p, sign):
    """Half planform outline; sign -1 builds the left half, +1 the right."""
    m = "base"
    if sign < 0:
        return [
            [f"-{m}.width / 2", 0],
            [f"-{m}.bay_w / 2", 0],
            [f"-{m}.bay_w / 2", f"{m}.bay_d"],
            [0, f"{m}.bay_d"],
            [0, f"{m}.depth"],
            [f"-{m}.width / 2", f"{m}.depth"],
        ]
    return [
        [0, f"{m}.bay_d"],
        [f"{m}.bay_w / 2", f"{m}.bay_d"],
        [f"{m}.bay_w / 2", 0],
        [f"{m}.width / 2", 0],
        [f"{m}.width / 2", f"{m}.depth"],
        [0, f"{m}.depth"],
    ]


def _detents(p, sign, side, body):
    """F7: integral M5 ball-spring plunger boss at (detent_x, detent_fixed_y)."""
    return [
        cmd(
            "solid.cylinder",
            name=f"{side} plunger boss",
            base=[
                _s(sign, "base.detent_x"),
                p["detent_fixed_y"],
                "base.base_z + base.floor_t",
            ],
            diameter="base.plunger_boss_d",
            height="base.plunger_boss_h",
            operation="join",
            participants=[body],
        ),
        cmd(
            "solid.cylinder",
            name=f"{side} plunger tap",
            base=[
                _s(sign, "base.detent_x"),
                p["detent_fixed_y"],
                "base.base_z + base.floor_t + base.plunger_boss_h - base.detent_depth",
            ],
            diameter="base.detent_d",
            height="base.detent_depth + 0.2 mm",
            operation="cut",
            participants=[body],
        ),
    ]


def _deployment_cuts(p, sign, side, body):
    """E11 213-216 and 217-220: guide seat, cam arm travel, carriage toe and
    rear rail exit cutouts."""
    m = "base"
    rim = f"{m}.base_z + {m}.lower_h"
    # The guide seat straddles the guide plate, whose edges sit plate_margin_out
    # around the outer guide boss and plate_margin_in around the inner one;
    # front.py derives the same plate extent from p['guides'], keep them in step.
    bosses = sorted((g[0] for g in p["guides"][:4] if g[0] * sign > 0), key=abs)
    seat_cx = (
        bosses[1]
        + sign * p["plate_margin_out"]
        + bosses[0]
        - sign * p["plate_margin_in"]
    ) / 2
    return [
        cmd(
            "solid.box",
            name=f"Guide seat {side}",
            center=[seat_cx, f"{m}.bay_d", f"{rim} + {m}.seat_lip"],
            length="base.seat_len",
            width="base.seat_w",
            height="base.seat_h",
            operation="cut",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name=f"Cam arm travel {side}",
            center=[
                _s(sign, f"{m}.cam_cx"),
                f"{m}.bay_d - {m}.cam_cy_drop",
                f"{m}.cam_cz",
            ],
            length="base.cam_len",
            width="base.cam_w",
            height="base.cam_h",
            operation="cut",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name=f"Carriage toe {side}",
            center=[_s(sign, f"{m}.toe_cx"), f"{m}.toe_cy", f"{m}.toe_cz"],
            length="base.toe_len",
            width="base.toe_w",
            height="base.toe_h",
            operation="cut",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name=f"Rear rail exit {side}",
            center=[
                _s(sign, f"{m}.exit_cx"),
                f"{m}.depth - 2",
                f"{rim} + {m}.exit_lip",
            ],
            length="base.exit_len",
            width="base.exit_w",
            height="base.exit_h",
            operation="cut",
            participants=[body],
        ),
    ]


def _bosses_and_holes(p, sign, side, body):
    """E11 15-42: guide and spring bosses with insert bores from p['guides'],
    perimeter bosses with bolt holes from p['bosses']."""
    out = []
    pins = sorted((g for g in p["guides"] if g[0] * sign > 0), key=lambda g: abs(g[0]))
    guide_pins = [g for g in pins if abs(g[0]) < p["spring_x"]]
    for x, y, z, h in pins:
        spring = abs(x) >= p["spring_x"]
        number = "" if spring else str(1 + [g[0] for g in guide_pins].index(x))
        kind = "Spring_Boss" if spring else "Guide_Boss"
        out.append(
            cmd(
                "solid.cylinder",
                name=f"{kind}_{side}{number}",
                base=[x, y, z],
                height=h,
                diameter="base.guide_boss_d",
                operation="join",
                participants=[body],
            )
        )
        z0 = "base.spring_insert_z0" if spring else "base.insert_z0"
        kind = "Spring_Insert" if spring else "Guide_Insert"
        out.append(
            cmd(
                "solid.cylinder",
                name=f"{kind}_{side}{number}",
                base=[x, y, z0],
                height="base.insert_h",
                diameter="base.insert_d",
                operation="cut",
                participants=[body],
            )
        )
    for stem, (x, y, z, h) in zip(BOSS_STEMS, p["bosses"]):
        if x * sign <= 0:
            continue
        tag = stem.upper()
        out.append(
            cmd(
                "solid.cylinder",
                name=f"Perim_Boss_{tag}",
                base=[x, y, z],
                height=h,
                diameter="base.boss_d",
                operation="join",
                participants=[body],
            )
        )
        out.append(
            cmd(
                "solid.cylinder",
                name=f"Perim_Hole_{tag}",
                base=[x, y, "base.hole_z0"],
                height="base.hole_h",
                diameter="base.bolt_clearance",
                operation="cut",
                participants=[body],
            )
        )
    return out


def _tools(p, out):
    """Rebuild the E07 liner and draft tools with OCP, exactly as scratch
    form7.py base() did: a ruled-loft rib behind the deck bevel (Liner) and the
    underside inset trim solid (Draft), each pre-clipped to its half. Plan
    dimensions derive from width, depth and bay_w; band heights and clip
    clearances are the E07 design offsets."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakeEdge,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_MakePolygon,
        BRepBuilderAPI_MakeWire,
    )
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakePrism
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.gp import gp_Pnt, gp_Vec
    from OCP.GProp import GProp_GProps
    from OCP.Interface import Interface_Static
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer

    w2 = p["width"] / 2  # 218
    d = p["depth"]  # 308
    bw2 = p["bay_w"] / 2  # 80
    r = p["outer_r"]  # 20
    bz = p["base_z"]  # 4

    def rounded_section(inset, z):
        """Case planform inset by `inset`: corner arcs of radius r-inset tangent
        to all four edges (front edge y=0, so arc centres sit at y=r and
        y=depth-r), edges at width/2-inset and depth-inset."""
        rad = r - inset
        cx, y0, y1 = w2 - r, r, d - r
        w = BRepBuilderAPI_MakeWire()
        pts = []
        for x, y, a in [(cx, y0, -90), (cx, y1, 0), (-cx, y1, 90), (-cx, y0, 180)]:

            def pt(deg, x=x, y=y):
                return gp_Pnt(
                    x + rad * math.cos(math.radians(deg)),
                    y + rad * math.sin(math.radians(deg)),
                    z,
                )

            if pts:
                w.Add(BRepBuilderAPI_MakeEdge(pts[-1], pt(a)).Edge())
            pts.extend([pt(a), pt(a + 90)])
            w.Add(
                BRepBuilderAPI_MakeEdge(
                    GC_MakeArcOfCircle(pt(a), pt(a + 45), pt(a + 90)).Value()
                ).Edge()
            )
        w.Add(BRepBuilderAPI_MakeEdge(pts[-1], pts[0]).Edge())
        return w.Wire()

    def loft(a, b):
        k = BRepOffsetAPI_ThruSections(True, True)
        k.AddWire(rounded_section(*a))
        k.AddWire(rounded_section(*b))
        k.Build()
        return k.Shape()

    def prism(yz):
        poly = BRepBuilderAPI_MakePolygon()
        for y, z in yz:
            poly.Add(gp_Pnt(-(w2 + 12), y, z))
        poly.Close()
        return BRepPrimAPI_MakePrism(
            BRepBuilderAPI_MakeFace(poly.Wire()).Face(), gp_Vec(2 * (w2 + 12), 0, 0)
        ).Shape()

    def box(x, y, z, X, Y, Z):
        return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), gp_Pnt(X, Y, Z)).Shape()

    def cut(a, b):
        return BRepAlgoAPI_Cut(a, b).Shape()

    def join(a, b):
        return BRepAlgoAPI_Fuse(a, b).Shape()

    def common(a, b):
        return BRepAlgoAPI_Common(a, b).Shape()

    def vol(shape):
        g = GProp_GProps()
        BRepGProp.VolumeProperties_s(shape, g)
        return g.Mass()

    def save(shape, name):
        assert BRepCheck_Analyzer(shape).IsValid(), name
        writer = STEPControl_Writer()
        Interface_Static.SetIVal_s("write.precision.mode", 2)
        Interface_Static.SetRVal_s("write.precision.val", 0.003)
        writer.Transfer(shape, STEPControl_AsIs)
        path = out / f"{name}.step"
        writer.Write(str(path))
        # The CLI names imported bodies after the STEP product name; the writer
        # leaves the translator default (with an index suffix) in both product
        # fields, so patch every occurrence.
        text = path.read_text(encoding="utf8", errors="replace")
        patched, count = re.subn(
            r"Open CASCADE STEP translator 8\.0 \d+", f"Tool {name}", text
        )
        assert count, f"{name}: no product name found in STEP"
        path.write_text(patched, encoding="utf8")
        print(f"{name}: {vol(shape):.2f} mm^3 -> {path}", flush=True)
        return path.resolve()

    # Rib band behind the deck bevel: shell loft minus a tapered void, plus the
    # front wedge of the shell. A rear clearance box trims the rib and the inset
    # tool over the rail-exit region, and a box around the handle bay keeps the
    # rib clear of it. Recipe verified identical to the E07 artifacts the E11
    # combines consumed (symmetric difference 0).
    z0, z1 = bz + 2.6, bz + p["lower_h"] - 2.75  # 6.6, 11.75
    shell = loft((2, z0), (2, z1))
    void = loft((5, z0), (3.1, z1))
    rib = cut(shell, void)
    rib = join(rib, common(shell, prism([(2, z0), (10.7, z0), (4.5, z1), (2, z1)])))
    rib = cut(
        rib,
        box(
            -(bw2 + 2.4), -5, bz + 1, bw2 + 2.4, p["bay_d"] + 5, bz + p["lower_h"] + 0.5
        ),
    )
    # Underside inset tool: the slab under the floor minus the drafted mask that
    # keeps a rim around the walls.
    mask = common(
        loft((4.25, bz - 1), (-0.75, bz + p["lower_h"] - 1.5)),
        prism(
            [
                (10.3, bz - 1),
                (-0.7, bz + p["lower_h"] - 1.5),
                (d + 12, bz + p["lower_h"] - 1.5),
                (d + 12, bz - 1),
            ]
        ),
    )
    tool = cut(
        box(-(w2 + 12), -5, p["wall"], w2 + 12, d + 2, bz + p["lower_h"] - 1.55), mask
    )
    tools = {}
    for side in ("L", "R"):
        # Rear clearance over the rail-exit region, mirrored per half: the trim
        # starts 38 mm inboard of the side wall (|X|=180) and runs across the centre.
        if side == "L":
            rear = box(
                -(w2 - 38), d - 8, bz - 1, w2 + 12, d + 2, bz + p["lower_h"] - 0.5
            )
            half = box(-(w2 + 22), -10, 0, 0, d + 2, 16)
        else:
            rear = box(
                -(w2 + 12), d - 8, bz - 1, w2 - 38, d + 2, bz + p["lower_h"] - 0.5
            )
            half = box(0, -10, 0, w2 + 22, d + 2, 16)
        tools[f"liner_{side.lower()}"] = save(
            common(half, cut(rib, rear)), f"Liner-{side}"
        )
        tools[f"draft_{side.lower()}"] = save(
            common(half, cut(tool, rear)), f"Draft-{side}"
        )
    return tools


def _half(p, sign, tools):
    sign = 1 if sign > 0 else -1
    side = "R" if sign > 0 else "L"
    body = "Lower_RR" if sign > 0 else "Lower_RL"
    m = "base"
    commands = [
        cmd(
            "sketch.create",
            plane="XY",
            offset=f"{m}.base_z",
            name=f"Lower_Planform_{side}",
        ),
        # The expression coordinates bind the outline to the shared parameters
        # and solve the sketch to 0 dof without extra constraints.
        cmd("sketch.line", points=_outline(p, sign), closed=True),
        cmd("sketch.finish"),
        cmd(
            "solid.extrude",
            name="Lower_Body",
            body_name=body,
            distance=f"{m}.lower_h",
            operation="new",
        ),
        cmd(
            "solid.fillet",
            name="Lower_Outer_Corners",
            body=body,
            edges=[
                [sign * p["width"] / 2, 0, p["base_z"] + p["lower_h"] / 2],
                [sign * p["width"] / 2, p["depth"], p["base_z"] + p["lower_h"] / 2],
            ],
            radius=f"{m}.outer_r",
        ),
        cmd(
            "solid.fillet",
            name="Lower_Bay_Corners",
            body=body,
            edges=[[sign * p["bay_w"] / 2, p["bay_d"], p["base_z"] + p["lower_h"] / 2]],
            radius=f"{m}.bay_r",
        ),
        cmd(
            "solid.fillet",
            name="Lower_Cheek_Corners",
            body=body,
            edges=[[sign * p["bay_w"] / 2, 0, p["base_z"] + p["lower_h"] / 2]],
            radius=f"{m}.cheek_r",
        ),
        cmd(
            "solid.shell",
            name="Lower_Shell",
            body=body,
            faces=[
                [sign * 100, p["depth"] / 2, p["base_z"] + p["lower_h"]],
                [0, p["depth"] / 2, p["base_z"] + p["lower_h"] / 2],
            ],
            thickness=f"{m}.wall",
        ),
        cmd(
            "solid.offset_face",
            name="Lower_Floor_Thickness",
            body=body,
            faces=[[sign * 100, p["depth"] / 2, p["base_z"] + p["wall"]]],
            distance=f"{m}.floor_t - {m}.wall",
        ),
        cmd(
            "solid.box",
            name="Lower_Rear_Mouth_Cut",
            center=[
                _s(sign, f"({m}.width / 2 - {m}.outer_r) / 2"),
                f"{m}.depth - 2",
                f"{m}.base_z + {m}.lower_h - 1.25",
            ],
            length=f"{m}.width / 2 - {m}.outer_r",
            width="base.mouth_w",
            height="base.mouth_h",
            operation="cut",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name="Finger_Scoop_Roof",
            center=[
                _s(sign, f"{m}.scoop_len / 4"),
                f"{m}.scoop_cy",
                f"{m}.scoop_roof_cz",
            ],
            length=f"{m}.scoop_len / 2",
            width="base.scoop_roof_w",
            height="base.scoop_roof_h",
            operation="join",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name="Finger_Scoop_RearWall",
            center=[
                _s(sign, f"{m}.scoop_len / 4"),
                f"{m}.scoop_cy + {m}.scoop_roof_w / 2",
                f"{m}.scoop_wall_cz",
            ],
            length=f"{m}.scoop_len / 2",
            width=f"{m}.wall",
            height="base.scoop_wall_h",
            operation="join",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name=f"Finger_Scoop_Side{side}",
            center=[
                _s(sign, f"{m}.scoop_len / 2 - {m}.wall / 2"),
                f"{m}.scoop_cy",
                f"{m}.scoop_wall_cz",
            ],
            length=f"{m}.wall",
            width="base.scoop_roof_w",
            height="base.scoop_wall_h",
            operation="join",
            participants=[body],
        ),
        cmd(
            "solid.box",
            name="Finger_Scoop_Cutout",
            center=[
                _s(sign, f"{m}.scoop_len / 4 - 2"),
                f"{m}.scoop_cut_cy",
                f"{m}.scoop_cut_cz",
            ],
            length=f"{m}.scoop_len / 2 - 4",
            width="base.scoop_cut_w",
            height="base.scoop_cut_h",
            operation="cut",
            participants=[body],
        ),
    ]
    commands += _bosses_and_holes(p, sign, side, body)
    for stem, y in zip(("f", "r"), p["foot_ys"]):
        commands.append(
            cmd(
                "solid.box",
                name=f"Foot_Pocket_{stem.upper()}{side}",
                center=[_s(sign, f"{m}.foot_x"), y, f"{m}.base_z + {m}.foot_t / 2"],
                length="base.foot_len",
                width="base.foot_w",
                height="base.foot_t",
                operation="cut",
                participants=[body],
            )
        )
    commands += _deployment_cuts(p, sign, side, body)
    commands += _detents(p, sign, side, body)
    # F3: underside ISO 10642 M3 countersinks for the 4 subframe floor bolts
    for i in (1, 2):
        commands.append(
            cmd(
                "solid.cone",
                name=f"Subframe bolt csk {side}{i}",
                base=[
                    sign * p["subframe_bolt_x"],
                    p[f"subframe_bolt_y{i}"],
                    "base.base_z",
                ],
                diameter="6.8 mm",
                top_diameter="base.bolt_clearance",
                height="1.86 mm",
                operation="cut",
                participants=[body],
            )
        )
    stem = side.lower()
    commands += [
        cmd(
            "file.insert_step",
            path=str(tools[f"liner_{stem}"]),
            name=f"Liner {side}",
            flatten=True,
            link=False,
            names="product",
        ),
        cmd(
            "solid.combine",
            name=f"{side} bevel backing",
            target=body,
            tools=[f"Tool Liner-{side}"],
            operation="join",
            keep_tools=False,
        ),
        cmd(
            "file.insert_step",
            path=str(tools[f"draft_{stem}"]),
            name=f"Draft {side}",
            flatten=True,
            link=False,
            names="product",
        ),
        cmd(
            "solid.combine",
            name=f"{side} inset underside",
            target=body,
            tools=[f"Tool Draft-{side}"],
            operation="cut",
            keep_tools=False,
        ),
    ]
    return commands


def build(p, out):
    """Return lower halves plus F6 EPDM rubber feet seated on desk Z=0."""
    out = Path(out)
    tools = _tools(p, out)
    parts = {"lower_rl": _half(p, -1, tools), "lower_rr": _half(p, 1, tools)}
    foot_top = p["base_z"] + DEFAULTS["foot_t"]
    for side, sign in (("l", -1), ("r", 1)):
        for pos, y in (("f", DEFAULTS["foot_ys"][0]), ("r", DEFAULTS["foot_ys"][1])):
            bname = f"Rubber-Foot-{pos.upper()}{side.upper()}"
            parts[f"rubber_foot_{pos}{side}"] = [
                cmd(
                    "solid.box",
                    name=bname,
                    body_name=bname,
                    center=[sign * DEFAULTS["foot_x"], y, foot_top / 2.0],
                    length=DEFAULTS["foot_len"],
                    width=DEFAULTS["foot_w"],
                    height=foot_top,
                )
            ]
    return parts

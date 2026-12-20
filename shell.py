"""HX-214 E11 upper deck shells (Deck-L / Deck-R), parametric rebuild.

Generates the two curved roof shells over the keyboard bays: E10-contour roof
surface, UHK bezel keyboard openings, YubiKey mount features, dock slot,
ventilation, seating bosses, mouths and the E11 stiffener rib set.

The roof surfaces are exact cubic B-spline height fields over world (x, y):
the E06-lineage surface definitions embedded in ``shell_surfdata`` (poles
extracted once from the original generator's curves, so no frozen shells are
imported at runtime), reshaped pole-wise by the E10 contour field exactly as
the original ``e10_build`` step did (rear shoulder swell, taut rear ramp,
front-nose ease, with the keyboard-opening and YubiKey zones locked).

Geometry is generated with Python OCP and written as STEP.

Public API:
    build(p, out) -> {"deck_l": Path, "deck_r": Path}
    DEFAULTS      -> module-local parameter defaults; values present in ``p``
                     override them.  Shared parameters (width, depth, wall,
                     bay_w, slot_w, bolt_clearance, insert_d, deck_pitch,
                     pitch_y, pitch_z, key_sink, key_shift, frames,
                     yk_frames, bosses) are read from ``p`` only.
"""

from __future__ import annotations

import base64
import math
import zlib
from pathlib import Path

import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakePolygon,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakePrism,
)
from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
from OCP.GC import GC_MakeArcOfCircle
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Ax2, gp_Dir, gp_Lin, gp_Pnt, gp_Trsf, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.Interface import Interface_Static
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import (
    TopAbs_EDGE,
    TopAbs_FACE,
    TopAbs_SOLID,
    TopAbs_VERTEX,
    TopAbs_WIRE,
)
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

from shell_surfdata import RECTS, SURF

DEFAULTS = {
    # Deck datum and envelope (underside = base_z + lower_h from shared params).
    "cap_z_top": 94.5,  # envelope prism top (above roof crown 84)
    "cav_z_bot": 0.0,  # cavity prism bottom
    "cav_z_top": 90.0,  # cavity prism top
    "prism_drop": 110.0,  # surface prism depth for the caps
    "rim_fillet_r": 4.5,  # rolled front, corner, and side rim
    "shoulder_fair_x": 194.0,  # inboard start of C1 outer shoulder roll
    "shoulder_wall_min": 3.4,  # minimum outer-to-inner Z clearance along shoulder
    "deck_brow_y0": 34.0,  # front Y where the YubiKey brow blends into deck_pitch
    "deck_brow_y1": 76.0,  # front Y where full deck_pitch begins
    "deck_lift_y1": 60.0,  # front Y where full deck_lift finishes (clears PCBs)
    "deck_rear_y0": 197.0,  # rear Y where deck_pitch tapers back to the dock ramp
    "deck_rear_y1": 216.0,  # rear Y where deck_pitch reaches zero
    "side_edge_z0": 21.0,  # front nose height at |X|=width/2, Y=0
    "side_edge_s0": 0.34,  # front tangent slope of the side-edge curve
    "side_edge_top": 53.0,  # flat rear side-edge height (Y in flat_y0..flat_y1)
    "side_edge_flat_y0": 195.0,  # start of straight rear side-wall top edge
    "side_edge_flat_y1": 288.0,  # end of straight rear side-wall top edge
    "side_edge_z_rear": 46.7,  # rear corner height at |X|=width/2, Y=depth
    "side_edge_s_rear": -0.18,  # rear tangent slope at Y=depth
    # Keyboard opening (bezel-template prisms, UHK-local frame).
    "kb_bezel_z": 14.1,  # bezel template wire plane (local z)
    "kb_wire_max_span": 130.0,  # keep wires with y-span below this
    "kb_prism_top_off": 10.0,  # prism top = bezel_z + top_off - key_sink
    "kb_prism_drop": 46.0,  # prism length below its top plane
    # Recess clearance box over the recessed UHK modules (UHK-local corners).
    "recess_x_l": (-69.6, 72.1),
    "recess_x_r": (-79.1, 78.1),
    "recess_y": (-48.0, 51.25),
    "recess_z": (-4.8, -0.2),
    # F9: local cluster-plate relief in UHK-L local frame (tracks deck_pitch).
    "cluster_relief_l": (70.0, 115.0, -60.0, -14.5, 6.8, 9.8),
    # Parting-line reveal ring (exact e10_build values).
    "reveal_z0": 14.45,
    "reveal_z1": 15.40,
    "reveal_out_inset": -2.0,
    "reveal_in0": 0.90,
    "reveal_in1": -0.05,
    "reveal_handle_x": 80.2,  # keep-away band over the handle bay
    "reveal_handle_y1": 22.0,
    "reveal_rear_x": 164.0,  # keep-away band over the rear mouth
    "reveal_rear_y0": 302.0,
    # Handle bay opening.
    "handle_cy": 6.0,
    "handle_d": 28.0,
    "handle_z0": -1.0,
    "handle_h": 90.0,
    "handle_r": 3.5,
    # Rear mouths: deep centre mouth plus wide shallow dock mouth.
    "rear_mouth_cy": 307.0,
    "rear_mouth_d": 18.0,
    "rear_mouth_z0": -1.0,
    "rear_mouth_h": 41.5,
    "wide_mouth_x": 198.0,
    "wide_mouth_y0": 300.0,
    "wide_mouth_y1": 315.0,
    "wide_mouth_z0": 11.5,
    "wide_mouth_z1": 28.5,
    # Dock slot in the rear roof (Dock-sill 317.8 x 26.8 centred y 254, z 78).
    "dock_slot_z1": 95.0,
    # Sill pads under the dock slot (x = +/-45 / +/-123 stations).
    "pad_w": 12.0,
    "pad_y0": 234.5,
    "pad_y1": 265.0,
    "pad_z0": 72.0,
    "pad_web_y1": 240.5,  # north web runs up to the inner ceiling
    "pad_web_top": 80.0,
    # Joinery lug bores through the centre columns (axis X).
    "bore_r": 1.8,
    "bore_x0": -16.0,
    "bore_len": 32.0,
    "bore1_y": 69.0,
    "bore1_z": 53.0,
    "bore2_y": 237.0,
    "bore2_z": 63.0,
    # Seating bosses (positions from p['bosses'], heights deck-local).
    "boss_r": 4.75,
    "boss_h_front": 10.0,
    "boss_h_rear": 14.0,
    "boss_front_y": 30.0,
    "boss_hole_z0": 13.8,
    "boss_hole_len": 6.7,
    # Ventilation: rear slot + 18 flutes.
    "vent_cy": 262.0,
    "vent_cz": 70.0,
    "vent_w": 36.0,
    "vent_d": 9.0,
    "vent_h": 25.0,
    "vent_r": 4.49,
    "flute_n": 18,
    "flute_x0": -160.0,
    "flute_pitch": 7.5,
    "flute_w": 2.8,
    "flute_cy": 273.0,
    "flute_d": 34.0,
    "flute_z0": 57.0,
    "flute_h": 40.0,
    "flute_r": 1.39,
    # E11 stiffener ribs (probe-embedded monocoque set).
    "rib_embed": 0.8,  # embed into the inner ceiling
    "rib_floor_z": 34.5,  # spine / rear-rib bottom chord level
    "rib_chord_t": 3.0,  # spine bottom chord thickness
    "fb_y": (42.0, 45.2),  # front shear bulkhead y-band
    "fb_x": 134.0,  # front bulkhead x reach
    "fb_reliefs": (
        (14.0, 46.0, 14.0, 38.0),
        (58.0, 88.0, 14.0, 36.0),
        (100.0, 123.0, 14.0, 32.0),
    ),
    "ow_x": (131.0, 134.0),  # outboard front wing web
    "ow_y": (43.0, 56.5),
    "ow_probe_x": 132.5,
    "ow_fallback_z": 52.0,
    "ow_window": (46.5, 53.0, 16.0, 34.0),
    "spine_probe_x": 1.3,
    "spine_web_x": 2.6,
    "spine_chord_x": 6.0,
    "spine_y": (43.0, 225.0),
    "spine_stations": (
        43.0,
        55.0,
        62.0,
        78.0,
        100.0,
        130.0,
        160.0,
        190.0,
        205.0,
        219.0,
    ),
    "spine_fallback_z": 66.0,
    "spine_min_z": 42.0,
    "spine_probe_zmin": 32.0,
    "spine_reliefs": ((70.0, 100.0), (120.0, 150.0), (170.0, 200.0)),
    "spine_relief_z": (40.0, 56.0),
    "spine_bolt_ys": (60.0, 110.0, 160.0, 210.0),
    "spine_bolt_z": 44.0,
    "spine_bolt_x0_r": -0.5,  # R bolt/bore start; L mirrors to -3.5
    "spine_bolt_len": 4.5,
    "spine_bore_y": 69.0,
    "spine_bore_z": 53.0,
    "lug_bore_d": 3.6,  # front centreline joinery lug bore
    "rr_y": (222.0, 225.0),  # rear ramp transverse rib (clears lifted carriers)
    "rr_x": 155.0,
    "rr_floor_z": 54.0,  # clears subframe rear crossbar and carrier tabs
    "rr_probe_y": 223.5,
    "rr_fallback_z": 72.0,
    "rr_probe_zmin": 32.0,
    "rr_reliefs": ((20.0, 60.0), (74.0, 114.0), (126.0, 146.0)),
    "rr_relief_z": (58.0, 74.0),
    "front_col_w": 12.0,  # front joinery column width (clears Cluster-board)
    # YubiKey mount (key-local frame from p['yk_frames']).
    "yk_boss_r": 4.9,
    "yk_boss_zoff": -8.6,
    "yk_boss_h": 7.3,
    "yk_pocket": (30.42, -9.45, 64.95, 9.45, 6.0, 1.35),
    "yk_neck": (25.7, -5.55, 33.0, 5.55, 6.0, 0.45),
    "yk_hole_zoff": -6.9,
    "yk_hole_h": 7.2,
    "yk_hole_r": 2.0,
    "yk_cone_zoff": -0.45,
    "yk_cone_h": 0.45,
    "yk_cone_r1": 2.0,
    "yk_cone_r2": 2.45,
}


def _prm(p: dict, key: str):
    """p value if present, else module default; shared keys must come from p."""
    if key in p:
        return p[key]
    return DEFAULTS[key]


# ---------------------------------------------------------------- OCP helpers


def _load_step(path: Path):
    r = STEPControl_Reader()
    r.ReadFile(str(path))
    r.TransferRoots()
    return r.OneShape()


def _parts(shape, kind=TopAbs_SOLID):
    e = TopExp_Explorer(shape, kind)
    while e.More():
        yield e.Current()
        e.Next()


def _vol(shape) -> float:
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, g)
    return g.Mass()


def _bb(shape) -> np.ndarray:
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    return np.array([b.CornerMin().Coord(), b.CornerMax().Coord()])


def _valid(shape):
    n = len(list(_parts(shape, TopAbs_SOLID)))
    return BRepCheck_Analyzer(shape).IsValid(), n


def _xf(shape, m: np.ndarray):
    t = gp_Trsf()
    t.SetValues(*m[:3, :].flatten())
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def _op(cls, a, b):
    r = cls(a, b)
    assert r.IsDone(), cls.__name__
    return r.Shape()


def _cut(a, b):
    return _op(BRepAlgoAPI_Cut, a, b)


def _fuse(a, b):
    return _op(BRepAlgoAPI_Fuse, a, b)


def _common(a, b):
    return _op(BRepAlgoAPI_Common, a, b)


def _tidy(shape):
    u = ShapeUpgrade_UnifySameDomain(shape, True, True, False)
    u.Build()
    return u.Shape()


def _assert_one(shape, tag):
    ok, n = _valid(shape)
    assert ok and n == 1, f"{tag}: valid={_valid(shape)}"


def _boxc(x, y, z, w, d, h):
    """Centre-form box: centred (x, y) on base z, size w x d x h."""
    return BRepPrimAPI_MakeBox(gp_Pnt(x - w / 2.0, y - d / 2.0, z), w, d, h).Shape()


def _box(x0, y0, z0, x1, y1, z1):
    """Corner-form box."""
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def _roundbox_v(x, y, z, w, d, h, r):
    """Centre-form box with its vertical edges filleted (roundbox)."""
    s = _boxc(x, y, z, w, d, h)
    fil = BRepFilletAPI_MakeFillet(s)
    for e in _parts(s, TopAbs_EDGE):
        a, b = [BRep_Tool.Pnt_s(TopoDS.Vertex(v)) for v in _parts(e, TopAbs_VERTEX)]
        if abs(a.Z() - b.Z()) > 0.1:
            fil.Add(r, TopoDS.Edge(e))
    fil.Build()
    assert fil.IsDone()
    return fil.Shape()


def _cyl_z(x, y, z, r, h):
    return BRepPrimAPI_MakeCylinder(
        gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)), r, h
    ).Shape()


def _cyl_x(x0, y, z, length, d):
    return BRepPrimAPI_MakeCylinder(
        gp_Ax2(gp_Pnt(x0, y, z), gp_Dir(1, 0, 0)), d / 2.0, length
    ).Shape()


def _cone_z(x, y, z, r1, r2, h):
    return BRepPrimAPI_MakeCone(
        gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)), r1, r2, h
    ).Shape()


def _poly_rib_xz(pts_xz, y0, y1):
    """Extrude a closed XZ polygon along Y from y0 to y1."""
    poly = BRepBuilderAPI_MakePolygon()
    for x, z in pts_xz:
        poly.Add(gp_Pnt(float(x), float(y0), float(z)))
    poly.Close()
    face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, y1 - y0, 0)).Shape()


def _poly_rib_yz(pts_yz, x0, x1):
    """Extrude a closed YZ polygon along X from x0 to x1."""
    poly = BRepBuilderAPI_MakePolygon()
    for y, z in pts_yz:
        poly.Add(gp_Pnt(float(x0), float(y), float(z)))
    poly.Close()
    face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(x1 - x0, 0, 0)).Shape()


# ------------------------------------------------------------- roof surfaces


def _arr(kind, data):
    a = kind(1, len(data))
    for i, v in enumerate(data):
        a.SetValue(i + 1, v)
    return a


def _surface(sd) -> Geom_BSplineSurface:
    """Rebuild an exact B-spline height field from the embedded definition."""
    nu, nv = sd["shape"]
    poles = (
        np.frombuffer(zlib.decompress(base64.b64decode(sd["poles"])), dtype=np.float32)
        .reshape(nu, nv, 3)
        .astype(np.float64)
    )
    uk = np.frombuffer(zlib.decompress(base64.b64decode(sd["uk"])), dtype=np.float64)
    um = np.frombuffer(zlib.decompress(base64.b64decode(sd["um"])), dtype=np.int32)
    vk = np.frombuffer(zlib.decompress(base64.b64decode(sd["vk"])), dtype=np.float64)
    vm = np.frombuffer(zlib.decompress(base64.b64decode(sd["vm"])), dtype=np.int32)
    arr2 = Array2_gp_Pnt(1, nu, 1, nv)
    for (i, j), _ in np.ndenumerate(poles[:, :, 0]):
        arr2.SetValue(i + 1, j + 1, gp_Pnt(*poles[i, j]))
    return Geom_BSplineSurface(
        arr2,
        _arr(Array1_double, uk),
        _arr(Array1_double, vk),
        _arr(Array1_int, um),
        _arr(Array1_int, vm),
        sd["udeg"],
        sd["vdeg"],
    )


def _smooth(x, a, b):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def _contour_dz(x, y, u0: Geom_BSplineSurface, u_in: Geom_BSplineSurface) -> float:
    """E10 contour delta: taut rear ramp and front-nose ease.

    Numeric recipe of the original e10_build.compute_target_dz with the
    reference surfaces passed in (E06-lineage outer and inner skins), omitting
    the localized rear-shoulder swell that produced an S-curve bulge.
    """
    ax = abs(x)
    z0 = u0.Value(x, y).Z()
    zi = u_in.Value(x, y).Z()
    dz = 0.0

    if ax < 213.0 and y > 192.0 and y < 232.0:
        ys, ye = 196.0, 228.0
        z_s = u0.Value(x, ys).Z()
        z_e = u0.Value(x, ye).Z()
        q = _smooth(y, 200.0, 217.0)
        z_ramp = z_s + (z_e - z_s) * q
        w_end = _smooth(232.0 - y, 0.0, 9.0)
        w_ramp = _smooth(213.0 - ax, 0.0, 18.0) * _smooth(y, 193.0, 200.0) * w_end
        delta_r = max(-0.5, min(3.4, z_ramp - z0))
        dz += delta_r * w_ramp

    if ax > 74.0 and ax < 213.0 and y > 8.0 and y < 56.0:
        wx_f = _smooth(ax, 76.0, 118.0) * _smooth(212.0 - ax, 0.0, 52.0)
        wy_f = _smooth(y, 9.0, 24.0) * _smooth(56.0 - y, 0.0, 20.0)
        dz_f = -1.35 * wx_f * wy_f
        dz += max(dz_f, (zi + 3.25) - z0)
    return dz


def _hits_any(lo, hi, a, b, rects, pad=0.15):
    for x0, x1, y0, y1 in rects:
        if hi >= x0 - pad and lo <= x1 + pad and b >= y0 - pad and a <= y1 + pad:
            return True
    return False


def _reshape_outer(u: Geom_BSplineSurface, u0, u_in, rects) -> int:
    """Insert the E10 knot set and displace poles (e10_build.reshape_outer)."""
    cur_u = [u.UKnot(i) for i in range(1, u.NbUKnots() + 1)]
    new_uk = [24, 68, 82, 102, 128, 152, 160, 165, 174, 183, 192, 200, 206, 211]
    for x in new_uk:
        for sign in (-1, 1):
            v = float(x * sign)
            if all(abs(v - c) > 0.25 for c in cur_u):
                u.InsertUKnot(v, 1, 1e-7)
                cur_u.append(v)
    cur_v = [u.VKnot(i) for i in range(1, u.NbVKnots() + 1)]
    new_vk = [
        10,
        16,
        24,
        32,
        40,
        48,
        56,
        191,
        196,
        201,
        207,
        212,
        217,
        223,
        229,
        236,
        248,
        268,
        280,
        288,
        295,
    ]
    for y in new_vk:
        v = float(y)
        if all(abs(v - c) > 0.25 for c in cur_v):
            u.InsertVKnot(v, 1, 1e-7)
            cur_v.append(v)

    k1 = [
        u.UKnot(i)
        for i in range(1, u.NbUKnots() + 1)
        for _ in range(u.UMultiplicity(i))
    ]
    k2 = [
        u.VKnot(i)
        for i in range(1, u.NbVKnots() + 1)
        for _ in range(u.VMultiplicity(i))
    ]

    moved = 0
    for i in range(u.NbUPoles()):
        lo, hi = k1[i], k1[i + 4]
        x = u.Pole(i + 1, 1).X()
        if max(abs(lo), abs(hi)) > 213.5:
            continue
        for j in range(u.NbVPoles()):
            a, b = k2[j], k2[j + 4]
            if a < 5.0 or b > 301.5:
                continue
            if _hits_any(lo, hi, a, b, rects):
                continue
            pz = u.Pole(i + 1, j + 1)
            _, y, z = pz.X(), pz.Y(), pz.Z()
            dz = _contour_dz(x, y, u0, u_in)
            if abs(dz) > 1e-4:
                u.SetPole(i + 1, j + 1, gp_Pnt(x, y, z + dz))
                moved += 1
    return moved


def _hermite(
    t: float, z0: float, s0: float, z1: float, s1: float, span: float
) -> float:
    """Evaluate a cubic Hermite spline on t in [0, 1] over `span`."""
    h00 = 2.0 * t**3 - 3.0 * t**2 + 1.0
    h10 = t**3 - 2.0 * t**2 + t
    h01 = -2.0 * t**3 + 3.0 * t**2
    h11 = t**3 - t**2
    return h00 * z0 + h10 * (s0 * span) + h01 * z1 + h11 * (s1 * span)


def _pitch_deck(
    u: Geom_BSplineSurface,
    deck_pitch_deg: float,
    pitch_y: float,
    pitch_z: float,
    x_bound: float,
    y_f0: float,
    y_f1: float,
    y_r0: float,
    y_r1: float,
) -> None:
    """Pitch the keyboard deck region by `deck_pitch_deg` about (pitch_y, pitch_z)
    and fair the front brow [y_f0, y_f1] into the pitched plane."""
    if abs(deck_pitch_deg) < 1e-9:
        return
    cur_v = [u.VKnot(i) for i in range(1, u.NbVKnots() + 1)]
    for y in (40.0, 48.0, 56.0, 68.0, 201.0, 207.0):
        if all(abs(y - c) > 0.25 for c in cur_v):
            u.InsertVKnot(y, 1, 1e-7)
            cur_v.append(y)

    a = math.radians(deck_pitch_deg)
    ca, sa = math.cos(a), math.sin(a)
    nu, nv = u.NbUPoles(), u.NbVPoles()
    z_orig = np.array(
        [[u.Pole(i + 1, j + 1).Z() for j in range(nv)] for i in range(nu)]
    )
    z_rot = np.zeros_like(z_orig)
    for i in range(nu):
        for j in range(nv):
            y = u.Pole(i + 1, j + 1).Y()
            z = z_orig[i, j]
            z_rot[i, j] = pitch_z + (y - pitch_y) * sa + (z - pitch_z) * ca

    # Read rotated tangents at y_f1 before modifying the front brow poles.
    for i in range(nu):
        for j in range(nv):
            pt = u.Pole(i + 1, j + 1)
            u.SetPole(i + 1, j + 1, gp_Pnt(pt.X(), pt.Y(), z_rot[i, j]))
    targets = []
    for i in range(nu):
        xc = max(-x_bound, min(x_bound, u.Pole(i + 1, 1).X()))
        p1, du1, dv1 = gp_Pnt(), gp_Vec(), gp_Vec()
        u.D1(xc, y_f1, p1, du1, dv1)
        targets.append((p1.Z(), dv1.Z()))

    # Restore original poles, then apply pitched deck [y_f1, y_r1] and brow fairing.
    for i in range(nu):
        for j in range(nv):
            pt = u.Pole(i + 1, j + 1)
            y = pt.Y()
            z = z_orig[i, j]
            if y_f1 <= y < y_r1:
                w_r = _smooth(y_r1 - y, 0.0, y_r1 - y_r0)
                z = z + w_r * (z_rot[i, j] - z)
            u.SetPole(i + 1, j + 1, gp_Pnt(pt.X(), y, z))

    span = y_f1 - y_f0
    for i in range(nu):
        x = u.Pole(i + 1, 1).X()
        xc = max(-x_bound, min(x_bound, x))
        p0, du0, dv0 = gp_Pnt(), gp_Vec(), gp_Vec()
        u.D1(xc, y_f0, p0, du0, dv0)
        z0, s0 = p0.Z(), dv0.Z()
        z1, s1 = targets[i]
        chord = (z1 - z0) / span
        if chord > 0.0:
            s0 = min(s0, max(chord, 2.0 * chord - s1))
        for j in range(nv):
            py_pole = u.Pole(i + 1, j + 1).Y()
            if py_pole <= y_f0 or py_pole >= y_f1:
                continue
            z_new = _hermite((py_pole - y_f0) / span, z0, s0, z1, s1, span)
            u.SetPole(i + 1, j + 1, gp_Pnt(x, py_pole, z_new))


def _lift_deck(
    u: Geom_BSplineSurface, lift_mm: float, y_f0: float, y_f1: float
) -> None:
    """Raise the deck and rear ridge by `lift_mm` from `y_f1` rearward, blending
    smoothly from zero at `y_f0` so the front nose and YubiKey bays stay fixed."""
    if abs(lift_mm) < 1e-9:
        return
    cur_v = [u.VKnot(i) for i in range(1, u.NbVKnots() + 1)]
    for y in (40.0, 48.0, 56.0, 68.0):
        if all(abs(y - c) > 0.25 for c in cur_v):
            u.InsertVKnot(y, 1, 1e-7)
            cur_v.append(y)
    span = y_f1 - y_f0
    for i in range(u.NbUPoles()):
        for j in range(u.NbVPoles()):
            pt = u.Pole(i + 1, j + 1)
            y = pt.Y()
            if y <= y_f0:
                continue
            if y >= y_f1:
                dz = lift_mm
            else:
                dz = _hermite((y - y_f0) / span, 0.0, 0.0, lift_mm, 0.0, span)
            u.SetPole(i + 1, j + 1, gp_Pnt(pt.X(), y, pt.Z() + dz))


def _side_edge_z(y: float, depth: float, p: dict) -> float:
    """Target outer rim height Z(±width/2, y): smooth curve [0, flat_y0], straight
    horizontal line [flat_y0, flat_y1], and gentle rear roll [flat_y1, depth]."""
    z0 = _prm(p, "side_edge_z0")
    s0 = _prm(p, "side_edge_s0")
    z_top = _prm(p, "side_edge_top")
    y_flat0 = _prm(p, "side_edge_flat_y0")
    y_flat1 = _prm(p, "side_edge_flat_y1")
    if y <= y_flat0:
        return _hermite(max(0.0, y) / y_flat0, z0, s0, z_top, 0.0, y_flat0)
    if y <= y_flat1:
        return z_top
    rear_span = depth - y_flat1
    return _hermite(
        (y - y_flat1) / rear_span,
        z_top,
        0.0,
        _prm(p, "side_edge_z_rear"),
        _prm(p, "side_edge_s_rear"),
        rear_span,
    )


def _fair_outer_shoulder(
    u: Geom_BSplineSurface,
    u_in: Geom_BSplineSurface,
    sgn: float,
    x_start: float,
    x_end: float,
    depth: float,
    min_wall: float,
    p: dict,
) -> None:
    """Replace the outer shoulder B-spline ringing and side-wall waviness with a
    C1 cubic Hermite roll terminating on `_side_edge_z`."""
    span = x_end - x_start
    for j in range(u.NbVPoles()):
        y = u.Pole(1, j + 1).Y()
        yc = max(0.0, min(depth, y))
        pt, du, dv = gp_Pnt(), gp_Vec(), gp_Vec()
        u.D1(sgn * x_start, yc, pt, du, dv)
        z0 = pt.Z()
        slope = du.Z() * sgn
        z1 = _side_edge_z(yc, depth, p)
        chord = (z1 - z0) / span
        slope_end = min(chord * 1.35, 2.0 * chord - slope) if slope > chord else chord
        for i in range(u.NbUPoles()):
            px = u.Pole(i + 1, j + 1).X()
            ax = sgn * px
            if ax <= x_start:
                continue
            z_new = _hermite((ax - x_start) / span, z0, slope, z1, slope_end, span)
            if -5.0 <= y <= depth + 5.0 and ax <= x_end + 2.0:
                zi = u_in.Value(max(-x_end, min(x_end, px)), yc).Z()
                z_new = max(z_new, zi + min_wall)
            u.SetPole(i + 1, j + 1, gp_Pnt(px, y, z_new))


def _cap_below(surface: Geom_BSplineSurface, drop: float):
    """Solid occupying z in [surface - drop, surface] over the full (u, v) box."""
    face = BRepBuilderAPI_MakeFace(surface, 1e-6).Face()
    prism = BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, -drop)).Shape()
    if _vol(prism) < 0:
        prism = prism.Reversed()
    return prism


# ------------------------------------------------------------- deck features


def _pitch_matrix(deg, py, pz) -> np.ndarray:
    """Common keyboard rise: rotation about +X through (0, py, pz)."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    t = np.eye(4)
    t[1:3, 1:3] = [[c, -s], [s, c]]
    pivot = np.array([0.0, py, pz])
    t[:3, 3] = pivot - t[:3, :3] @ pivot
    return t


def _frame4(m) -> np.ndarray:
    a = np.asarray(m, dtype=float)
    assert a.shape == (4, 4), "frame must be a 4x4 matrix"
    return a


def _keyboard_opening(deck, side: str, bezel_path: Path, frame: np.ndarray, p):
    """Cut the UHK keyboard/module openings from the immutable bezel template.

    The bezel STEP is authored on its carrier frame in world coordinates;
    wires on the local kb_bezel_z face whose y-span stays below
    kb_wire_max_span are the module windows.  Each becomes a prism reaching
    down through the roof skin, offset by the keyboard recess shift, then is
    cut from the deck (build6 recipe).
    """
    bezel = _load_step(bezel_path)
    # Undo the fixed STEP placement, not the current tent and splay.
    # Otherwise moving the keyboard would cancel the motion of the cutout.
    loc = _xf(bezel, np.linalg.inv(p["stock_frames"][side]))
    z_plane = _prm(p, "kb_bezel_z")

    tools = []
    max_span = _prm(p, "kb_wire_max_span")
    shift = np.array(
        [0.0, float(p["key_shift"]), _prm(p, "kb_prism_top_off") - float(p["key_sink"])]
    )
    drop = _prm(p, "kb_prism_drop")
    m = (
        _pitch_matrix(float(p["deck_pitch"]), float(p["pitch_y"]), float(p["pitch_z"]))
        @ frame
    )
    for f in _parts(loc, TopAbs_FACE):
        fb = _bb(f)
        if abs(fb[0, 2] - z_plane) > 1e-3 or abs(fb[1, 2] - z_plane) > 1e-3:
            continue
        for w in _parts(f, TopAbs_WIRE):
            wb = _bb(w)
            if float(np.ptp(wb[:, 1])) > max_span:
                continue
            face = BRepBuilderAPI_MakeFace(TopoDS.Wire(w), True).Face()
            prism = BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, -drop)).Shape()
            t = np.eye(4)
            t[:3, 3] = shift
            tools.append(_xf(_xf(prism, t), m))
    assert tools, f"{side}: no keyboard opening wires found in bezel template"
    for tool in tools:
        deck = _cut(deck, tool)
        _assert_one(deck, f"{side} keyboard opening")
    return deck


def _recess_cut(deck, side: str, frame: np.ndarray, p):
    """Recess clearance box over the raised UHK modules (e10_build)."""
    xl, xr_ = _prm(p, "recess_x_l" if side == "L" else "recess_x_r")
    y0, y1 = _prm(p, "recess_y")
    z0, z1 = _prm(p, "recess_z")
    tool = _box(xl, y0, z0, xr_, y1, z1)
    m = (
        _pitch_matrix(float(p["deck_pitch"]), float(p["pitch_y"]), float(p["pitch_z"]))
        @ frame
    )
    deck = _cut(deck, _xf(tool, m))
    if side == "L":
        cx0, cx1, cy0, cy1, cz0, cz1 = _prm(p, "cluster_relief_l")
        shift_m = np.eye(4)
        shift_m[:3, 3] = [0.0, float(p["key_shift"]), -float(p["key_sink"])]
        deck = _cut(deck, _xf(_box(cx0, cy0, cz0, cx1, cy1, cz1), m @ shift_m))
    return deck


def _reveal_cutter(side: str, width: float, depth: float, plan_r: float, p):
    """Parting-line reveal ring around the deck perimeter (e10_build)."""
    z0, z1 = _prm(p, "reveal_z0"), _prm(p, "reveal_z1")
    i_out = _prm(p, "reveal_out_inset")
    i_in0, i_in1 = _prm(p, "reveal_in0"), _prm(p, "reveal_in1")
    hx = width / 2.0 - plan_r
    y_a, y_b = plan_r, depth - plan_r

    def rr(inset, z):
        r = plan_r - inset
        w = BRepBuilderAPI_MakeWire()
        pts = []
        for x, y, a in [(hx, y_a, -90), (hx, y_b, 0), (-hx, y_b, 90), (-hx, y_a, 180)]:

            def pt(deg, x=x, y=y, r=r, z=z):
                return gp_Pnt(
                    x + r * math.cos(math.radians(deg)),
                    y + r * math.sin(math.radians(deg)),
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

    outer = BRepOffsetAPI_ThruSections(True, True)
    outer.AddWire(rr(i_out, z0))
    outer.AddWire(rr(i_out, z1))
    outer.Build()
    core = BRepOffsetAPI_ThruSections(True, True)
    core.AddWire(rr(i_in0, z0))
    core.AddWire(rr(i_in1, z1))
    core.Build()
    ring = _cut(outer.Shape(), core.Shape())
    hx_r = _prm(p, "reveal_handle_x")
    hy1 = _prm(p, "reveal_handle_y1")
    rx = _prm(p, "reveal_rear_x")
    ry0 = _prm(p, "reveal_rear_y0")
    ring = _cut(ring, _box(-hx_r, -5.0, 14.0, hx_r, hy1, 16.0))
    ring = _cut(ring, _box(-rx, ry0, 14.0, rx, depth + 7.0, 16.0))
    half = (
        _box(0.0, -10.0, 13.0, width / 2.0 + 12.0, depth + 12.0, 17.0)
        if side == "R"
        else _box(-width / 2.0 - 12.0, -10.0, 13.0, 0.0, depth + 12.0, 17.0)
    )
    return _common(ring, half)


def _yk_apply(deck, side: str, frame: np.ndarray, p):
    """Fuse the YubiKey back/boss/mount, cut pocket, slots, hole and cone."""
    t = _prm(p, "yk_t_r") if side == "R" else _prm(p, "yk_t_l")
    top = _prm(p, "yk_top")
    floor = top - t
    axis = top - t / 2.0
    eye = _prm(p, "yk_eye")

    def loc(shape):
        return _xf(shape, frame)

    # Fused support behind the skin and the blind insert boss.
    back = _roundbox_v(
        (26.65 + 67.1) / 2.0,
        0.0,
        floor - 2.45,
        67.1 - 26.65,
        23.3,
        -1.98 - (floor - 2.45),
        3.8,
    )
    boss = _cyl_z(
        eye,
        0.0,
        floor + _prm(p, "yk_boss_zoff"),
        _prm(p, "yk_boss_r"),
        _prm(p, "yk_boss_h"),
    )
    deck = _fuse(deck, loc(_fuse(back, boss)))
    _assert_one(deck, f"{side} yk back")
    # USB daughterboard ceiling lands and accessible socket travel.
    mount = _roundbox_v(
        (9.8 + 32.0) / 2.0, 0.0, axis - 3.1, 32.0 - 9.8, 19.2, -1.85 - (axis - 3.1), 1.3
    )
    deck = _fuse(deck, loc(mount))
    _assert_one(deck, f"{side} yk mount")
    deck = _cut(
        deck,
        loc(
            _roundbox_v(
                (2.0 + 29.0) / 2.0, 0.0, -14.0, 27.0, 14.7, (axis - 1.73) + 14.0, 0.65
            )
        ),
    )
    deck = _cut(deck, loc(_box(2.0, -5.18, axis - 2.5, 30.0, 5.18, axis + 1.91)))
    px0, py0, px1, py1, pz1, pr = _prm(p, "yk_pocket")
    pocket = _roundbox_v((px0 + px1) / 2.0, 0.0, floor, px1 - px0, py1 - py0, pz1, pr)
    nx0, ny0, nx1, ny1, nz1, nr = _prm(p, "yk_neck")
    neck = _roundbox_v((nx0 + nx1) / 2.0, 0.0, floor, nx1 - nx0, ny1 - ny0, nz1, nr)
    deck = _cut(deck, loc(_fuse(pocket, neck)))
    deck = _cut(
        deck,
        loc(
            _cyl_z(
                eye,
                0.0,
                floor + _prm(p, "yk_hole_zoff"),
                _prm(p, "yk_hole_r"),
                _prm(p, "yk_hole_h"),
            )
        ),
    )
    deck = _cut(
        deck,
        loc(
            _cone_z(
                eye,
                0.0,
                floor + _prm(p, "yk_cone_zoff"),
                _prm(p, "yk_cone_r1"),
                _prm(p, "yk_cone_r2"),
                _prm(p, "yk_cone_h"),
            )
        ),
    )
    deck = _tidy(deck)
    _assert_one(deck, f"{side} yk features")
    return deck


def _stiffeners(side: str, deck, p):
    """E11 monocoque rib set, probing the finished deck's inner ceiling."""
    sgn = 1.0 if side == "R" else -1.0

    def xr(a, b):
        lo, hi = sgn * a, sgn * b
        return (min(lo, hi), max(lo, hi))

    h = IntCurvesFace_ShapeIntersector()
    h.Load(deck, 1e-4)

    def zc(x, y, zmin):
        h.Perform(
            gp_Lin(gp_Pnt(float(x), float(y), float(zmin)), gp_Dir(0, 0, 1)), 0, 90
        )
        pts = sorted(h.Pnt(i + 1).Z() for i in range(h.NbPnt()))
        return pts[0] if pts else None

    embed = _prm(p, "rib_embed")
    ribs = []

    # 1) Front load-bearing shear bulkhead.
    y0, y1 = _prm(p, "fb_y")
    x_reach = _prm(p, "fb_x")
    pts = [(sgn * 0.0, 7.0)]
    for x in (0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 120.0, x_reach):
        z_t = zc(sgn * x, 43.6, 7.0)
        if z_t is None:
            continue
        pts.append((sgn * x, z_t + embed))
    if pts[-1][0] != sgn * x_reach:
        pts.append((sgn * x_reach, 7.0))
    fb = _poly_rib_xz(pts, y0, y1)
    for xc0, xc1, zc0, zc1 in _prm(p, "fb_reliefs"):
        xlo, xhi = xr(xc0, xc1)
        fb = _cut(fb, _box(xlo, y0 - 1.0, zc0, xhi, y1 + 0.8, zc1))
    ribs.append(fb)

    # 2) Outboard front wing gusset.
    y_a, y_b = _prm(p, "ow_y")
    pts = [(y_a, 7.0)]
    for y in (y_a, 48.0, 52.0, y_b):
        z_t = zc(sgn * _prm(p, "ow_probe_x"), y, 7.0)
        pts.append((y, (z_t if z_t else _prm(p, "ow_fallback_z")) + embed))
    pts.append((y_b, 7.0))
    xlo, xhi = xr(*_prm(p, "ow_x"))
    ow = _poly_rib_yz(pts, xlo, xhi)
    wy0, wy1, wz0, wz1 = _prm(p, "ow_window")
    ow = _cut(ow, _box(xlo - 1.0, wy0, wz0, xhi + 1.0, wy1, wz1))
    ribs.append(ow)

    # 3) Centre-spine T-beam with clamping bolt holes.
    sy0, sy1 = _prm(p, "spine_y")
    fz = _prm(p, "rib_floor_z")
    ct = _prm(p, "rib_chord_t")
    pts = [(sy0, fz)]
    for y in _prm(p, "spine_stations"):
        z_t = zc(sgn * _prm(p, "spine_probe_x"), y, _prm(p, "spine_probe_zmin"))
        if z_t is None or z_t < _prm(p, "spine_min_z"):
            z_t = _prm(p, "spine_fallback_z")
        pts.append((y, z_t + embed))
    pts.append((sy1, fz))
    wx_lo, wx_hi = xr(0.0, _prm(p, "spine_web_x"))
    cx_lo, cx_hi = xr(0.0, _prm(p, "spine_chord_x"))
    spine = _fuse(
        _poly_rib_yz(pts, wx_lo, wx_hi), _box(cx_lo, sy0, fz, cx_hi, sy1, fz + ct)
    )
    for y0_, y1_ in _prm(p, "spine_reliefs"):
        rz0, rz1 = _prm(p, "spine_relief_z")
        spine = _cut(spine, _box(wx_lo - 1.0, y0_, rz0, wx_hi + 1.0, y1_, rz1))
    bx0 = _prm(p, "spine_bolt_x0_r") if sgn > 0 else -3.5
    bolt_len = _prm(p, "spine_bolt_len")
    for yb in _prm(p, "spine_bolt_ys"):
        spine = _cut(
            spine,
            _cyl_x(
                bx0, yb, _prm(p, "spine_bolt_z"), bolt_len, float(p["bolt_clearance"])
            ),
        )
    spine = _cut(
        spine,
        _cyl_x(
            bx0,
            _prm(p, "spine_bore_y"),
            _prm(p, "spine_bore_z"),
            bolt_len,
            _prm(p, "lug_bore_d"),
        ),
    )
    ribs.append(spine)

    # 4) Rear ramp transverse shear rib.
    ry0, ry1 = _prm(p, "rr_y")
    rfz = _prm(p, "rr_floor_z")
    x_reach = _prm(p, "rr_x")
    pts = [(sgn * 0.0, rfz)]
    for x in (0.0, 30.0, 60.0, 90.0, 120.0, 145.0, x_reach):
        z_t = zc(sgn * max(1.0, x), _prm(p, "rr_probe_y"), _prm(p, "rr_probe_zmin"))
        pts.append((sgn * x, (z_t if z_t else _prm(p, "rr_fallback_z")) + embed))
    pts.append((sgn * x_reach, rfz))
    rr = _poly_rib_xz(pts, ry0, ry1)
    for xc0, xc1 in _prm(p, "rr_reliefs"):
        xlo, xhi = xr(xc0, xc1)
        rz0, rz1 = _prm(p, "rr_relief_z")
        rr = _cut(rr, _box(xlo, ry0 - 1.0, rz0, xhi, ry1 + 1.0, rz1))
    ribs.append(rr)

    union = None
    for rib in ribs:
        union = rib if union is None else _fuse(union, rib)
    stiff = _fuse(deck, union)
    _assert_one(stiff, f"{side} stiffened deck")
    return stiff


# ------------------------------------------------------------------- build


def build(p: dict, out) -> dict:
    """Generate the E11 upper deck shells.

    p: flat dict; floats in mm/degrees plus 'frames'/'yk_frames' (4x4 per
    side), 'bosses' ([x, y, z, height] seating boss list) and optionally
    'bezel_l'/'bezel_r' template paths.  out: directory for the generated
    STEP files.  Returns part-stem -> absolute Path.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    width = float(p["width"])
    depth = float(p["depth"])
    wall = float(p["wall"])
    plan_r = p["outer_r"]
    lift = float(p.get("deck_lift", 0.0))
    if abs(lift) > 1e-9:
        p = dict(p)
        for key in (
            "cap_z_top",
            "cav_z_top",
            "dock_slot_z1",
            "side_edge_top",
            "side_edge_z_rear",
            "pad_z0",
            "pad_web_top",
            "bore1_z",
            "bore2_z",
            "spine_bore_z",
            "vent_cz",
            "flute_z0",
            "spine_fallback_z",
            "rr_fallback_z",
        ):
            p[key] = _prm(p, key) + lift
        p["side_edge_s0"] = _prm(p, "side_edge_s0") + 0.06 * lift / 7.0

    # Deck underside datum: keyboard deck sits on base_z + lower_h; every
    # seating boss (z + height from the parent list) must land on it.
    deck_z = float(p["base_z"]) + float(p["lower_h"])
    for b in p.get("bosses", ()):
        seat = float(b[2]) + float(b[3])
        assert abs(seat - deck_z) < 1e-6, (
            f"boss seat {seat} disagrees with deck underside {deck_z}"
        )

    results = {}
    for side in ("L", "R"):
        sgn = 1.0 if side == "R" else -1.0
        sd = SURF[f"{side}_outer"]
        u0 = _surface(sd)
        u_in = _surface(SURF[f"{side}_inner"])
        u_out = _surface(sd)
        moved = _reshape_outer(u_out, u0, u_in, RECTS[side])
        for surf in (u_out, u_in):
            _pitch_deck(
                surf,
                float(p["deck_pitch"]),
                float(p["pitch_y"]),
                float(p["pitch_z"]) - lift,
                width / 2.0,
                _prm(p, "deck_brow_y0"),
                _prm(p, "deck_brow_y1"),
                _prm(p, "deck_rear_y0"),
                _prm(p, "deck_rear_y1"),
            )
            _lift_deck(
                surf,
                lift,
                _prm(p, "deck_brow_y0"),
                _prm(p, "deck_lift_y1"),
            )
        _fair_outer_shoulder(
            u_out,
            u_in,
            sgn,
            _prm(p, "shoulder_fair_x"),
            width / 2.0,
            depth,
            _prm(p, "shoulder_wall_min"),
            p,
        )
        print(f"shell[{side}]: contour poles moved: {moved}", flush=True)

        half = _boxc(
            sgn * (width / 4.0 + 57.5),
            depth / 2.0,
            0.0,
            width / 2.0 + 115.0,
            depth + 32.0,
            100.0,
        )
        outer_cap = _common(
            _cap_below(u_out, _prm(p, "prism_drop")),
            _roundbox_v(
                0.0,
                depth / 2.0,
                deck_z,
                width,
                depth,
                _prm(p, "cap_z_top") - deck_z,
                plan_r,
            ),
        )
        outer_cap = _common(outer_cap, half)

        # Rolled front, corner, and side rim along the top perimeter.
        fil = BRepFilletAPI_MakeFillet(outer_cap)
        for e in _parts(outer_cap, TopAbs_EDGE):
            vs = [BRep_Tool.Pnt_s(TopoDS.Vertex(v)) for v in _parts(e, TopAbs_VERTEX)]
            if len(vs) != 2:
                continue
            on_seam = all(abs(v.X()) < 0.01 for v in vs)
            on_rear = all(abs(v.Y() - depth) < 0.01 for v in vs)
            if min(v.Z() for v in vs) > 18.0 and not on_seam and not on_rear:
                fil.Add(_prm(p, "rim_fillet_r"), TopoDS.Edge(e))
        fil.Build()
        assert fil.IsDone()
        outer_cap = fil.Shape()
        _assert_one(outer_cap, f"{side} envelope")

        cavity = _common(
            _cap_below(u_in, _prm(p, "prism_drop")),
            _roundbox_v(
                0.0,
                depth / 2.0,
                _prm(p, "cav_z_bot"),
                width - 2.0 * wall,
                depth - 2.0 * wall,
                _prm(p, "cav_z_top") - _prm(p, "cav_z_bot"),
                plan_r - wall,
            ),
        )
        # Internal structure kept inside the cavity: front bulkhead, bay
        # cheeks, joinery columns (deck.py inner cuts).
        bay_w = float(p["bay_w"])
        for cx, cy, cz, cw, cd, ch in (
            (0.0, 21.9, 19.5, bay_w + 6.4, 3.8, 75.0),
            (-81.8, 11.0, 19.5, 3.6, 21.0, 75.0),
            (81.8, 11.0, 19.5, 3.6, 21.0, 75.0),
            (0.0, 69.0, 47.0 + lift, _prm(p, "front_col_w"), 10.0, 75.0),
            (0.0, 237.0, 57.0 + lift, 22.0, 10.0, 75.0),
        ):
            cavity = _cut(cavity, _boxc(cx, cy, cz, cw, cd, ch))
        deck = _cut(outer_cap, cavity)
        _assert_one(deck, f"{side} hollow shell")

        # Handle bay, rear mouths, dock slot.
        deck = _cut(
            deck,
            _roundbox_v(
                0.0,
                _prm(p, "handle_cy"),
                _prm(p, "handle_z0"),
                bay_w,
                _prm(p, "handle_d"),
                _prm(p, "handle_h"),
                _prm(p, "handle_r"),
            ),
        )
        slot_w = float(p["slot_w"])
        deck = _cut(
            deck,
            _boxc(
                0.0,
                _prm(p, "rear_mouth_cy"),
                _prm(p, "rear_mouth_z0"),
                slot_w,
                _prm(p, "rear_mouth_d"),
                _prm(p, "rear_mouth_h"),
            ),
        )
        wy0, wy1 = _prm(p, "wide_mouth_y0"), _prm(p, "wide_mouth_y1")
        wz0, wz1 = _prm(p, "wide_mouth_z0"), _prm(p, "wide_mouth_z1")
        deck = _cut(
            deck,
            _boxc(
                0.0,
                (wy0 + wy1) / 2.0,
                wz0,
                2.0 * _prm(p, "wide_mouth_x"),
                wy1 - wy0,
                wz1 - wz0,
            ),
        )
        seat_z = p["sill_cz"] - p["sill_h"] / 2
        deck = _cut(
            deck,
            _boxc(
                0.0,
                p["sill_cy"],
                seat_z,
                p["sill_len"],
                p["sill_d"],
                _prm(p, "dock_slot_z1") - seat_z,
            ),
        )
        _assert_one(deck, f"{side} bays")

        # Sill pads under the dock slot, cantilevered from its north edge.
        py0, py1 = _prm(p, "pad_y0"), _prm(p, "pad_y1")
        pz0, pz1 = _prm(p, "pad_z0"), seat_z
        for x, bolt_y, bolt_z, bolt_h in p["sill_mounts"]:
            if x * sgn < 0:
                continue
            deck = _fuse(
                deck,
                _boxc(
                    x, (py0 + py1) / 2.0, pz0, _prm(p, "pad_w"), py1 - py0, pz1 - pz0
                ),
            )
            deck = _fuse(
                deck,
                _boxc(
                    x,
                    (py0 + _prm(p, "pad_web_y1")) / 2.0,
                    pz0,
                    _prm(p, "pad_w"),
                    _prm(p, "pad_web_y1") - py0,
                    _prm(p, "pad_web_top") - pz0,
                ),
            )
            deck = _cut(deck, _cyl_z(x, bolt_y, bolt_z, p["sill_insert_d"] / 2, bolt_h))
        _assert_one(deck, f"{side} sill pads")

        # Joinery lug bores through the centre columns.
        for by, bz in (
            (_prm(p, "bore1_y"), _prm(p, "bore1_z")),
            (_prm(p, "bore2_y"), _prm(p, "bore2_z")),
        ):
            deck = _cut(
                deck,
                _cyl_x(
                    _prm(p, "bore_x0"),
                    by,
                    bz,
                    _prm(p, "bore_len"),
                    2.0 * _prm(p, "bore_r"),
                ),
            )

        # Seating bosses from the parent list.
        insert_r = float(p["insert_d"]) / 2.0
        boss_r = _prm(p, "boss_r")
        front_y = _prm(p, "boss_front_y")
        for b in p["bosses"]:
            x, y = float(b[0]), float(b[1])
            if (x > 0) != (side == "R"):
                continue
            h = (
                _prm(p, "boss_h_front")
                if abs(y - front_y) < 1e-9
                else _prm(p, "boss_h_rear")
            )
            deck = _fuse(deck, _cyl_z(x, y, deck_z, boss_r, h))
            deck = _cut(
                deck,
                _cyl_z(
                    x, y, _prm(p, "boss_hole_z0"), insert_r, _prm(p, "boss_hole_len")
                ),
            )
        _assert_one(deck, f"{side} bosses")

        # Ventilation: rear slot plus flute array.
        deck = _cut(
            deck,
            _roundbox_v(
                0.0,
                _prm(p, "vent_cy"),
                _prm(p, "vent_cz"),
                _prm(p, "vent_w"),
                _prm(p, "vent_d"),
                _prm(p, "vent_h"),
                _prm(p, "vent_r"),
            ),
        )
        n = int(_prm(p, "flute_n"))
        fx0 = _prm(p, "flute_x0")
        fpitch = _prm(p, "flute_pitch")
        for i in range(n):
            deck = _cut(
                deck,
                _roundbox_v(
                    fx0 + fpitch * i,
                    _prm(p, "flute_cy"),
                    _prm(p, "flute_z0"),
                    _prm(p, "flute_w"),
                    _prm(p, "flute_d"),
                    _prm(p, "flute_h"),
                    _prm(p, "flute_r"),
                ),
            )
        _assert_one(deck, f"{side} ventilation")

        # Keyboard openings, recess clearance, parting reveal, YubiKey mount.
        bezel = p.get("bezel_l" if side == "L" else "bezel_r")
        if bezel is None:
            bezel = (
                Path(__file__).resolve().parent
                / "library"
                / "uhk"
                / f"Bezel-{side}.step"
            )
        frame = _frame4(p["frames"][side])
        deck = _keyboard_opening(deck, side, Path(bezel), frame, p)
        deck = _recess_cut(deck, side, frame, p)
        deck = _cut(deck, _reveal_cutter(side, width, depth, plan_r, p))
        _assert_one(deck, f"{side} openings")
        deck = _yk_apply(deck, side, _frame4(p["yk_frames"][side]), p)

        # E11 stiffener ribs.
        deck = _stiffeners(side, deck, p)

        Interface_Static.SetIVal_s("write.precision.mode", 2)
        Interface_Static.SetRVal_s("write.precision.val", 0.003)
        writer = STEPControl_Writer()
        assert writer.Transfer(deck, STEPControl_AsIs) == IFSelect_RetDone
        path = (out / f"deck_{side.lower()}.step").resolve()
        assert writer.Write(str(path)) == IFSelect_RetDone
        back = _load_step(path)
        _assert_one(back, f"{side} step readback")
        print(
            f"shell: deck_{side.lower()} vol={_vol(back):.1f} "
            f"bbox={_bb(back).round(2).tolist()}",
            flush=True,
        )
        results[f"deck_{side.lower()}"] = path
    return results

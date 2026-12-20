"""Make a shop RFQ from finished STEP solids, in millimetres."""

import csv
from math import atan2, degrees, isclose, tau
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from ezdxf.filemanagement import new
from ezdxf.units import MM
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Line, GeomAbs_Plane
from OCP.gp import gp_Trsf, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

import controls
import dock_stock
import grip_stock
import keyboard_stock
import pivot_stock
import slide_stock
from solidcraft import OUT

SHOPS = (keyboard_stock, slide_stock, pivot_stock, dock_stock, grip_stock)
FAB = {name: spec for shop in SHOPS for name, spec in shop.FAB.items()}


def _items(shape, kind):
    it = TopExp_Explorer(shape, kind)
    while it.More():
        yield it.Current()
        it.Next()


def _blank(step, thickness, normal, p):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(step)) != IFSelect_RetDone or not reader.TransferRoots():
        raise ValueError(f"Cannot load {step}")
    if normal in ("L", "R"):
        basis = controls.frame(p, normal)[:3, :3].T
    else:
        basis = np.eye(3)[{"X": [1, 2, 0], "Y": [2, 0, 1], "Z": [0, 1, 2]}[normal]]
    tr = gp_Trsf()
    tr.SetValues(*np.column_stack((basis, np.zeros(3))).ravel().tolist())
    solid = BRepBuilderAPI_Transform(reader.OneShape(), tr, True).Shape()
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid, box, False, False)
    x, y, z = box.CornerMin().Coord()
    xmax, ymax, top = box.CornerMax().Coord()
    if not isclose(top - z, thickness, abs_tol=0.001):
        raise ValueError(f"{step.stem}: expected {thickness} mm, got {top - z}")

    # Unite the two skins. A countersink or blind dimple on one side must
    # never turn into a full-depth laser cut at its largest diameter.
    skins = []
    for item in _items(solid, TopAbs_FACE):
        face = TopoDS.Face(item)
        surface = BRepAdaptor_Surface(face)
        if surface.GetType() != GeomAbs_Plane:
            continue
        plane = surface.Plane()
        h = plane.Location().Z()
        if abs(plane.Axis().Direction().Z()) < 0.99999999:
            continue
        if min(abs(h - z), abs(h - top)) > 0.0001:
            continue
        if (plane.Axis().Direction().Z() < 0) != (
            face.Orientation() == TopAbs_REVERSED
        ):
            face.Reverse()
        tr.SetTranslation(gp_Vec(-x, -y, -h))
        skins.append(BRepBuilderAPI_Transform(face, tr, True).Shape())
    if len(skins) < 2:
        raise ValueError(f"{step.stem}: missing plate faces")
    blank = skins[0]
    for skin in skins[1:]:
        blank = BRepAlgoAPI_Fuse(blank, skin).Shape()
    unify = ShapeUpgrade_UnifySameDomain(blank, True, True, False)
    unify.Build()
    blank = unify.Shape()
    if (
        len(list(_items(blank, TopAbs_FACE))) != 1
        or not BRepCheck_Analyzer(blank).IsValid()
    ):
        raise ValueError(f"{step.stem}: invalid cut profile")
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(blank, props)
    area = props.Mass()
    BRepGProp.VolumeProperties_s(solid, props)
    if area * thickness < props.Mass() - 0.01:
        raise ValueError(f"{step.stem}: blank removes finished material")
    BRepGProp.LinearProperties_s(blank, props)
    contours = sum(1 for _ in _items(blank, TopAbs_WIRE))
    return blank, xmax - x, ymax - y, area, props.Mass(), contours


def _dxf(path, blank):
    drawing = new("R2010", units=MM)
    model = drawing.modelspace()
    for item in _items(blank, TopAbs_EDGE):
        curve = BRepAdaptor_Curve(TopoDS.Edge(item))
        a, b = curve.FirstParameter(), curve.LastParameter()
        start, end = curve.Value(a), curve.Value(b)
        if curve.GetType() == GeomAbs_Line:
            model.add_line((start.X(), start.Y()), (end.X(), end.Y()))
        elif curve.GetType() == GeomAbs_Circle:
            circle = curve.Circle()
            c = circle.Location()
            center = (c.X(), c.Y())
            if isclose(b - a, tau, abs_tol=1e-8):
                model.add_circle(center, circle.Radius())
            else:
                if circle.Axis().Direction().Z() < 0:
                    start, end = end, start
                angles = [
                    degrees(atan2(pt.Y() - c.Y(), pt.X() - c.X()))
                    for pt in (start, end)
                ]
                model.add_arc(center, circle.Radius(), angles[0], angles[1])
        else:
            raise ValueError(f"{path.stem}: unsupported cut edge {curve.GetType()}")
    drawing.saveas(path)


def export_quote(p, parts):
    stems = {part.stem for part in parts}
    if missing := FAB.keys() - stems:
        raise ValueError(f"Missing fabrication parts: {sorted(missing)}")
    if len(FAB) != sum(len(shop.FAB) for shop in SHOPS):
        raise ValueError("Duplicate fabrication part")
    with TemporaryDirectory(dir=OUT) as work:
        root = Path(work)
        with (root / "fasteners.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["Hardware", "Quantity", "Use"])
            for shop in SHOPS:
                writer.writerows(shop.FASTENERS)
        with (root / "parts.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                [
                    "Part",
                    "Quantity",
                    "Material",
                    "Stock mm",
                    "Width mm",
                    "Height mm",
                    "Blank mm2",
                    "Cut mm",
                    "Contours",
                    "Finishing",
                    "DXF",
                ]
            )
            for stem, (material, thickness, normal, notes) in sorted(FAB.items()):
                dims = [""] * 5
                filename = ""
                if thickness:
                    step = OUT / f"{stem}.step"
                    blank, w, h, area, length, contours = _blank(
                        step, thickness, normal, p
                    )
                    dims = [f"{v:.3f}" for v in (w, h, area, length)] + [str(contours)]
                    folder = (
                        root / "cut" / f"{material.replace('/', '-')}_{thickness:g}mm"
                    )
                    folder.mkdir(parents=True, exist_ok=True)
                    dxf = folder / f"{stem}.dxf"
                    _dxf(dxf, blank)
                    filename = dxf.relative_to(root).as_posix()
                writer.writerow(
                    [stem, 1, material, thickness or "", *dims, notes, filename]
                )
        archive = root / "hx214-rfq.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as package:
            for file in sorted(root.rglob("*")):
                if file.is_file() and file != archive:
                    package.write(file, file.relative_to(root))
            for stem in sorted(FAB):
                package.write(OUT / f"{stem}.step", f"finished/{stem}.step")
        archive.replace(OUT / archive.name)
    print(
        f"{len(FAB)} parts, {sum(bool(v[1]) for v in FAB.values())} flat blanks: {archive.name}"
    )

"""Fabrication and stock-hardware data for the R8/R9 grip redesign."""

FAB = {
    "hb101_arm_l": (
        "Aluminium 6061-T6",
        3.0,
        "Z",
        "Laser-cut profile; ream Ø4.2 pivot through; drill Ø2.05 cam pilot through and tap M2.5 x 0.45 through; deburr.",
    ),
    "hb101_arm_r": (
        "Aluminium 6061-T6",
        3.0,
        "Z",
        "Laser-cut profile; ream Ø4.2 pivot through; drill Ø2.05 cam pilot through and tap M2.5 x 0.45 through; deburr.",
    ),
    "hb101_guide_plate_l": (
        "Aluminium 6061-T6",
        2.0,
        "Z",
        "Laser-cut profile, 3.9 mm cam slot and two Ø3.4 through-holes; finish 90° countersinks to Ø6.6 x 1.60 deep from the arm side; deburr.",
    ),
    "hb101_guide_plate_r": (
        "Aluminium 6061-T6",
        2.0,
        "Z",
        "Laser-cut profile, 3.9 mm cam slot and two Ø3.4 through-holes; finish 90° countersinks to Ø6.6 x 1.60 deep from the arm side; deburr.",
    ),
}

FASTENERS = [
    (
        "DIN 923 M2.5 x 0.45 slotted pan-head shoulder screw, Ø3.5 x 2.5 mm shoulder, 3.5 mm thread, stainless A1 with medium threadlocker",
        2,
        "Locks to each arm at the through-tap; the shoulder rides the 3.9 mm guide slot and the head retains the plate with 0.3 mm axial clearance.",
    ),
    (
        "ISO 7046 M3 x 8 countersunk screw, stainless",
        4,
        "Clamps each guide plate to its two base guide-boss inserts; the 90° heads finish flush with the plate top.",
    ),
    (
        "Headed stainless clevis pin, Ø3.96 mm shaft, Ø6.0 x 1.2 mm head, RS 3.2 groove",
        2,
        "Retains each arm in its handle clevis; the pin is rigid with the handle and the arm rotates about it.",
    ),
    (
        "DIN 6799 RS 3.2 E-clip",
        2,
        "Axially retains each pivot pin in the handle and moves with the handle.",
    ),
]

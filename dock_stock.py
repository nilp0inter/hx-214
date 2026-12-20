"""Flat-stock fabrication and purchased hardware for the dock sill."""

FAB = {
    "dock_sill": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        (
            "Laser-cut flat sill; machine the blind connector pocket; deburr. "
            "Four 90 deg countersinks to diameter 6.8 from top. Lip-mount "
            "countersinks from bottom."
        ),
    ),
    "dock_lip_front": (
        "Aluminium 6061-T6",
        3.0,
        "Z",
        "Laser-cut flat lip; deburr; four M2.5 tapped holes.",
    ),
    "dock_lip_rear": (
        "Aluminium 6061-T6",
        3.0,
        "Z",
        "Laser-cut flat lip; deburr; four M1.2 tapped holes.",
    ),
}

FASTENERS = [
    ("M2.5 x 6 ISO 10642 flat head", 4, "Dock front lip to sill"),
    ("M1.2 x 6 DIN 963 slotted flat head", 4, "Dock rear lip to sill"),
    ("M3 x 8 ISO 10642 flat head", 4, "Dock sill to deck pads"),
    ("M3 x 4 heat-set insert, 4.2 mm pilot", 4, "Deck sill pads"),
]

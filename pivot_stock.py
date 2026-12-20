"""Stock and joint hardware for the yoke and pivot brackets."""

FAB = {
    "p2_twin_link": (
        "Aluminium 6061-T6",
        5.0,
        "Z",
        "Laser-cut one flat plate; deburr; through-tap the M2.5 and M3 pilots; clear anodize.",
    ),
    "pivot_hub_l": (
        "Aluminium 6061-T6",
        0.0,
        "X",
        "Machined custom hub; Ø7 H7 bearing bore; four M3 counterbores from +Z; deburr.",
    ),
    "pivot_hub_r": (
        "Aluminium 6061-T6",
        0.0,
        "X",
        "Machined custom hub; Ø7 H7 bearing bore; four M3 counterbores from +Z; deburr.",
    ),
    "pivot_lug_l": (
        "Aluminium 6061-T6",
        0.0,
        "X",
        "Machined one-piece saddle and ear; four M3 countersinks; preserve the coaxial pivot hole.",
    ),
    "pivot_lug_r": (
        "Aluminium 6061-T6",
        0.0,
        "X",
        "Machined one-piece saddle and ear; four M3 countersinks; preserve the coaxial pivot hole.",
    ),
}

FASTENERS = [
    (
        "M3 x 6 low-head socket cap screw, DIN 6912, steel",
        8,
        "Clamp each separate hub flange to the 5 mm yoke arm; access from +Z before laptop installation; heads and tips finish flush.",
    ),
    (
        "M3 x 5 countersunk cross-head screw, ISO 7046, steel",
        8,
        "Fasten each separate precision pivot lug saddle to its MGN9C carriage on the bench before chassis insertion.",
    ),
    (
        "M4 pivot shoulder bolt (existing specification)",
        2,
        "Locate each hub in its lug ear on the unchanged Y=26, Z=13.3 pivot axis; insert from inboard.",
    ),
    (
        "iglidur GFM-0507-05 plain bearing (existing)",
        2,
        "Press into the Ø7 H7 hub bore to provide the rotating bearing interface.",
    ),
    (
        "M2.5 x 6 countersunk socket screw, ISO 10642, steel (existing)",
        4,
        "Fasten the OEM hinge leaves to the flat P2 pads on the bench; the hinge axis is unchanged.",
    ),
]

GROUPS = {
    "pivot_hub_l": 3,
    "pivot_hub_r": 3,
}
for _side in ("l", "r"):
    for _xm in ("in", "out"):
        for _ym in ("front", "rear"):
            GROUPS[f"hub_screw_{_side}_{_xm}_{_ym}"] = 3

"""Fabrication, fastener, and motion-group metadata for the R3/R6 slides."""

FAB = {
    "p1_carrier_plate_l": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        (
            "Laser cut; tap M3 rail/beam holes and M2.5 stage-1 stop holes; "
            "countersink M3 stage-2 clearance holes from the top; add the "
            "underside 3.2 mm x 1.2 mm Home/Dock detent dimples; deburr"
        ),
    ),
    "p1_carrier_plate_r": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        (
            "Laser cut; tap M3 rail/beam holes and M2.5 stage-1 stop holes; "
            "countersink M3 stage-2 clearance holes from the top; add the "
            "underside 3.2 mm x 1.2 mm Home/Dock detent dimples; deburr"
        ),
    ),
    "stop_s1_front_l": (
        "Aluminium 6061-T6",
        2.0,
        "Z",
        "Laser cut; 2.8 mm through-hole; countersink M2.5 from underside",
    ),
    "stop_s1_front_r": (
        "Aluminium 6061-T6",
        2.0,
        "Z",
        "Laser cut; 2.8 mm through-hole; countersink M2.5 from underside",
    ),
    "stop_s1_rear_l": (
        "Aluminium 6061-T6",
        2.0,
        "Z",
        "Laser cut; 2.8 mm through-hole; countersink M2.5 from underside",
    ),
    "stop_s1_rear_r": (
        "Aluminium 6061-T6",
        2.0,
        "Z",
        "Laser cut; 2.8 mm through-hole; countersink M2.5 from underside",
    ),
    "stop_s2_front_l": (
        "Aluminium 6061-T6",
        5.0,
        "Z",
        "Laser cut; tap M3 through; deburr",
    ),
    "stop_s2_front_r": (
        "Aluminium 6061-T6",
        5.0,
        "Z",
        "Laser cut; tap M3 through; deburr",
    ),
    "stop_s2_rear_l": (
        "Aluminium 6061-T6",
        5.0,
        "Z",
        "Laser cut; tap M3 through; deburr",
    ),
    "stop_s2_rear_r": (
        "Aluminium 6061-T6",
        5.0,
        "Z",
        "Laser cut; tap M3 through; deburr",
    ),
    "pull_beam": (
        "Aluminium 6061-T6",
        0,
        "X",
        (
            "Cut from 10 x 5 mm rectangular bar; drill and tap the vertical "
            "end-tab holes and horizontal rear stabilizer holes; deburr"
        ),
    ),
    "pull_beam_tab_l": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        "Laser cut; M3 through-holes countersunk from the top; deburr",
    ),
    "pull_beam_tab_r": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        "Laser cut; M3 through-holes countersunk from the top; deburr",
    ),
}

FASTENERS = [
    (
        "ISO 10642 M2.5 x 6 countersunk screw",
        4,
        "Clamp the stage-1 hard stops to the P1 plates from below",
    ),
    (
        "ISO 10642 M3 x 8 countersunk screw",
        4,
        "Clamp the stage-2 hard stops to the P1 plates from above",
    ),
    (
        "ISO 10642 M3 x 8 countersunk screw",
        4,
        "Clamp the pull-beam end tabs to P1; existing beam_screw stems",
    ),
    (
        "ISO 7046 M3 x 8 countersunk screw",
        2,
        "Clamp the pull-beam bar to its end tabs",
    ),
    (
        "M3 x 8 pan-head screw",
        4,
        "Retain the stabilizer feet on the existing pull-beam rear interface",
    ),
]

# New moving parts only. Existing deployment.GROUPS entries are unchanged.
GROUPS = {
    "stop_s1_front_l": 1,
    "stop_s1_front_r": 1,
    "stop_s1_rear_l": 1,
    "stop_s1_rear_r": 1,
    "stop_s2_front_l": 1,
    "stop_s2_front_r": 1,
    "stop_s2_rear_l": 1,
    "stop_s2_rear_r": 1,
    "stop_s1_front_l_screw": 1,
    "stop_s1_front_r_screw": 1,
    "stop_s1_rear_l_screw": 1,
    "stop_s1_rear_r_screw": 1,
    "stop_s2_front_l_screw": 1,
    "stop_s2_front_r_screw": 1,
    "stop_s2_rear_l_screw": 1,
    "stop_s2_rear_r_screw": 1,
    "pull_beam_tab_l": 1,
    "pull_beam_tab_r": 1,
    "pull_beam_bar_screw_l": 1,
    "pull_beam_bar_screw_r": 1,
}

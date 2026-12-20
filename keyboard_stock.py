# Fabrication data for the flat keyboard carriers and bolted support frame.
# All keyboard parts stay with chassis group 0, so there are no GROUPS additions.
# Assemble floor adapters and metal spans first, then printed risers and carrier
# adapters, and finally carriers and UHK modules. Every driver axis is accessible
# at its assembly step.

DEFAULTS: dict[str, float] = {
    # Preserved UHK and carrier datums.
    "carrier_depth": 10.5,
    "carrier_plate_t": 3.0,
    "corner_r": 5.0,
    "port_r": 4.0,
    "lid_window_r": 4.0,
    "harness_d": 16.0,
    "insert_clearance": 4.5,
    "head_d": 9.2,
    "carrier_l": 144.0,
    "carrier_r": 163.0,
    "carrier_span": 141.0,
    "subframe_bolt_d": 3.4,
    "subframe_insert_d": 4.2,
    "subframe_insert_depth": 4.5,
    "subframe_ear_w": 10.0,
    "subframe_ear_overlap": 4.0,
    # Flat side spans, drilled and tapped after laser cutting.
    "side_span_x_in": 198.5,
    "side_span_x_out": 213.5,
    "side_span_y0": 50.0,
    "side_span_y1": 236.0,
    "side_span_z0": 16.0,
    "side_span_t": 4.0,
    # The existing subframe stem is retained for the flat rear XZ span.
    "rear_span_x": 213.5,
    "rear_span_y0": 230.0,
    "rear_span_t": 4.0,
    "rear_span_z0": 34.5,
    "rear_span_z1": 43.0,
    "rear_screw_z": 38.5,
    # Six-millimetre inner cantilevers limit typing deflection without a
    # fastener or nut below the former 34.5 mm lid-clearance datum.
    "inner_span_x0": 8.0,
    "inner_span_x1": 32.0,
    "inner_span_y0": 112.0,
    "inner_span_y1": 227.0,
    "inner_span_z0": 34.5,
    "inner_span_t": 6.0,
    # Printed angled seats and bolted joint adapters.
    "adapter_pad_t": 6.0,
    "adapter_foot_t": 3.0,
    "adapter_foot_w": 12.0,
    "adapter_foot_d": 12.0,
    "adapter_foot_offset": 12.0,
    "adapter_foot_outboard": 4.0,
    "adapter_web_margin": 4.0,
    "adapter_side_web_z1": 24.0,
    "adapter_inner_web_z1": 47.0,
    "adapter_rear_web_z0": 38.0,
    "adapter_rear_web_z1": 42.5,
    "adapter_rear_z1": 42.5,
    "adapter_rear_screw_offset": 10.0,
    "adapter_rear_foot_w": 28.0,
    "floor_adapter_x0": 203.0,
    "floor_adapter_x1": 212.5,
    "floor_adapter_yw": 20.0,
    "floor_nut_trap": 6.2,
    "floor_nut_trap_depth": 2.6,
    "floor_nut_shoulder": 1.1,
    "tap_d": 2.5,
    "csk_d": 6.8,
    "csk_h": 1.86,
    "rear_cbore_d": 6.0,
    "rear_cbore_depth": 1.8,
    "rear_riser_x0": 203.0,
    "rear_riser_x1": 213.5,
    "rear_riser_foot_y0": 216.0,
    "rear_riser_screw_x": 208.5,
    "rear_riser_screw_y": 222.0,
    "inner_join_x0": 6.0,
    "inner_join_x1": 40.5,
    "inner_join_foot_x1": 32.0,
    "inner_join_foot_y0": 218.0,
    "inner_join_screw_x": 20.0,
    "inner_join_screw_y": 223.0,
    "inner_join_rear_screw_x": 36.0,
}

FAB: dict[str, tuple[str, float, str, str]] = {
    "carrier_l": (
        "Aluminium 6061-T6",
        3.0,
        "L",
        "Laser cut; deburr; clear anodize; rounded through lid window; M4 seats down.",
    ),
    "carrier_r": (
        "Aluminium 6061-T6",
        3.0,
        "R",
        "Laser cut; deburr; clear anodize; rounded through lid window; M4 seats down.",
    ),
    "subframe": (
        "Aluminium 6061-T6",
        4.0,
        "Y",
        "Laser cut XZ rear span; deburr; clear anodize; six front M3 tapped holes.",
    ),
    "keyboard_span_l": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        "Laser cut; deburr; clear anodize; tapped adapter and countersunk floor holes.",
    ),
    "keyboard_span_r": (
        "Aluminium 6061-T6",
        4.0,
        "Z",
        "Laser cut; deburr; clear anodize; tapped adapter and countersunk floor holes.",
    ),
    "keyboard_inner_span_l": (
        "Aluminium 6061-T6",
        6.0,
        "Z",
        "Laser cut; deburr; clear anodize; tapped holes; no hardware below Z=34.5.",
    ),
    "keyboard_inner_span_r": (
        "Aluminium 6061-T6",
        6.0,
        "Z",
        "Laser cut; deburr; clear anodize; tapped holes; no hardware below Z=34.5.",
    ),
}

for _side in ("l", "r"):
    for _station in (1, 2):
        FAB[f"keyboard_floor_adapter_{_side}_{_station}"] = (
            "PETG-CF",
            0.0,
            "Z",
            "Print foot on bed; 5 perimeters; 60% gyroid; insert and square nut first.",
        )
    FAB[f"keyboard_rear_riser_{_side}"] = (
        "PETG-CF",
        0.0,
        "Z",
        "Print foot on bed; 5 perimeters; 60% gyroid; bolt to side and rear spans.",
    )
    FAB[f"keyboard_inner_join_{_side}"] = (
        "PETG-CF",
        0.0,
        "Z",
        "Print foot on bed; 5 perimeters; 60% gyroid; clear rear screw access.",
    )
    for _mount in ("front_out", "rear_out", "inner"):
        FAB[f"keyboard_adapter_{_side}_{_mount}"] = (
            "PETG-CF",
            0.0,
            _side.upper(),
            "Print foot on bed; 5 perimeters; 60% gyroid; install M3 insert first.",
        )

FASTENERS: list[tuple[str, int, str]] = [
    (
        "ISO 7380 M3 x 6 stainless button-head screws",
        6,
        "Carrier ears to the six printed angled-adapter inserts.",
    ),
    (
        "M3 x 4 mm short heat-set brass inserts, 4.2 mm pockets",
        10,
        "Six carrier adapters and four floor adapters.",
    ),
    (
        "ISO 10642 M3 x 6 stainless countersunk screws",
        8,
        "Base-to-floor adapters and printed feet to tapped side spans.",
    ),
    (
        "ISO 7380 M3 x 5 stainless button-head screws",
        6,
        "Rear adapters, risers and inner joins to the tapped rear span.",
    ),
    (
        "ISO 10642 M3 x 8 stainless countersunk screws",
        8,
        "Side spans to captive nuts and printed feet to 6 mm tapped inner spans.",
    ),
    (
        "DIN 557 M3 steel square nuts",
        4,
        "Side-loaded captive nuts clamping floor-adapter shoulders to side spans.",
    ),
    (
        "Existing UHK supplier M4 carrier mounting sets",
        8,
        "Unchanged stock-module joints at four carrier stations per side.",
    ),
]

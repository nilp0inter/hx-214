# HX-214 design decisions

[Requirements](REQUIREMENTS.md) define the outcomes. These decisions explain which interfaces to preserve and why. A failed fit check reopens a question. It does not authorize a new design.

## ADR-001 — Use the factory kickstand hinges

**Accepted · LAP-001, LAP-002, LAP-003, LAP-004, LAP-005**

Remove the detachable kickstand support, not the hinges integrated into the Duo. The custom folding link replaces the support. Its upper end connects to the original stand interface. The display hinge remains independent.

The Duo reference shell does not model every internal connection. A gap in that model is not evidence that the laptop needs another support. Do not drill the laptop or add a tray, clamp frame, retention pads or a second set of laptop hinges. These add thickness and parts without using the intended attachment.

**CAD review:** In `motion.py`, the stand leaves move with the link. The factory brackets move with the Duo base. `OEM_stand_hinge` connects those groups. `Duo_Lid_Hinge` connects the base and lid. Neither joint replaces the lower link pivots at the sliders.

**Open before fabrication:** Use the stand-side screws, not the access-panel screws. U1617 estimates 8 mm screw spacing and 150 mm between hinge centers. Confirm the pattern, thread, engagement, axis and available rotation on the actual unit. Do not use the modeled M2.5 hardware as a drilling template.

**Evidence:** U180, U1425, U1580, U1617 and C626. Compare `deployment.py` and `motion.py` at `8df4fad` (factory brackets), `8977afc` (superseded cradle) and `ec164ef6c1` (restored interface).

## ADR-002 — Keep the keyboard angle fixed

**Accepted · KBD-001, KBD-002**

Use the existing ergonomic support as the reference for each half. Integrate the uncovered keyboard into the console. Do not add a mechanism that raises the keyboard during deployment. The owner allowed small aesthetic adjustments, not a change to an adjustable keyboard.

**Evidence:** U180 and U409. The fixed-angle instruction in U409 supersedes the earlier option in U363.

## ADR-003 — Adapt the HB-101P shape, not its obsolete controls

**Accepted · ENC-001, ENC-002**

Use the smooth black wedge, thin front edge and curved sides to identify the console. Keep the integrated controls functional. Do not add imitation cartridge slots. Use the HX-214 name rather than Duo branding on the enclosure.

**Evidence:** U72, U363, U409 and U525. The handle has its own reference requirement, independent of the overall shell.

## ADR-004 — Reduce machining without changing the product

**Accepted · MFG-001, MFG-002, LAP-001**

Prefer laser-cut aluminum sheet. Flat and bent parts are both acceptable. A bend can replace a separate bracket and its screws. Include bend radius, tool access and forming cost in the comparison.

If sheet cannot meet the requirement, prefer 3D-printed PETG. Check strength, creep, temperature and fit for the intended use. PETG-CF is not the default.

Use CNC machining only when necessary. Record the specific requirement that rules out both sheet and PETG. If only a bore needs machining, specify that operation rather than milling the entire part. Preserve the factory hinges and keyboard geometry.

Compare quotes for the same scope. Include tapping, countersinking, pockets, finishing, printed parts and hardware. A DXF describes a blank, not necessarily a finished part. A higher plate count alone does not demonstrate a saving.

**Evidence:** Owner's cost redesign request, approval of the full R1–R10 scope and subsequent material guidance: flat or bent laser-cut aluminum, PETG before CNC. `ec164ef6c1` is the comparison baseline, not a fixed part count.

## ADR-005 — Seat the Duo in the enclosure

**Accepted · DEP-001, DEP-002, DEP-003, LAP-006**

The laptop slides out closed. The link lifts it and the factory stand hinges let it rotate into the recessed seat near the connector. The lid opens on its own hinge. These are coordinated movements, not a requirement for discrete slide strokes.

Do not add a separate prop under the laptop. The seat and linkage support it together. Rear anti-tip feet under the chassis serve a different purpose. Their need and footprint remain open. Three stable positions do not imply three separate locks. A driven animation cannot establish stability.

**Evidence:** U1425, U1442, U1580 and M435–437.

## ADR-006 — Support the keyboard independently

**Accepted · KBD-003, KBD-004, SAF-002**

Keep the lower cases, steel plates and electronics. Replace the upper covers with the console surface. Use an open frame around the laptop path to support both carriers. Avoid redundant ribs that add weight without improving stiffness. Keep the two halves in their relative orientation when changing the common pitch.

**Evidence:** U2484, U2512–2517, U3141–3144, M443, M547–552 and R659–665. See `8df4fad` for the open frame.

## ADR-007 — Assign prints by size and detail

**Accepted constraints · MFG-003, MFG-004, MFG-005**

Use the [printer limits](REQUIREMENTS.md#printer-limits) for each part. A part need not fit both machines. Prefer the MINI for small adapters, insert seats and fine features. Prefer the Ender5BooM for large shell sections. If a large part needs fine detail, consider a separate MINI-printed insert.

Design walls around the selected perimeter width, not the nozzle diameter alone. The Ender draft preset uses 1 mm perimeter paths. Do not assume it reproduces a feature that works with the MINI's 0.45 mm paths. Check the sliced paths around holes, bosses, ribs and slots. Use a sample in the intended material and orientation to establish clearances.

Prefer PETG for rigid functional prints. Consider PLA for fit prototypes and TPU for compliant parts such as feet. These are selection guidelines, not proof of strength, heat resistance or flexibility.

**Evidence:** Owner's two-printer and filament inventory. The local PrusaSlicer profiles supply the dimensions and reference settings, not a qualification for every filament.

Source keys refer to the [requirements evidence register](REQUIREMENTS.md#evidence-register).

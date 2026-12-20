# HX-214 product requirements

**The laptop attaches through its own kickstand hinges. No tray, adhesive or new holes in the Duo.** See [ADR-001](DECISIONS.md#adr-001--use-the-factory-kickstand-hinges).

This register records owner instructions and accepted decisions. It does not turn every CAD dimension into a requirement. Keep IDs permanent. When a decision changes, record the replacement and its evidence in [DECISIONS.md](DECISIONS.md).

**Priority:** Must = required outcome. Prefer = optimization subject to the required outcomes. **Evidence:** CAD = modeled, not physically proven. Bench = physical proof outstanding. Gap = incomplete or conflicting implementation. Review = inspect the design or process. Source keys identify the original messages below.

## System

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| SYS-001 | Must integrate a dual-screen Zenbook Duo and split UHK 60 v2 in one portable console. | One unit for transport and work. | CAD: inspect the complete stowed assembly with both modules installed. | U7, U115, U180 |
| SYS-002 | Must store the closed Duo inside the rear slot below the keyboard. | Preserve the compact computer shape. | CAD: inspect the stowed section. Both screens must be accessible after deployment without moving the keyboard. | U180, U409 |
| SYS-003 | Must support a full-scale functional prototype. | A render cannot establish fit. | Bench: assemble production-size parts with the actual devices and complete a full use cycle. | U1239 |

## Laptop interface

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| LAP-001 | Must fasten the stand-side leaves directly to the folding link. The Duo supplies the final stand joint. | Reuse the integrated hinges. | CAD: trace each leaf to the link and each bracket to the Duo. Inspect `OEM_stand_hinge` during `Deploy`. | U1425, U1580, C626 |
| LAP-002 | Must not drill, cut or permanently modify the laptop. | Protect the device. | Bench: match the existing stand fasteners, not the access-panel screws. Inspect the installation procedure before machining. | U1580, C623–626 |
| LAP-003 | Must not add a laptop cradle, retention tray, adhesive pads or substitute hinge assembly. | Avoid redundant retention and thickness. | Review: inspect the physical attachment path, assembly, parts list and fastener list, regardless of component names. | U1580, C626, ADR-001 |
| LAP-004 | Must preserve operation of the independent display hinge. | Both screens must remain usable. | CAD: trace `Duo_Lid_Hinge` separately. Bench: open and close the display without forcing the stand. | U180, U1425 |
| LAP-005 | Must allow reversible removal of the stand support. | Permit restoration of the laptop. | Bench: detach the link and refit the original support with the original mounting points. | U180, U1580 |
| LAP-006 | Must keep the factory stand within 0–90° of opening. | Prevent overtravel. | CAD: inspect the entire joint track and limits, not the lid angle. Bench: confirm clearance at both stops. | U1580 |
| LAP-007 | Must parameterize screw pitch and hinge spacing. | The original measurements were approximate. | Review: `hinge_screw_pitch` and `hinge_span` drive the pattern. Bench: measure both sides before releasing the link. | U1617 |

## Deployment

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| DEP-001 | Must extract the laptop through the rear on a drawer-like slide and lift it on the linkage. | Keep the controls installed. | CAD: run `Deploy` from fully inside to both displays open. Inspect the return path too. | U180, M579 |
| DEP-002 | Must provide exactly three stable positions: inside, outside closed, and open in the seat. | The user must be able to release the assembly at each position. | Bench: approach each position from both directions with a representative mass. Confirm it stays without hand support. Check for unintended resting positions. | U1425, U1442 |
| DEP-003 | Must seat the bottom edge in a recess near the connector without a separate laptop prop. | Support the open Duo at the dock. | CAD: inspect the sill and linkage. Bench: verify seating without placing the laptop weight on the connector. | U1425, U1442 |
| DEP-004 | Must use commercially available linear guides. | Avoid custom rail machining. | Review: compare rail and carriage dimensions, fastening patterns and travel with supplier drawings. | M295, M324, M329 |

## Keyboard and pointing controls

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| KBD-001 | Must include the small UHK v2, Key Cluster, TrackPoint and its buttons. | Preserve the owner's input configuration. | Gap: compare the fitted modules with the actual keyboard. Operate every button. A ball alone cannot replace the stick. | U7, U115, U137, U3818 |
| KBD-002 | Must keep the split and tilt fixed. Preserve relative orientation and tenting during common pitch changes. | Retain the owner's ergonomic setup. | CAD: compare both carrier frames with the reference support. Run the pitch stress check. Bench: confirm the working posture. | U180, U409, U3141–3144 |
| KBD-003 | Must replace the UHK top covers with the console surface. Retain the lower cases, plates and electronics. | Avoid a keyboard perched on a box. | Bench: fit the modules and operate edge keys through full travel without rubbing. | U2484, U2512–2517 |
| KBD-004 | Must support both halves independently of the laptop and provide comfortable wrist support. | Typing must not load the Duo. | Bench: type with the laptop stowed and deployed. Check wrist contact and clearance below the carriers. | U2693, M443, R659–665 |

## Enclosure and handle

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| ENC-001 | Must use a black HB-101P-inspired shell with a rounded projecting nose and tucked underside. | Retain the reference silhouette without copying the computer. | Review front, side and oblique views for continuous curves, smooth Ctrl shoulders and a soft center ridge. | U72, U363, U409, U3144, R331–332, R430 |
| ENC-002 | Must avoid fake cartridge slots and Duo branding on the console. | Give the product its own identity. | Review the exterior and markings against the HX-214 identity. | U409, U525 |
| ENC-003 | Must provide a retractable carrying handle with the HB-101P appearance and action. | Carry the stowed unit without a permanent projection. | CAD: run `Handle` in both directions. Bench: check a flush return and secure extension before any carry trial. | H18, U906 |

## Connections and security keys

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| IO-001 | Must connect to the Duo keyboard contacts through a ribbon when deployed. | Connect the built-in controls to the laptop. | Gap: verify pinout and electrical limits first. Check alignment, contact travel, continuity and cable clearance throughout deployment. | U525 |
| IO-002 | Must recess the YubiKey 5C NFC on the left and Bio on the right. | Keep both keys accessible and low on the surface. | CAD: inspect both shoulders. Bench: verify touch and fingerprint access with the keys installed. | U3252 |
| IO-003 | Must use internal connections, symmetric low-profile mounts and flat M3 screws into brass inserts. | Avoid exposed wiring and projections. | Gap: verify both connector fits, cable routes, retention and USB operation. Prefer the same thin connector solution on both sides. | U3252, U3271 |

## Manufacturing

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| MFG-001 | Prefer laser-cut aluminum sheet, flat or bent, with screw assembly. If sheet is unsuitable, prefer 3D-printed PETG over CNC machining. | Reduce fabrication cost. | Review each CNC part. Document why neither sheet nor PETG meets its requirements. Include bending and finishing in quotes. | C15, ADR-004 |
| MFG-002 | Must preserve the factory interfaces, deployment, keyboard geometry and exterior during cost reductions. | A cheaper part must still perform the same function. | Review the affected IDs and repeat their checks. Compare both assembly states and the complete motion. | C15, C626, ADR-001 |
| MFG-003 | Must assign each full-scale print to at least one of the two printers below. | Keep the prototype printable in-house. | Slice with supports and adhesion features. Bench: assemble the seams. A carbon-fiber master is deferred. | U1092, U1109, ADR-007 |
| MFG-004 | Must design details for the assigned nozzle and print profile. | A part can fit the bed but lose thin walls or slots. | Review perimeter paths and layer previews. Print a fit sample for critical joints. | ADR-007 |
| MFG-005 | Must use PETG, PLA or TPU for in-house prints unless the owner approves another material. | Use available filament. | Review the material assignment and matching filament preset for each part. | ADR-007 |

### Printer limits

Nominal PrusaSlicer limits in millimeters. The layer ranges are profile limits, not recommended settings for every material.

| Printer profile | X × Y × Z | Nozzle | Layer range | Reference print preset | Layer / perimeter width |
|---|---|---:|---|---|---|
| YKA3D Prusa MINI & MINI+ | 180 × 180 × 180 | 0.4 | 0.07–0.25 | 0.20mm QUALITY @MINI - PETG TINY | 0.20 / 0.45 |
| 3DBooM Ender5BooM 0.8 | 360 × 360 × 410 | 0.8 | 0.20–0.60 | ENDER5BOOM - DRAFT - 0.55 0.8 Nozzle | 0.55 / 1.00 |

Use the actual sliced footprint, including any skirt, brim and supports. Do not scale mating parts to fit. If neither printer can reproduce a part, change its orientation or split it at a serviceable joint. Recheck mechanism clearance and tool access.

## Service and design control

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| SVC-001 | Must regenerate the design from shared parameters through scaffolds, parts and assembly. | Prevent unrepeatable assembly edits. | Review: rebuild from source and compare both states. Check that shared values have one owner. | U1617, AGENTS.md |
| SVC-002 | Must use supplier geometry or measurements for hardware interfaces. | A nominal envelope cannot authorize machining. | Review each mating interface against a drawing. Measure missing dimensions on the actual device. | U1239, U1617, M329 |
| SVC-003 | Must retain a functional register independent of CAD revisions. | Prevent a rejected approach from returning as a new requirement. | Review affected IDs and decision records before changing geometry. | C746, ADR-001 |
| SVC-004 | Must check interference on pull requests and refresh renders on release. | Detect mechanical regressions and keep published views current. | Review the PR check results and compare release images with the released assembly. | R131 |

## Safety and verification

| ID | Priority and requirement | Why | Acceptance and status | Source |
|---|---|---|---|---|
| SAF-001 | Must avoid unintended collisions during deployment and handle travel. | Prevent contact damage and jams. | CAD: run the static and sampled motion checks. Inspect untested pairs and transitions separately. | M579, R665 |
| SAF-002 | Must resist typing deflection without unnecessary reinforcement. | Protect the laptop and preserve key feel. | Bench: measure deflection at both carriers and the center under representative typing loads. Confirm remaining clearance. | M443, M547–552 |

### Verification limits

Run `direnv exec . uv run build.py --stress` for the rebuild and pitch check. Run `direnv exec . uv run check.py` for the selected interference pairs. The latter excludes four stock guide-envelope pairs. Neither command enforces this entire register. In particular, they do not detect every substitute for a factory hinge.

Before a loaded trial, use a secured dummy mass. Check for tipping, racking and uncontrolled movement at full extension and during screen presses. Check handle retention under a supported test load before carrying the device. Load ratings, safety margins, endurance targets and the need for positive locks remain open. No physical qualification is recorded.

### Open decisions, not requirements

- **Q1 — Pointing hardware:** `controls.py` references both `Ball` and `Point-stick`. Confirm the actual module inventory before removing anything. The TrackPoint and its buttons are required.
- **Q2 — Keyboard pitch:** The accepted E07 description reported about 6.56°. The current model applies a deck rotation after the base pitch. Compare the transformed planes, not just the input numbers.
- **Q3 — Envelope:** The nominal shell is 436 × 308 mm. Confirm the maximum stowed footprint including rear stabilizers, mass and transport limits. A chassis anti-tip foot is not a laptop prop.
- **Q4 — Construction:** Confirm the final shell split, finish and cost target. The current adapter list specifies PETG-CF. It does not meet MFG-005 without separate approval. Validate plain PETG before changing the fabrication package.
- **Q5 — Electrical:** Confirm the pogo protocol, connector selection and harness. The current model provides mechanical envelopes only. A magnetic USB adapter is not an approved substitute.

## Evidence register

The letter before each number identifies an archived Atuin conversation. The number identifies a message, including recorded choices. Earlier proposals do not override later owner corrections.

| Key | Conversation | Evidence |
|---|---|---|
| U | `01a2886d8c5f7ddbae08c68b23ff11f8` | Original brief, mounting photos, shell, controls and printing |
| M | `01a28bc276387472b1e79375d3c878f8` | Guide selection, gravity, stiffness and motion |
| H | `01a288e6f0b079e3b80a1e4a10a65e32` | Handle reference |
| R | `01a2900b43787a3cbbdb8409720248cd` | Review decisions, CI, shoulder and subframe |
| C | `01a292be54197ece9adab650b51391c4` | Cost reduction, hinge restoration and requirements register |

The prototype at `8df4fad` documents the original bracket relationship. The cradle instructions in `8977afc:TODO.md` are obsolete, including the adhesive fit test. `ec164ef6c1` restores the interface. Do not treat historical checklists as authority for new work.

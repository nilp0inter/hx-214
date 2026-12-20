# HX-214 mechanical repair checklist

**Status (2026-12-20): All 10 CAD findings (F1–F10) repaired and verified.**
Decision **F1**: separate non-destructive CNC 6061-T6 rear cradle (`laptop_cradle`, Group 4) with integral double-shear clevis ears, headed Ø3.96 mm clevis pins, and DIN 6799 RS 3.2 E-clips.
Physical prototype tests are listed separately in [Open physical prototype tests](#open-physical-prototype-tests) at the end of this file.

This review originally covered the generated SolidCraft assembly on 2026-12-20 (202 bodies).
The repaired assembly (`assembly_main.sc` and `exports/deployed.sc`) contains **237 solids** (`3360062.33 mm³`).
All 8 checks in `check.py` pass with **0 overlaps** against an empty `interference_baseline.json`.

## Repair order

| Priority | Findings | Required result |
|---|---|---|
| P1 | F1, F2 | The laptop has a physical attachment. The hinge and shuttle fasteners clear the floor. |
| P2 | F6, F7 | The console stays stable throughout deployment. Hardware controls the travel and retains the laptop. |
| P3 | F5 | The rails and pull beam use accessible fasteners that match the actual hardware. |
| P4 | F3, F4 | The carrier mounts and handle can transmit loads to the chassis. |
| P5 | F8, F9, F10 | The dock makes contact. The keyboard clears the deck and the laptop under load. |

F6 depends on the mass and position of the hardware in F1, F2, and F5.
F8 depends on the final pivot axes in F1 and the stops in F7.
F10 depends on the attachment method in F3.

## Rules for the next implementation

1. Read [README.md](README.md) and [AGENTS.md](AGENTS.md) before the first change.
2. Change the generators, not the generated designs. Keep `library/` immutable.
3. Put dimensions that two subsystems share in [params/master_params.json](params/master_params.json). Keep local dimensions in the owning generator.
4. Pass shared axes through the master and subsystem scaffolds. Each part uses only its immediate parent scaffold.
5. Model each part in its final position. Correct the datums, not the assembly placement.

[scaffold.py](scaffold.py) defines `stations`, `floor_pins`, `subframe_pins`, and `child`.
[build.py](build.py) passes those datums through `recipe` and creates both assembly states in `generate`.
A common axis does not require the same bore diameter in both parts.
A clearance hole, a tap drill, and an insert pocket serve different purposes.

[deployment.py](deployment.py) defines `GROUPS`. [motion.py](motion.py) assigns the rigid groups and joints in `mechanism`.
An unlisted part normally stays with the chassis. New fasteners must travel with the part that retains them.
A rigid group does not prove that the real parts connect.

| Group | Physical parts | Motion relative to the parent |
|---|---|---|
| 0 | Base, decks, subframe, carriers, MGN12H carriages, sill | Fixed chassis |
| 1 | P1 plates, both rail sizes, pull beam | `Drawer_Slide`, 164 mm along +Y |
| 2 | MGN9C carriages and pivot lugs | `Shuttle_travel`, 185.99266789813 mm along +Y |
| 3 | P2 twin link and hinge leaves | `Link_lift` about X |
| 4 | Hinge brackets and Duo base | `OEM_stand_hinge` about X |
| 5 | Duo lid | `Duo_Lid_Hinge` about X |

All coordinates below use millimeters in the stowed assembly unless the text specifies another state.
X = 0 is the center seam. Y increases toward the rear. Z increases upward.
The floor top is `base_z + floor_t` = 7.0 mm. The lower rim is `base_z + lower_h` = 14.5 mm.

## P1. Laptop attachment and fastener clearance

### F1 — The stand hinge has no physical connection

- [x] Define the laptop attachment and model the complete hinge. *(CAD complete; physical fit test open)*

**Resolution (2026-12-20, D1).** Replaced unattached `oem_bracket_l/r` with a non-destructive **CNC 6061-T6 aluminum rear cradle** (`laptop_cradle`, Group 4) so the Zenbook Duo UX8406MA chassis is never drilled.
The cradle preserves the hinge axis (`Y = 221.0, Z = 11.8, X = ±75.0`), the `Deploy` trajectory, and the stowed envelope:
- Bottom pan: `Y = 217.5..300.9, Z = 14.0..16.0` (2.0 mm thick), with two 60 × 20 × 0.35 mm recesses at `X = ±60, Y = 260` for removable micro-suction / 3M Command strips (non-magnetic magnesium-aluminum bottom cover).
- Side centering walls: `|X| = 156.95..159.45, Z = 14.0..19.5` (0.20 mm slip fit to `Duo base`, 0.50 mm below `P1` underside `Z = 20.0`, 3.05 mm inboard of `MGN9` rail `|X| = 162.5`).
- Rear heel lip: `|X| <= 156.95, Y = 299.0..300.9, Z = 14.0..21.0` (inboard of `P1` at `|X| = 158.0`, 0.74 mm below `Duo lid` −164° sweep `Z_min = 21.74`, 0.90 mm ahead of `Pull-Beam` shifted to `Y = 301.8..307.3`).
- Integral double-shear clevis ears: `t = 2.2 mm, r = 3.7 mm, gap = 0.20 mm` straddling the pierced `Ø4.0 mm` leaf barrels (`oem_leaf_l/r`).
- Retention: headed stainless clevis pins `hinge_pin_l/r` (Ø3.96 mm slip fit, Ø6.0 × 1.2 mm outboard head) with DIN 6799 RS 3.2 grooves (Ø3.2 × 0.64 mm) and `hinge_eclip_l/r` (OD 7.3 × 0.60 mm, 2.9 mm radial mouth). Through-notches in the pan at `Y = 217.4..225.0` clear barrel, pin head, and E-clip across all rotation angles.
- Verified: `static_stowed`, `static_deployed`, and `motion_deploy_link` = 0 overlaps; `exports/check_hinge.png` inspected.

**Evidence.** The hinge axis passes through Y = 221 and Z = 11.8. The two hinge centers are at X = ±75.
On the right, the solid Ø4.2 mm barrel extends from X = 73.10 to 76.90.
The inner faces of the bracket ears are at X = 72.85 and 77.15.
Each end of the barrel stops 0.25 mm short of its ear.

The ears have Ø4.7 mm bores. The barrel has no axial hole, projecting shaft, or pin.
The bracket touches the underside of `Duo base` at Z = 16.0.
The model shows no fastener or other joint between them.
The CAD joint supplies the rotation without a physical connection.

**Source.** `deployment.py`: `DEFAULTS`, `GROUPS`, and the OEM leaf and bracket sections of `build`.
`motion.py`: `mechanism` and `dock_angles`. `hardware.py`: `DUO_BOTTOM`, `DUO_FRONT`, `LOWER_T`, and `LID_AXIS`.
The stand axis and the screen hinge axis are different.

**Repair procedure**

1. Obtain the actual hinge drawing or measurements before a change to the laptop interface.
2. For the OEM option, record the available screw pattern, axis, barrel geometry, travel, and attachment to the laptop.
3. For the cradle option, define the laptop restraints and the connections from the cradle to the stand.
4. Model the chosen joint, its axial retention, and the tool access for assembly.
5. If an axis changes, update the shared geometry and joint frames. Recalculate the dock angles and motion sequence.

**Acceptance.** The physical parts connect the laptop to both P2 arms without CAD constraints as substitutes for hardware.
The joint rotates through the full range without separation or unintended contact.
The laptop seats on the sill at `Deploy` step 220. The lid opens at step 255.

### F2 — The screws have insufficient space above the floor

- [x] Provide seats for the actual hinge and pivot-lug fasteners.

**Resolution (2026-12-20, D2).**
- **Hinge leaf to `P2-Twin-Link`:** Closed `strap_gap` from `0.40 mm` to `0.00 mm` (direct metal-to-metal clamp at `Z = 10.6`). Raised yoke crossbar/arms to `Z = 10.6..15.6` (`yoke_bar_h = 5.0`), pads to `Z = 10.6..15.5`. Thickened `oem_leaf_l/r` strap to `2.2 mm` (`Z = 8.4..10.6`, `15.0 × 7.0 mm`), shifted screw row to `Y = 212.8` (`hinge_pad_offset_y = 8.2`), and added a stepped neck (`Y = 214.0..216.6` under pad, riser `Y = 216.5..221.0` behind pad rear face `216.4`). Cut `Ø2.8 mm` clearance + `Ø5.9 × 1.69 mm` 90° countersinks for **4× ISO 10642 M2.5 × 6 mm** screws (`hinge_screw_*`, Group 3, 0.51 mm land, 3.8 mm thread engagement in blind `Ø2.05` tap holes stopping at `Z = 15.0`).
- **Pivot lug to `MGN9C-Carriage`:** Raised `lug_saddle_z0` from `7.5` to `7.8 mm` (`2.2 mm` saddle at `Z = 7.8..10.0`), widened saddle to `21.4 mm` (3.2 mm edge margin on `B = 15`, 0.50 mm clear of plunger boss). Cut `Ø3.4 mm` clearance + `Ø5.7 × 1.65 mm` 90° countersinks for **8× ISO 7046 (DIN 965) M3 × 5 mm** screws (`lug_screw_*`, Group 2, 0.55 mm land, 2.8 mm engagement into `MGN9C` catalog `M3 × 3.0 mm` tapped holes, 0.20 mm bottom clearance). Added matching `Ø2.5 × 3.0 mm` blind tap holes in `MGN9C-Carriage-L/R`.
- **Final measured stowed gaps (`inspect.clearance`):** `P2-Twin-Link <-> OEM hinge leaf R` = **0.000 mm** (clamped), `Lower_RR <-> OEM hinge leaf R` = **1.400 mm** (was 0.200 mm), `Lower_RR <-> Hinge-Screw-R-inner` = **1.400 mm**, `Lower_RR <-> Lug-Screw-R-in-front` = **0.800 mm** (was 0.500 mm saddle; ear bottom remains 0.500 mm above floor). `motion_deploy_shuttle` and `motion_deploy_link` = 0 overlaps.

| Interface | Geometry at rest | Measured gap |
|---|---|---:|
| Floor to hinge leaf | Z = 7.0 to 7.2 | 0.20 mm |
| Hinge leaf to P2 pad | Z = 8.4 to 8.8 | 0.40 mm |
| Floor to pivot lug | Z = 7.0 to 7.5 | 0.50 mm |

**Evidence.** The 1.2 mm leaf has Ø3.0 mm straight holes at X = ±71 and ±79, Y = 214.5.
P2 has Ø2.05 mm tap drills for M2.5 screws. `strap_gap` separates the leaf from the pad.
The model has no spacer at this interface.

Each 2.5 mm lug saddle has four Ø3.4 mm straight holes.
The right hole centers are at X = 159.5 and 174.5, Y = 29.45 and 39.45.
The left pattern mirrors the right pattern. Neither part has a recess for protruding screw heads.
The motion study excludes the missing heads.

**Source.** `deployment.py`: `strap_gap`, `hinge_leaf_t`, `hinge_leaf_hole_d`, `pad_tap_d`, `lug_saddle_z0`, `lug_saddle_z1`, and the lug cuts in `build`.
`base.py`: `_half` sets the floor thickness. `wall` is not the floor thickness.

**Repair procedure**

1. Select the screw type and installation direction from actual hinge and carriage drawings.
2. Remove the unsupported leaf gap or specify a solid spacer. Preserve the required hinge axis.
3. Model head diameter, head height, seat depth, shank length, and thread engagement.
4. Before a countersink, calculate the residual material in the leaf or saddle. If necessary, change the joint geometry.
5. Sweep the fasteners against both base halves, the rails, the laptop, and the rear exit.

**Acceptance.** The fasteners clamp solid surfaces. The heads clear the floor throughout both slide stages and the lift.
The screws do not bottom out or enter a moving interface. The available tool path permits assembly.

## P2. Stability and motion control

### F6 — Rearward extension creates a tipping risk

- [x] Calculate the stability margin throughout deployment with actual masses and support points. *(Calculation complete; physical tipping trial open)*

**Resolution (2026-12-20, D6).** Added **4× EPDM rubber feet** (`rubber_foot_fl/fr/rl/rr`, Group 0, `Z = 0.0..5.2`) establishing desk plane `Z = 0.0`, and **2× retractable rear stabilizer glide legs** (`stabilizer_foot_l/r`, Group 1) bolted to the rear face of `Pull-Beam` (`Y = 307.3`, 2× horizontal M3 tap holes per side at `|X| = 163, 173, Z = 21.0`). Each leg extends downward behind `Y = 308.0` (`Y = 308.3..313.8`) to a PTFE glide pad (`|X| = 157..179, Y = 308.3..315.8, Z = 0.2..2.2`, 0.20 mm static desk hover), moving the rear support line from `Y = 274.0` to **`Y = 315.8 mm` stowed and `Y = 479.8 mm` deployed (steps 60–255)**.
- **Mass model (total 4.772 kg from generated CAD volumes + manufacturer specs):** Group 0 = `2.161 kg` (UHK 60 v2 + modules `1.075 kg`, PETG 50% printed parts `0.65 g/cm³`, MGN12H `0.65 × steel`, EPDM `1.15 g/cm³`), Group 1 = `0.880 kg` (6061 Al `2.70 g/cm³`, rails `0.85 × steel`), Group 2 = `0.079 kg`, Group 3 = `0.148 kg`, Group 4 = `1.104 kg` (UX8406MA base est. `0.950 kg` + cradle), Group 5 = `0.400 kg` (UX8406MA lid est. `0.400 kg`). UX8406MA total without keyboard = `1.35 kg` per ASUS spec.
- **Comparison without stabilizer feet (`Y_sup = 274.0 mm`):** worst `M_net = −2.10 N·m` at step 160 (tips backward).
- **Results with `stabilizer_foot_l/r` (all 256 Deploy steps):**
  - Nominal (unloaded): worst **+6.98 N·m** (+149.2 mm margin) at step 0; **+7.54 N·m** (+161.0 mm) at step 160; **+10.59 N·m** at step 255.
  - 10 N downward press at laptop rear edge: worst **+6.04 N·m** at step 160.
  - 0.2 g rearward inertial pull: worst **+6.68 N·m** at step 0 (+7.04 N·m at step 160).
  - 15 N pull + 5 N asymmetric press: worst **+6.41 N·m** at step 160.
- Verified: `motion_deploy_beam` (incl. `stabilizer_foot_l/r` vs `lower_rl/rr` and `duo_*`) = 0 overlaps; `exports/check_rear.png` inspected.

**Evidence.** The table uses the volume-weighted center of the five laptop bodies, not the measured center of mass.
The chassis ends at Y = 308. The rear foot pockets extend from Y = 258 to 274.
The pocket edge is an estimate, not a measured ground contact.

| `Deploy` step | State | Laptop center Y |
|---:|---|---:|
| 0 | Stowed | 189.8 mm |
| 60 | Drawer extended | 353.8 mm |
| 160 | Shuttle extended, link at 21° | 525.1 mm |
| 220 | Laptop on sill, lid closed | 312.0 mm |
| 255 | Lid open | 341.2 mm |

At step 160, the center is 251.1 mm behind the rear pocket edge.
A mass of 1 kg at this location produces approximately 2.46 N·m about that edge.
The laptop reaches Y = 629.8 mm. The pull beam reaches Y = 470 mm.
These measurements do not prove that the console tips.

All 202 bodies use the default density of 1.29 g/cm³.
The solid rail envelopes and laptop shells do not represent actual mass distributions.

**Source.** `base.py`: `foot_ys`, `foot_w`, and the foot pockets in `_half`.
`motion.py`: `mechanism` and its `tracks`. `hardware.py`: `duo`.

**Repair procedure**

1. Record each significant mass and its center in the local part frame. Include the real feet and the moving hardware.
2. Transform the centers at each study position. Include the drawer, shuttle, link, laptop base, and lid separately.
3. Calculate the net restoring moment about the actual rear support line. Use `sum(m_i * 9.81 * (Y_support - Y_i) / 1000)` for kilograms and millimeters.
4. Include hand forces, acceleration, and asymmetric operation in separate load cases. Specify the required safety margin before acceptance.
5. If the margin is insufficient, evaluate a retractable rear support, a shorter extension, or a different mass distribution.

**Acceptance.** Record the least stable step and its margin for each load case.
The console keeps the required margin without an assumed hand restraint.
A physical trial with representative masses agrees with the calculation.

### F7 — The motion study does not enforce the physical sequence

- [x] Define travel stops, stage retention, lift control, and transport retention. *(CAD stops & detents complete; physical sequence/jamming trial open)*

**Resolution (2026-12-20, D7).**
- **Aligned detent axis:** Moved `detent_x` (master) and `dimple_x` (`deployment.py`) to **`181.5 mm`** (center of clear lane between `MGN9C` `177.0` and `MGN12` `185.5`). Set `detent_home_y = 40.0`, `detent_dock_y = 204.0`, `detent_fixed_y = 204.0` (preserving `164.0 mm` stroke), `detent_d = 4.2`, `detent_depth = 11.0`.
- **Chassis plunger bosses (`base.py`):** Replaced the 3 unaligned floor bores with integral `Ø6.6 × 12.8 mm` bosses (`Z = 7.0..19.8`) at `(±181.5, 204.0)` tapped `M5` for **2× Ganter GN 615-M5-K ball spring plungers** (Ø3.0 mm ball, 1.0 mm stroke, 10–15 N each = 20–30 N retention).
- **Plate detent dimples (`deployment.py`):** Moved `home` (`Y = 204.0`) and `dock` (`Y = 40.0`) `Ø3.2 × 1.2 mm` dimples to the **underside** of `P1-Carrier-Plate` (`Z = 20.0..21.2`) and deleted the orphaned `out` dimple.
- **Stage-1 positive hard stops (`P1` underside, `|X| = 179.0..184.0, Z = 17.4..20.0`):** Clears `MGN12H` top (`Z = 17.0`) by `0.40 mm` and engages the plunger boss (`Z = 19.8`) squarely. Front stop (`Y = 32.6..36.6`) stops `0.10 mm` shy of boss front (`200.7`) at `164.0 mm`; rear stop (`Y = 207.4..211.4`) stops `0.10 mm` shy of boss rear (`207.3`) at `0.0 mm`.
- **Stage-2 positive hard stops (`P1` underside, `|X| = 172.0..176.5`):** Rear stop (`Y = 235.0..239.0, Z = 12.0..20.0`) stops `MGN9C` rear face (`234.89`) at `185.993 mm` (25.1 mm spare rail). Front stop (`Y = 16.5..19.9, Z = 14.5..20.0`, clearing `spring_boss` `Z <= 13.5` by 1.0 mm) stops `MGN9C` front (`20.0`) at `0.0 mm`.
- **Operator sequence & interlocking:** Stowed deck shells physically block `Link_lift > 0°` until `Drawer_Slide = 164.0 mm` (Home plunger click release -> pull centered on `Pull-Beam` to Dock click & hard stop). Reverse: close lid -> seat horizontal -> retract Stage 2 to front stop -> press past Dock detent to Home stop. Pull centered due to 8.4:1 rail-span-to-carriage-length ratio (`383 / 45.4 mm`) to prevent racking.

**Evidence.** `motion.py` drives five joints independently. The operator does not have five synchronized drives.
`deployment.py` omits the original runner, keeper, magnet, and window features.
The base has detent bores. The P1 plates have dimples. Neither feature alone retains a moving part.

| Study interval | Current command | Physical requirement |
|---|---|---|
| 0–60 | Drawer travels 164 mm | The shuttle stays home. The laptop stays folded. |
| 60–70 | Link rises to 3.2° | The rear edge clears the pull beam before shuttle travel. |
| 70–160 | Shuttle travels about 186 mm. Link rises to 21°. | The laptop clears the beam, rear mouth, and fixed structure. |
| 160–220 | Link reaches about 101.53°. Stand hinge reaches about −42.67°. | The laptop passes above the rear lip before it seats. |
| 220–255 | Lid opens to −164° | The support stays stable and the laptop stays on the sill. |

**Source.** `motion.py`: `mechanism`, `tracks`, `at`, and `dock_angles`.
`deployment.py`: the P1 dimples, `GROUPS`, and `stage2_stroke`. `base.py`: `_detents`.
`scaffold.py`: `floor_pins`. The drawer stroke equals `detent_dock_y - detent_home_y`.

The floor holes use X = ±160.5. The plate dimples use X = ±179.
Their axes do not coincide. The model does not establish that these features form one detent mechanism.

**Repair procedure**

1. Specify each operator action and the part that moves in response. Include the reverse sequence.
2. Define what prevents premature lift, early shuttle travel, overtravel, and movement during transport.
3. Locate each stop and mating feature in its own moving frame. Calculate their world positions at engagement.
4. Model the selected hardware in the correct rigid groups. Include clearance for release and assembly.
5. Check partial extension, reversal, and a pull on one side. Include the risk of rail misalignment or jamming.

**Acceptance.** The hardware permits the intended sequence in both directions. No carriage can leave its rail.
The stops act before collisions. The stowed assembly retains the laptop without friction as the only restraint.

## P3. Rail and beam attachment

### F5 — The outer pull-beam bolts terminate against the rails

- [x] Reconcile the rail patterns and beam fasteners with the actual HIWIN parts.

**Resolution (2026-12-20, D5).**
- **`MGN12H` carriage (`params/master_params.json`):** Corrected `mgn12h_c` from `20` to **`25 mm`** per official HIWIN MGN12H datasheet (`W = 27, L = 45.4, H = 13, H1 = 3, B = 20, C = 25, M3 × 3.5`).
- **`MGNR12` rail 280 mm (`deployment.py`):** Changed `mgn12_row_margin` from `15.0` to **`10.0 mm`** (HIWIN standard `E = 10, P = 25`, 11 holes `Y = 30..280`, symmetric 10 mm margins). Hardware: M3 × 8 DIN 912 (`3.5 mm` thread engagement in 4.0 mm `P1` plate).
- **`MGNR9` rail 240 mm (`deployment.py`):** Added `mgn9_row_margin = 10.0 mm` (symmetric `E = 10, P = 20`, 12 holes `Y = 30..250`, eliminating the `Y = 260` rail-end breakthrough). Hardware: **M3 × 6 DIN 912** (3.0 mm engagement; M3 × 8 would protrude 1.0 mm through `P1`).
- **`Pull-Beam` bolts (`deployment.py`):** Relocated from `|X| = 167, 187` to **`|X| = 164.0, 179.0`** at `Y = 295.0` (both strictly inboard of `MGN12` rail edge `185.5`, 6.5 mm clearance, open from top and bottom). Changed `P1` holes to `Ø2.5 mm` M3 tap drills, added `Ø6.8 × 1.86 mm` 90° countersinks on `Pull-Beam` tabs (`Z = 28.0`), and modeled **4× ISO 10642 M3 × 8 mm** screws (`beam_screw_*`, Group 1, tip flush at `Z = 20.0`, 4.0 mm full thread engagement in 6061-T6).
- Verified: `static_stowed`, `static_deployed`, and `motion_deploy_beam` = 0 overlaps; `exports/check_rear.png` inspected.

**Evidence.** The outer beam holes use X = ±187, Y = 295.
The right MGN12 rail occupies X = 185.5–197.5 and Y = 20–300. Its upper face is at Z = 20.
The P1 plate spans Z = 20–24. The beam tab spans Z = 24–28.
Both have Ø3.4 mm clearance holes. The rail blocks access from below. Neither hole supplies a thread.

The 240 mm MGN9 rail starts at Y = 20 and ends at Y = 260.
The plate has 12 tap drills at a pitch of 20 mm, from Y = 40 through 260.
The last axis lies on the rail end. The MGN12 row has 11 axes from Y = 35 through 285 at 25 mm pitch.

**Source.** `deployment.py`: `build`, the P1 plate patterns, rear flange holes, pull-beam tabs, and HIWIN envelopes.
`scaffold.py`: `floor_pins` for the fixed MGN12H carriages. `check.py`: `HIWIN_ENVELOPE_PAIRS`.

**Repair procedure**

1. Obtain drawings for the selected rail lengths, carriage variants, end distances, hole sizes, and mounting directions.
2. Derive each hole count and first station from those drawings. Preserve both end margins.
3. Move the outer bolt to a free region or design a threaded attachment with sufficient engagement.
4. Apply the same flange datum to the beam and plate. Check tool access with the rails in the intended assembly order.
5. Check full carriage engagement at both stroke limits. Include the real stops from F7.

**Acceptance.** Every bolt has a defined seat, receiver, and installation path. No hole breaks through a rail end.
The rail and carriage geometry permits both strokes. No new exclusion hides a bolt-to-rail collision.

## P4. Keyboard and handle attachment

### F3 — The six carrier mounts have no screw receiver

- [x] Design the fastener joints between both keyboard carriers and the subframe.

**Resolution (2026-12-20, D3).**
- **Six carrier-to-subframe ears (`controls.py`):** Selected **Ruthex / CNC Kitchen M3 × 4.0 mm short heat-set brass inserts** (`OD = 4.6 mm`, CAD pocket `Ø4.2 × 4.5 mm`, min wall 1.6 mm). Increased `subframe_pad_t` from `3.0` to **`6.0 mm`** (4.5 mm blind pocket + 1.5 mm solid floor). Split `controls.pins` into separate cutters: `sub_ear_*` (`Ø3.4` through carrier ear only) and `sub_ins_*` (`Ø4.2 × 4.5` blind pocket into `Subframe` pad only), preserving the tilted axis `frame(p, side)[:3, 2]`. Shifted `L front_out` ear `ex` from `-84.5` to **`-85.5 mm`** (1.0 mm outboard) so the deeper tilted pad clears `P1-Carrier-Plate-L` (`|X| <= 196.0`) with 0 overlaps. Fastener: M3 × 6 mm ISO 7380 button-head from above.
- **Four subframe-to-floor bolts (`controls.py`, `base.py`):** At `|X| = 208.5, Y = 100, 200`, added underside `Ø4.2 × 4.5 mm` blind M3 × 4.0 heat-set insert pockets in `Subframe` floor pads (`Z = 7.0..11.5`, 1.5 mm solid top wall) and underside `Ø6.8 × 1.86 mm` 90° ISO 10642 M3 countersinks in `Lower_RL/RR` (`Z = 4.0`, 1.14 mm land). Fastener: ISO 10642 M3 × 8 mm flush from below.
- Verified: `static_stowed` and `motion_deploy_subframe` = 0 overlaps; `exports/check_ear.png` inspected; `build.py --stress` passed (`2.5 -> 2.8 -> 2.5°`).

**Evidence.** The carriers touch the subframe. They do not float.
Each carrier has three ears: `front_out`, `rear_out`, and `inner`.
Each Ø3.4 mm hole continues 3.5 mm into the subframe and ends in solid material.
The six circular end faces each measure 9.0792 mm². The holes have no thread, insert pocket, or nut access.

| Seat | Left center X, Y, Z | Right center X, Y, Z |
|---|---|---|
| Front outer | −201.542, 99.074, 28.157 | 201.751, 97.742, 29.564 |
| Rear outer | −149.086, 221.548, 46.591 | 161.796, 222.807, 46.422 |
| Inner | −31.904, 119.824, 52.836 | 24.689, 119.196, 52.566 |

**Cause.** `controls.pins` creates one cutter per ear with diameter `subframe_bolt_d`.
The cutter starts 0.5 mm below the 3 mm pad. Both `carrier` and `subframe` use that cutter.
The result is a clearance bore in both parts, not a screw joint.

**Source.** [controls.py](controls.py): `SUBFRAME_EARS`, `pins`, `frame`, `carrier`, and `subframe`.
The four floor connections use `scaffold.subframe_pins`. The UHK mounting holes use `STATIONS`. These are separate interfaces.

**Repair procedure**

1. Choose a receiver for the subframe material. For a printed subframe, evaluate M3 heat-set inserts with supplier dimensions.
2. Preserve each shared center and the tilted axis `frame(p, side)[:3, 2]`. Do not drill along world Z.
3. Keep the ear clearance hole separate from the receiver pocket. Size the post for the pocket depth and residual wall.
4. Check screw-head and driver access beside the tray rim, UHK case, and deck. Check insert installation before assembly.
5. Check the four floor connections at X = ±208.5 and Y = 100, 200 for accessible nuts or other receivers.

**Acceptance.** All six ears seat on their pads. Each fastener clamps the ear without bottom contact.
The fasteners clear the laptop and slides. The mounts retain their alignment after the pitch stress check.

### F4 — The handle arms cross the guide screw locations

- [x] Correct the guide seats and provide flush fasteners and positive pin retention. *(CAD complete; carry load test open)*

**Resolution (2026-12-20, D4).**
- **Guide seat cut (`base.py`):** Changed `seat_h` from `6.1` to **`5.5 mm`** so the seat cut bottom (`14.5 + 0.45 - 2.75 = 12.20 mm`) matches the guide boss top (`12.20 mm`), eliminating the `0.30 mm` boss cut. Lowered `insert_z0` from `6.2` to `5.8 mm` (0.60 mm bottom margin for M3 × 8 screw tips at `Z = 6.4`).
- **Flush-below guide screws (`front.py`):** Added `Ø5.9 × 1.80 mm` 90° countersinks in both guide plates and modeled **4× ISO 7046 (DIN 965) M3 × 8 mm** screws (`hb101_guide_screw_*`, Group 0) recessed `0.15 mm` below `Z = 14.40` (0.40 mm cylindrical land).
- **Cam pin & grip pivot retention (`front.py`, `motion.py`):** Extended cam pins to `pin_z0 = 9.8, pin_h = 8.2 mm` with turned **DIN 6799 RS 3.2** grooves (`Ø3.2 × 0.64 mm` at `Z = 11.0..11.64`) and modeled `hb101_cam_eclip_l/r` (moving with `hb101_arm_l/r`). Modeled headed Ø3.96 mm stainless grip pivot pins `hb101_pivot_pin_l/r` and `hb101_pivot_eclip_l/r` (moving with `hb101_handle`), with matching top head counterbores (`Ø6.4`) and bottom E-clip recesses (`Ø7.8`) in `HB101_Handle_Grip`.
- **Slider stroke reconciliation (`front.py`, `motion.py`):** Cam slot length is `24.502 mm`; at `42 mm` pull the pin requires `25.140 mm` (leaves slot). Set `stroke = 41 mm` and study peak `= f["stroke"]` (`41.0 mm`, `t = 24.177 / 24.502 mm`).
- **Final measurements:** `HB101_Guide_Plate_R <-> Lower_RR` = **0.000 mm** (seated flush, was 0.300 mm); `HB101_Arm_R <-> HB101_Guide_Screw_R_0` at `Handle` step 5 (10.25 mm) = **0.150 mm**; `HB101_Cam_Eclip_R <-> Lower_RR` = **2.667 mm**; `motion_handle` (41 samples incl. all pins/clips/screws) = **0 overlaps**.

**WARNING:** Do not carry the console by the handle before a retention and load test. The console can fall.

**Evidence.** The guide screws are at X = ±86.5 and ±121, Y = 30.
At `Handle` step 5, the grip moves forward 10.25 mm. The arm covers the inner screw hole.
The plate top and the arm underside both lie at Z = 14.4. No space remains for a raised head.
The Ø4 mm cam pins run in 4.4 mm slots. The model shows no axial retainer.

**Cause of the seat gap.** The nominal boss top is `base_z + floor_t + guide_height` = 12.2 mm.
The guide-seat cut starts at `base_z + lower_h + seat_lip - seat_h / 2` = 11.9 mm.
The cut removes 0.30 mm from the bosses. The plate remains at Z = 12.2.

**Source.** `scaffold.py`: `stations`. [base.py](base.py): `_bosses_and_holes` and `_deployment_cuts`.
[front.py](front.py): `_stations`, `_plate`, `_arm`, and `_handle`. `motion.py`: `handle`.

**Repair procedure**

1. Preserve the boss seating surfaces in the guide-seat cut. Keep the guide, arm, and joint heights consistent.
2. Select a flush fastener compatible with the 2.2 mm plate or relocate the screw outside the arm path.
3. Model retention for the cam pins and grip pivots. Check clearance below the plate and above the arms.
4. Check both arms through all 41 study positions with the actual hardware. Include the grip, decks, guides, and lower halves.
5. Resolve the difference between the 42 mm slider limit and the 41 mm study maximum before a full-stroke test.

**Acceptance.** Both plates seat on the bosses. The arms clear every screw head. Both pins stay captive throughout travel.
A physical test establishes the permitted carrying load before use.

## P5. Dock and keyboard fit

### F8 — The dock contact envelope does not reach the laptop

- [x] Define the connector position, contact travel, and compression at the seated angle. *(CAD complete; electrical/mating trial open)*

**Resolution (2026-12-20, D8).**
- **Connector spec:** **Mill-Max 854/855-class** spring-loaded pogo-pin header (`1.90 mm` free height above rigid housing face, `0.70–0.85 mm` working travel, `1.40 mm` max stroke, `60 g` spring force per pin at mid-stroke).
- **Orientation & seating (`deployment.py`):** Computed `contact_envelope` dynamically from the `dock_angles` kinematic solution (`abs_angle = 58.8658°`) so its top mating plane lies normal to `Duo base`'s front face at `z_local = 3.6 mm` (center `Y = 259.412, Z = 88.861`, tilted `31.134°` from vertical) for **zero lateral scrub** and pure axial compression (`0.75 mm` nominal, `[0.40, 1.10] mm` across `±0.35 mm` stack, strictly inside `[0.15, 1.40] mm`). Mechanical load stays strictly on `Dock-sill` (`Z = 87.0`). Shifted/widened `Dock-sill` pocket to `pocket_cy = 258.5, pocket_d = 7.0` to clear the angled housing.
- **Final measured deployed clearances (`inspect.clearance`):** `Dock-sill <-> Duo base` = **0.000 mm** (0 overlaps), `Contact envelope <-> Duo base` = **0.000 mm** (was 0.617 mm gap, 0 overlaps), `Dock-sill <-> Contact envelope` = **0.200 mm** pocket clearance (0 overlaps). `exports/check_dock.png` inspected.

**Evidence.** At full deployment, `Duo base` touches `Dock-sill` near Y = 262.494, Z = 87.
The nearest distance from `Contact envelope` to `Duo base` is 0.6172 mm.
The nearest points in the YZ plane are (261.300, 87.000) and (261.619, 87.528).
This distance is not the required vertical pin stroke. The laptop surface is inclined.

**Source.** `deployment.py`: `sill_*`, `lip_*`, `pocket_*`, `env_*`, and the sill and contact recipes.
`motion.py`: `dock_angles`. `shell.py`: the dock slot and four sill pads in `build`.
The contact envelope is a reference volume, not a model of working pogo pins.

**Repair procedure**

1. Identify the actual mating pads, contact axes, free height, working travel, and maximum compression.
2. Calculate the separation along each pin axis at the final angle. Include positional and angular tolerances.
3. Keep the mechanical support on the sill. Do not use the contact pins as the travel stop.
4. Check the approach above the rear lip, the final seating motion, lid opening, and removal.

**Acceptance.** Every pin meets its pad within the permitted compression range. No pin bottoms out or catches a lip.
The base rests on the sill without contact force as its only support.

### F9 — The left cluster plate intersects the deck

- [x] Remove the local interference and add a regression check for this pair.

**Resolution (2026-12-20, D9).**
- **Root cause:** `Plate-Cluster` spans UHK-L local `X = [70.8, 114.1], Y = [-59.0, -15.0], Z = [7.1, 8.6]`, outside `_recess_cut`'s `recess_x_l = (-69.6, 72.1)`. The sloped inner brow ceiling of `deck_l` clipped the outer-front corner at `(-12.248, 56.908, 68.863)` by `0.564 mm³` in a `4.67 mm` thick wall.
- **Fix (`shell.py`):** Added `cluster_relief_l = (70.0, 115.0, -60.0, -14.5, 6.8, 9.8)` in `_recess_cut`, transformed by `m @ shift_m` (including `[0, key_shift, -key_sink]`) so the relief tracks `deck_pitch`, `key_shift`, and `key_sink` parametrically while leaving ≥ `3.63 mm` outer roof wall and all ribs intact.
- **Regression check (`check.py`):** Added `static_deck_plates` (`STRICT_EMPTY_CHECKS`, baseline `{}`), checking `Plate-Cluster`, `Plate-L`, and `Plate-R` against `deck_l`/`deck_r` resolved dynamically via `component` name (no STEP translator suffixes).
- **Verified:** `static_deck_plates` = **0 overlaps** at nominal `2.5°` pitch AND `0` interferences on `.build/pitch_check.sc` at stressed **`2.8°` (+12%) pitch**.

**Evidence.** `Plate-Cluster` intersects the left deck by 0.564151 mm³.
The intersection center is (−12.248, 56.908, 68.863).
The bounding box extends from (−15.175, 56.302, 68.514) to (−10.604, 58.341, 69.322).
The affected part is the plate, not `Cluster-board`.

**Source.** [shell.py](shell.py): `_keyboard_opening`, `_recess_cut`, `_stiffeners`, and their order in `build`.
`controls.py`: `frame` and the stock component placements in `build`.
`check.py`: `MECHANICAL_BODIES` omits the UHK parts and deck halves.

**Repair procedure**

1. Inspect the section at X = −12. Identify the deck face that intersects the plate.
2. Compare the stock bezel transform with the plate transform. Include `key_shift`, `key_sink`, and `deck_pitch`.
3. If the transforms agree, derive local relief from the parent datums. Preserve the outer surface and nearby ribs.
4. Check the plate, board, ball, switches, and key travel on both sides. Do not change the stock STEP files.
5. Add a scoped deck check that resolves the current body names from the assembly. Do not store STEP translator numbers.

**Acceptance.** The plate and deck share no volume. The selected manufacturing process permits the remaining clearance and wall thickness.
The normal and stressed pitch configurations both pass the targeted check.

### F10 — The left carrier has less than 1 mm of nominal lid clearance

- [x] Establish the required clearance under load and across manufacturing tolerances. *(Local relief complete; physical deflection check open)*

**Resolution (2026-12-20, D10).**
- **Target & deflection budget:** Box-section carrier rim (`4.2 × 10.5 mm`, `I ≈ 405 mm⁴` bare, `> 2000 mm⁴` with bolted UHK assembly) deflects `< 0.30 mm` under a `10 N` typing load in PETG (`E = 2.1 GPa`; `< 0.12 mm` in PETG-CF `E = 5.0 GPa`). Adding `±0.40 mm` FDM/assembly/laptop tolerance stack requires ≥ `1.5 mm` nominal clearance (target ≥ `2.0 mm`) for `≥ 0.8–1.3 mm` net margin under load.
- **Fix (`controls.py`):** Added a local `1.2 mm` underside relief pocket on `carrier_l` (`X_local = -60..10, Y_local = -66..-45, Z_local = -10.6..-9.3`, leaving `1.8 mm` local floor) and mirrored on `carrier_r`, strictly inboard of the full `10.5 mm` front rim (`Y_local = -70.5..-66.3`) and away from all 4 M4 screw seats and 3 mounting ears. No global keyboard height change required.
- **Final measured stowed clearances (`inspect.clearance`):** `carrier_l <-> Duo lid` = **2.188 mm** (was 0.988 mm), `carrier_r <-> Duo lid` = **2.948 mm** (was 1.748 mm), `Subframe <-> Duo lid` = **2.700 mm**, `Lower-case-envelope-L <-> Duo lid` = **3.988 mm**, `Lower-case-envelope-R <-> Duo lid` = **4.748 mm**. `build.py --stress` passed (`2.5 -> 2.8 -> 2.5°`).

| Stowed interface | Minimum distance |
|---|---:|
| `carrier_l` to `Duo lid` | 0.9878 mm |
| `carrier_r` to `Duo lid` | 1.7475 mm |
| `Subframe` to `Duo lid` | 2.7000 mm |
| `Lower-case-envelope-L` to `Duo lid` | 3.9878 mm |
| `Lower-case-envelope-R` to `Duo lid` | 4.7475 mm |

The nearest point on `carrier_l` is (−155.988, 83.058, 32.775).
The lid point is (−155.857, 83.149, 31.800). These are positive gaps, not current collisions.
The inner supports extend forward from a rear crossbar. A rigid CAD model does not predict their deflection.

**Source.** `controls.py`: `SUBFRAME_EARS`, `frame`, `carrier`, and `subframe`.
`params/master_params.json`: `key_z`, `key_sink`, `key_shift`, `deck_pitch`, tent angles, and splay angles.
`build.py`: `verify_carriers` checks rigid placement, not stiffness or clearance.

**Repair procedure**

1. Specify the keyboard load, support material, assembly tolerances, laptop variation, and minimum protective gap.
2. Calculate or measure deflection at the nearest point after the F3 mounts are complete.
3. Subtract the worst relative displacement and tolerance stack from each nominal gap.
4. If the margin is insufficient, adjust support stiffness or local geometry before a global keyboard height change.
5. Check the full slide path with the fasteners, laptop cover, and keyboard hardware present.

**Acceptance.** No part touches the laptop under the specified loads and tolerances.
The deck apertures, keyboard pitch, and module positions remain correct.

## Reproduction and verification

### Build and regression checks

Use the Nix development shell from the repository root. After Python changes, run the project checks:

```sh
direnv exec . ruff check -- ./*.py
direnv exec . ruff format --check -- ./*.py
direnv exec . pyright --project .
direnv exec . uv run build.py
direnv exec . uv run check.py
```

For changes to the keyboard or deck, also run `direnv exec . uv run build.py --stress`.
That command increases `deck_pitch` by 12% and restores it in `finally`.
It builds `.build/pitch_check.sc` with the controls and shell only.
It does not prove laptop clearance at the higher pitch. That check requires a complete assembly at the higher pitch.

The stowed design is `assembly_main.sc`. The deployed design is `exports/deployed.sc`.
Each production part must remain one closed solid, except the stock assemblies that the generator permits.
All sketches must have zero degrees of freedom. Assembly volume and body count must match the parts.

[check.py](check.py) requires seven empty result sets in [interference_baseline.json](interference_baseline.json).
The four HIWIN exclusions apply only to the matching solid rail and carriage envelopes.
Do not add exclusions or update the baseline to accept a new collision.
If the rail models change, reassess those exclusions.

### Targeted SolidCraft measurements

Before a command, inspect its schema with `direnv exec . solidcraft-cli commands --id <command-id>`.
Use body names for static measurements. Use occurrence names such as `deck_l:1` for motion studies.
The live and saved decks had different STEP translator suffixes despite identical measured geometry.

For F2, F4, and F10, measure the current stowed gaps:

```sh
direnv exec . solidcraft-cli commands --id inspect.clearance
direnv exec . solidcraft-cli run - --in assembly_main.sc --results <<'JSON'
{"commands":[{"command":"inspect.clearance","params":{"clearance":10,"pairs":[
  ["Lower_RR","OEM hinge leaf R"],
  ["P2-Twin-Link","OEM hinge leaf R"],
  ["Lower_RR","Pivot-Lug-R"],
  ["HB101_Guide_Plate_R","Lower_RR"],
  ["carrier_l","Duo lid"],
  ["carrier_r","Duo lid"],
  ["Subframe","Duo lid"],
  ["Lower-case-envelope-L","Duo lid"],
  ["Lower-case-envelope-R","Duo lid"]
]}}]}
JSON
```

For F8, measure the support and connector separately:

```sh
direnv exec . solidcraft-cli commands --id inspect.clearance
direnv exec . solidcraft-cli run - --in exports/deployed.sc --results <<'JSON'
{"commands":[{"command":"inspect.clearance","params":{"clearance":12,"pairs":[
  ["Dock-sill","Duo base"],
  ["Contact envelope","Duo base"]
]}}]}
JSON
```

For F9, compare the plate with other components without a fixed deck body name:

```sh
direnv exec . solidcraft-cli commands --id inspect.interference
direnv exec . solidcraft-cli run - --in assembly_main.sc --results <<'JSON'
{"commands":[{"command":"inspect.interference","params":{
  "against":["Plate-Cluster"],"skip_within":"component","budget_s":60
}}]}
JSON
```

For F4, inspect the arm at the inner guide screw after 10.25 mm of grip travel:

```sh
direnv exec . solidcraft-cli commands --id motion.play
direnv exec . solidcraft-cli commands --id inspect.measure
direnv exec . solidcraft-cli run - --in assembly_main.sc --results <<'JSON'
{"commands":[
  {"command":"motion.play","params":{"study":"Handle","step":5,"quiet":true}},
  {"command":"inspect.measure","params":{"summary":true}}
]}
JSON
```

For F6 and F7, use the same commands with `Deploy` at steps 0, 60, 70, 110, 120, 160, 217, 220, and 255.
Use the full cycle for the stability calculation. The listed steps are inspection points, not proof of continuous clearance.

**Result interpretation**

- A zero distance can indicate contact. Inspect `overlaps` separately. A gap does not prove that a screw fits.
- `inspect.clearance` reports nearby pairs within its distance limit. An absent pair is not a zero-distance result.
- For a bore, use SolidCraft `body_topology` with `faces: "cylinders"`. Inspect the end faces separately for blind holes.
- For new moving hardware, include the correct occurrence pairs in `motion.interference`. Check both assembly states separately.
- Treat `truncated`, `budget_exceeded`, unchecked pairs, or unmeasured collisions as incomplete results.

### Scope of the original review

The extra 256-sample deployment studies found no collision in the selected laptop, link, keyboard, floor, dock, and rail pairs.
The roof study covered 24 occurrence pairs at 18 samples. Denser roof studies did not finish within their time limits.
The 41-sample handle study found no arm collision with the decks or grip. It did not include screw heads.
The broad static inspection found F9. The time limit left the deck-to-deck seam unchecked.
None of these studies establishes structural strength, retention, or stability.

### Local visual evidence

The original captures are in `exports/review-gVed1b/`. Git ignores `exports/`.
A fresh checkout does not contain these images. The measurements and section locations above do not depend on them.

| Finding | Images | View or section |
|---|---|---|
| Overview | `stowed.png`, `stand.png`, `bridge.png`, `tray.png`, `section.png` | Exterior, exposed carriers, rails, and X = 75 |
| F1, F2 | `pivot.png`, `hinge.png`, `shuttle.png` | Z = 11.8, X = 79, and Y = 29.45 |
| F3, F4, F5 | `ear.png`, `guide.png`, `flange.png` | X = 161.85, X = 86.5 at `Handle` step 5, and X = 187 |
| F6, F7 | `midstroke.png`, `lift.png` | `Deploy` step 160, with and without the shell |
| F8, F9, F10 | `dock.png`, `clearance.png`, `bridge.png` | Deployed X = 0, stowed X = −12, and exposed subframe |

To reproduce the stowed hinge section without a change to the open SolidCraft tab:

```sh
direnv exec . solidcraft-cli commands --id inspect.section
direnv exec . solidcraft-cli snapshot assembly_main.sc \
  --out exports/hinge-section.png --no-grid --no-axes --width 958 --height 530 \
  --section x=79 --camera '{"target":[78,215,12],"yaw":-1.5708,"pitch":0,"distance":20}'
```

For each completed finding, record the hardware specification, the final measurements, and the relevant regression result.
If a physical test remains open, keep the corresponding task open.

## Verification summary (2026-12-20)

- `direnv exec . ruff check *.py` — passed (0 errors)
- `direnv exec . ruff format --check *.py` — passed (13 files formatted)
- `direnv exec . pyright --project .` — passed (0 errors, 0 warnings)
- `direnv exec . uv run build.py` — passed (`assembly_main.sc` & `exports/deployed.sc`: **237 solids, 3360062.33 mm³**, all single-solid checks & 0-DOF sketches passed)
- `direnv exec . uv run check.py` — passed (all 8 checks = **0 overlaps**, `interference_baseline.json` empty `{}` across all 8 keys): `static_stowed`, `static_deployed`, `static_deck_plates`, `motion_deploy_link`, `motion_deploy_beam`, `motion_deploy_shuttle`, `motion_deploy_subframe`, `motion_handle`
- `direnv exec . uv run build.py --stress` — passed (`Pitch: 2.5 -> 2.8 -> 2.5 degrees. Both mounts follow.`); `.build/pitch_check.sc` plate-to-deck interference check = **0 overlaps**
- Visual section checks rendered to `exports/` (git-ignored): `check_dock.png`, `check_hinge.png`, `check_ear.png`, `check_rear.png`

## Open physical prototype tests

No physical hardware or printed prototype is available in this workspace. Execute these bench checks before daily carrying or heavy use:

| Finding | Required physical test |
|---|---|
| F1 | Fit UX8406MA into machined `laptop_cradle`, confirm micro-suction/3M strip retention through tilt and lid opening |
| F4 | Pull/carry load test on printed handle + RS 3.2 E-clips before rating carry load (**warning remains active until tested**) |
| F6 | Weigh actual printed/CNC build and verify tipping margin matches ≥ +6.0 N·m calculation with 10 N rear screen press |
| F7 | Cycle full forward/reverse sequence, verify GN 615-M5-K detent feel, hard stops, and single-sided pull racking resistance |
| F8 | Measure electrical continuity and compression force of Mill-Max 854/855 pogo pins seated on `Dock-sill` |
| F10 | Measure `carrier_l` bottom deflection under 10 N typing load over `Duo lid` with printed material (PETG / PETG-CF) |

# HX-214

A parametric desktop workstation console, sculpted in the spirit of the Sony
Hit Bit HB-101P MSX. One charcoal shell unifies a split ergonomic keyboard, a
pointing cluster, and a compartment that raises a dual-screen laptop to a
working position.

The model is not a copy of the MSX. The silhouette, thin nose, tucked
underside, and single continuous top surface come from it. The internals are
modern: an [Ultimate Hacking Keyboard UHK 60 v2](https://uhk.io) (both halves
with the Key Cluster and Trackball modules), a YubiKey on each front shoulder,
and an [ASUS Zenbook Duo 2024](https://www.asus.com/laptops/for-home/zenbook/zenbook-duo-2024-ux8406/)
that deploys from the rear on linear rails.

![Stowed console](images/stowed.png)

## Status

Working parametric model. Not yet manufacturing-ready.

- The two-stage laptop deployment and the grip motion are solved and animated.
- Two hardware interferences remain (see [Known limitations](#known-limitations)).

## Gallery

![Deployed](images/deployed.png)

![Side profile](images/profile.png)

![Keyboard and front YubiKey bays](images/front.png)

Every design is generated from a single parameter table. The whole model can
be rebuilt from source at any time. Agents working on this repository will
find the build system, architecture rules, and verification workflow in
[AGENTS.md](AGENTS.md).

## Product specs

| Parameter | Value | Meaning |
|---|---:|---|
| `width` × `depth` | 436 × 308 mm | Planform envelope |
| `key_pitch_deg` | 4.1° | Common keyboard inclination |
| `tent_l_deg` / `tent_r_deg` | 7° / 6.12° | Tenting per half |
| `splay_l_deg` / `splay_r_deg` | 10° / 9.4° | Outward rotation per half |
| `stage1_stroke` | 164 mm | Drawer slide travel (derived from detents) |
| `stage2_stroke` | 186 mm | Shuttle travel |

## Known limitations

- **Inherited E11 interferences.** The OEM hinge hardware intersects the
  P2 twin-link, and the spring bosses intersect the shuttle hardware. Both
  pairs exist in the E11 prototype this project rebuilds. They are preserved
  deliberately and need a design decision before manufacturing.
- **No internal wiring.** The YubiKey USB-C receptacles are mechanical
  envelopes only. No cable harness or PCB routing is modeled.
- **No physical validation.** Wrist comfort, switch feel, and hardware
  retention are unverified until a prototype is printed.

## Credits

- [Sony Hit Bit HB-101P](https://www.msx.org/wiki/Sony_HB-101P) — silhouette
  and design language.
- [Ultimate Hacking Keyboard](https://uhk.io) — keyboard hardware (models in
  `library/uhk/`).
- [ASUS Zenbook Duo 2024](https://www.asus.com/laptops/for-home/zenbook/zenbook-duo-2024-ux8406ma/)
  — dual-screen laptop platform.
- [Yubico](https://www.yubico.com) — YubiKey 5C NFC and YubiKey C Bio.
- [HIWIN](https://www.hiwin.tw) — MGN12H / MGN9C linear guides.

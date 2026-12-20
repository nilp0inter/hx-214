# AGENTS.md — Working on the HX-214 CAD project

Parametric CAD project for the HX-214 workstation console. SolidCraft designs
(`.sc`) plus Python generators. The rebuild is deterministic: every design is
regenerated from `params/master_params.json`.

Read `README.md` first for the architecture overview. This file covers the
working rules.

## Product requirements

Before changing the design, read [REQUIREMENTS.md](REQUIREMENTS.md) and
[DECISIONS.md](DECISIONS.md). Identify the affected requirement and decision
IDs. Compare the proposed change with their acceptance checks, not just the
current CAD. A missing detail in a stock model is not a missing product part.

- Preserve accepted interfaces during cost, weight and manufacturing changes.
  In particular, keep the Duo factory kickstand hinges. Do not add a tray.
- If a change conflicts with a requirement or reopens a rejected alternative,
  stop before editing. Explain the conflict by ID and obtain explicit approval.
- Record approved changes in both documents. Keep existing IDs and link any
  superseded decision to its replacement. Never weaken a check to fit the CAD.
- Report the affected IDs, checks performed and outstanding physical tests.
  A collision-free model does not prove fit, strength or electrical function.

## Environment

- Nix devshell only. Run commands with `direnv exec . <cmd>` (or enter the
  shell with `direnv allow` once). Never install tools globally.
- Python: 3.14, managed by `uv`. Lockfile is committed. After changing
  `pyproject.toml`, run `uv lock && uv sync --locked`.
- Lint and type-check after every Python edit:

  ```sh
  direnv exec . ruff check *.py && direnv exec . ruff format --check *.py
  direnv exec . pyright --project .
  ```

- CAD CLI: `solidcraft-cli`. It is a native binary, not Python. Use
  `solidcraft-cli commands --id <id>` to print any command's parameter schema
  before calling it. Guessing parameter names fails.

## Architecture rules (strict)

1. **Downward only.** Parameters flow `master_params.json` → master scaffold →
   subsystem scaffold → part → assembly. Never let a part drive its parent.
2. **No sideways references.** A part reads only its immediate parent
   scaffold. Siblings never reference each other. Shared relationships belong
   in the parent scaffold.
3. **No skip-level references.** A part does not import the master scaffold.
4. **World space.** Every part is modeled in its final position. The assembly
   inserts parts as-is; never move a part in the assembly to fix alignment.
   Fix the parameter or scaffold instead.
5. **Scaffolds hold datums only.** Reference pins, hole patterns, envelopes.
   No production geometry. Each part deletes its scaffold reference bodies at
   the end of its recipe (`Retire reference geometry`).
6. **Library is immutable.** Files under `library/` are stock hardware or
   fixed references. Never edit, re-export, or re-frame them. If a placement
   changes, change the transform, not the file.

## Where things live

| Path | Rule |
|---|---|
| `params/master_params.json` | All shared values. A value used by 2+ subsystems goes here, prefixed by the consumer (`controls.`, `base.` …) in expressions. |
| `scaffolds/*.sc` | Generated. Never hand-edit. |
| `parts/*.sc` | Generated. Never hand-edit. |
| `assembly_main.sc` | Generated. Never hand-edit. |
| `exports/` | Generated STEP and PNG. Git-ignored. |
| `.build/` | Intermediates and stress-test artifacts. Git-ignored. |
| `*.py` | Hand-edited CAD generators and verification tools. |
| `REQUIREMENTS.md`, `DECISIONS.md` | Product constraints and the reasons for accepted designs. |

Generated files carry no manual changes. Editing one by hand is lost on the
next rebuild.

## Repository layout

```text
├── params/
│   └── master_params.json   # Single source of truth
├── library/                 # Immutable off-the-shelf hardware
│   ├── uhk/                 # UHK 60 v2 modules (STEP + fixed frames)
│   ├── keys/                # YubiKey devices (STEP)
│   ├── duo_base.sc          # Zenbook Duo base, parametric shell
│   └── duo_lid.sc           # Zenbook Duo lid, parametric shell
├── scaffolds/
│   ├── 00_scaffold_master.sc
│   └── 01_scaffold_*.sc     # One per subsystem
├── parts/                   # One .sc per production part
├── assembly_main.sc         # Stowed assembly, with native joints
├── exports/                 # STEP + PNG output (git-ignored)
└── *.py                     # Generators and orchestrator
```

| Python module | Generates |
|---|---|
| `shell.py` | Curved roof decks (`shell_surfdata.py` holds the surface data) |
| `base.py` | Lower base halves |
| `front.py` | Handle, guide plates, arms |
| `deployment.py` | Rails, carriage, pull beam, twin link, dock sill |
| `controls.py` | UHK carriers |
| `hardware.py` | Fixed laptop and YubiKey placements |
| `scaffold.py` | Master and subsystem scaffolds |
| `build.py` | Orchestrator: rebuilds everything in dependency order |

## Rebuild and verify

Requirements: [Nix](https://nixos.org) with flakes enabled. Everything else is
in the devshell.

```sh
direnv allow            # or: nix develop
uv sync
uv run build.py         # rebuild every design from parameters
```

The build regenerates all scaffolds, parts, and both assembly states
(`assembly_main.sc` stowed, `exports/deployed.sc` deployed). It verifies:
sketches solve with 0 degrees of freedom, every part is one closed solid, the
assembly volume equals the sum of its parts, and ruff/pyright pass.

`--stress` raises the keyboard pitch by 12%, rebuilds the affected designs,
verifies that every carrier keeps a rigid placement, then restores the value.

The build fails fast. Treat any failure as a contract violation, not a flake:

- `expected a single solid` — a part produced detached geometry or leftover
  tool bodies. Fix the recipe.
- `scaffold present in production geometry` — a part forgot to retire its
  reference bodies, or a body name collides with a scaffold pin.
- `open or empty body` — a boolean produced a shell or zero volume. Fix the
  recipe.
- `<sketch>: dof != 0` or `failing` — a sketch is under-constrained. Fix the
  sketch.
- `Assembly differs from parts` — body count or volume mismatch between a
  part and the assembly. A link was dropped or double-inserted.

Never suppress a check to make a build pass. Fix the cause.

## Adding or changing a part

1. Decide which subsystem scaffold owns the new geometry. If two subsystems
   need the same dimension, promote it to `master_params.json` first.
2. Write the recipe in the owning module (`shell.py`, `base.py`, `front.py`,
   `deployment.py`, `controls.py`, `hardware.py`). Return
   `{"part_stem": [commands...]}` or `{"part_stem": Path}` for a STEP the
   kernel must import with `link=False` (consumable tooling).
3. Shared pins: emit matching reference bodies in the parent scaffold and cut
   through them (`solid.combine` with `keep_tools=True`). Never re-derive a
   hole position that a scaffold pin already defines.
4. Native where possible, Python (OCP) only for shapes SolidCraft cannot
   express (lofts over curved faces). Generated STEP files go to `.build/`
   and are never committed or linked.
5. Run `uv run build.py`. Watch for the new part's line; it must report
   exactly 1 solid.

## Naming conventions

- Part stems: `snake_case`, singular (`pull_beam`, `oem_leaf_l`). Mirrored
  parts get `_l` / `_r` suffixes.
- Body names inside a recipe: `PascalCase` matching the stem when single-body
  (`Lower_RL` is the historical exception; keep it).
- Parameters: `snake_case`. Expressions use the owning module's prefix:
  `base.wall`, `front.cam_slot_w`. Master values are referenced as
  `master.<name>`. The orchestrator rewrites dotted prefixes to underscores
  (SolidCraft rejects dots in imported parameter names); do not bypass it.
- Angles end in `_deg` in `master_params.json` and import as degrees.

## Interference and motion checks

- The two native studies are `Handle` (grip cycle) and `Deploy` (full
  deployment). Run interference checks against `assembly_main.sc`:

  ```sh
  printf '%s' '{"commands":[{"command":"motion.interference","params":{"study":"Deploy","occurrences":["pull_beam:1"],"against":["duo_base:1","duo_lid:1"],"samples":100,"budget_s":10}}]}' \
    | solidcraft-cli run - --in assembly_main.sc --results
  ```

- Known, accepted interference pairs are listed in README "Known
  limitations". Do not add new ones silently, and do not "fix" the accepted
  ones without an explicit design decision from the user.

## Git

- Conventional Commits, lowercase, imperative: `feat(shell): ...`,
  `fix(deployment): ...`.
- Never commit `exports/`, `.build/`, `.venv/`, or `.direnv/`.
- Never commit a design with timeline errors or open bodies. The build
  already refuses; do not bypass it.
- The upstream reference project (E09–E13 iterations) lives outside this
  repository and is history, not a dependency. Do not import from it.

## When something cannot be expressed natively

Write a Python generator (`*.py`, OCP/OpenCascade) that takes the parameter
dict and returns STEP paths or SolidCraft command lists. Keep every dimension
traceable to a parameter: no magic numbers in geometry code. Constants that
describe stock hardware (catalog dimensions, fixed frames) may be literals in
`library/`-adjacent modules (`hardware.py`, `shell_surfdata.py`); document
where each number comes from.

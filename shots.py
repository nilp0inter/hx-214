"""Render the repository gallery shots into images/ from built assemblies."""

import argparse
import json
import subprocess
from pathlib import Path

from solidcraft import OUT, ROOT

WIDTH = 1200
HEIGHT = 800

SHOTS: dict[str, tuple[Path, str | dict[str, object]]] = {
    "stowed.png": (ROOT / "assembly_main.sc", "iso"),
    "deployed.png": (OUT / "deployed.sc", "iso"),
    "profile.png": (
        ROOT / "assembly_main.sc",
        {"target": [0, 154, 42], "yaw": -1.52, "pitch": 0.09, "distance": 335},
    ),
    "front.png": (
        ROOT / "assembly_main.sc",
        {"target": [0, 100, 42], "yaw": 0.0, "pitch": 0.05, "distance": 355},
    ),
    "keyboard.png": (
        ROOT / "assembly_main.sc",
        {"target": [0, 115, 48], "yaw": -0.42, "pitch": 0.50, "distance": 300},
    ),
}


def render(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for filename, (design, view) in SHOTS.items():
        if not design.exists():
            raise FileNotFoundError(
                f"Missing {design}. Run `uv run build.py` before rendering shots."
            )
        target = out_dir / filename
        args = [
            "solidcraft-cli",
            "snapshot",
            str(design),
            "--out",
            str(target),
            "--no-grid",
            "--no-axes",
            "--width",
            str(WIDTH),
            "--height",
            str(HEIGHT),
        ]
        if isinstance(view, str):
            args.extend(["--view", view])
        else:
            args.extend(["--camera", json.dumps(view)])
        subprocess.run(args, check=True, cwd=ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "images",
        help="Destination directory for rendered PNGs (default: images/)",
    )
    args = parser.parse_args()
    render(args.out_dir)


if __name__ == "__main__":
    main()

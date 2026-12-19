"""One headless SolidCraft document per build transaction. Never borrow a GUI tab."""

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "exports"


def cmd(op, **params):
    return {"command": op, "params": params}


def link(path, **placement):
    return cmd("component.insert_design", path=str(path), name=path.stem, **placement)


def table(prefix, values):
    entries = []
    for key, value in values.items():
        if type(value) not in (int, float):
            continue
        unit = (
            "deg" if key.endswith(("_angle", "_deg")) or key == "deck_pitch" else "mm"
        )
        entries.append(
            {"name": f"{prefix}_{key}", "expression": f"{value} {unit}", "unit": unit}
        )
    return cmd("parameters.import", text=json.dumps(entries))


def finish_imports(commands, results):
    # The STEP reader assigns kernel product names. Rename the actual bodies,
    # not indices in the document (which also includes the scaffold).
    modifiers = {
        "Keys-L": {1, 14, 15, 16, 18, 20, 28, 30},
        "Keys-R": {1, 7, 8, 9, 11, 12, 29, 30},
    }
    colors = {
        "Ball": "#eb6326",
        "Point-stick": "#eb6326",
        "Thumb": "#888a8c",
        "Cluster-caps": "#888a8c",
        "Point-keys": "#888a8c",
        "Touch": "#c4b99f",
        "Bio-ring": "#c4b99f",
        "Fingerprint": "#1b1d22",
        "USB-board": "#205342",
        "Socket": "#707780",
        "M3x10": "#545860",
        "Insert-M3": "#b89347",
        "Plug": "#a5abb1",
    }
    ops = []
    groups = {}
    for step, result in zip(commands, results, strict=True):
        if step["command"] != "file.insert_step" or not step["params"].get(
            "link", True
        ):
            continue
        name = step["params"]["name"]
        bodies = result["created_bodies"]
        ops.append(cmd("body.rename", bodies=bodies, name=name))
        for i in range(1, len(bodies) + 1):
            if name in modifiers:
                color = "#888a8c" if i in modifiers[name] else "#d7d4cb"
            else:
                role = name.removesuffix("-L").removesuffix("-R")
                color = colors.get(role, "#14161a")
            groups.setdefault(color, []).append(name if i == 1 else f"{name} ({i})")
    return ops + [
        cmd("appearance.assign", bodies=names, color=c) for c, names in groups.items()
    ]


def batch(path, commands, *, export=False, source=None, screenshot=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    args = [
        "solidcraft-cli",
        "mcp",
        "--headless",
        "--structured",
        "--compact",
        "--allow-path",
        str(ROOT),
    ]
    if source:
        args.extend(["--in", str(source)])
    with subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=ROOT,
    ) as process:
        stdin, stdout, stderr = process.stdin, process.stdout, process.stderr
        assert stdin and stdout and stderr

        def rpc(method, params, number=None):
            payload = {"jsonrpc": "2.0", "method": method, "params": params}
            if number is not None:
                payload["id"] = number
            print(json.dumps(payload), file=stdin, flush=True)
            if number is None:
                return
            for line in stdout:
                reply = json.loads(line)
                if "error" in reply:
                    raise RuntimeError(reply["error"])
                if reply.get("id") == number:
                    return reply["result"]
            raise RuntimeError(stderr.read())

        def call(name, **kwargs):
            result = rpc("tools/call", {"name": name, "arguments": kwargs}, 2)
            assert result is not None
            if result.get("isError"):
                raise RuntimeError(
                    f"{path.name}: {result['content'][0]['text'][:1200]}"
                )
            return result["structuredContent"]["result"]

        rpc(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "hx-214", "version": "0.1.0"},
            },
            1,
        )
        rpc("notifications/initialized", {})
        # SolidCraft 0.59 rejects dots in imported parameter names.
        text = re.sub(
            r"(?<![/\w])(master|base|controls|deployment|front|shell)\.(?!sc\b|step\b)(?=[a-z_])",
            r"\1_",
            json.dumps(commands),
        )
        result = call("batch", commands=json.loads(text), rollback=True, verbose=False)
        if not result.get("ok") or any(
            r.get("failed") or r.get("errors") or r.get("conflicts") or r.get("held")
            for r in result["results"]
        ):
            raise RuntimeError(f"{path}: {str(result)[-1000:]}")
        finish = finish_imports(commands, result["results"])
        doc = call("inspect_design", measure=False)
        for sketch in doc["sketches"]:
            info = call(
                "call_command", id="sketch.solve", params={"sketch": sketch["name"]}
            )
            if info["dof"] != 0 or info["failing"]:
                raise ValueError(f"{path.name}: {sketch['name']}: {info}")
        if path.parent.name == "parts" and not finish:
            bodies = [b["name"] for b in doc["bodies"]]
            if path.stem.startswith(("lower_r", "deck_", "hb101_handle", "shell_")):
                finish.append(cmd("appearance.assign", bodies=bodies, color="#252830"))
            elif path.stem.startswith("carrier_"):
                finish.append(cmd("appearance.assign", bodies=bodies, color="#14161a"))
        if finish:
            call("batch", commands=finish, rollback=True, verbose=False)
        errors = [f for f in doc["timeline"] if f["error"]]
        if errors:
            raise RuntimeError(errors)
        report = call("measure")
        if (
            path.parent.name == "parts"
            and not path.stem.startswith(("uhk_", "yubikey_"))
            and report["body_count"] != 1
        ):
            raise ValueError(f"{path.name}: expected a single solid")
        if not report["bodies"] or any(
            not b["closed"] or b["volume_mm3"] <= 0 for b in report["bodies"]
        ):
            raise ValueError(f"{path}: open or empty body")
        call(
            "call_command",
            id="file.save",
            params={"path": str(path), "overwrite": True},
        )
        if export:
            call(
                "call_command",
                id="file.export",
                params={"path": str(OUT / (path.stem + ".step")), "overwrite": True},
            )
        stdin.close()
    if screenshot:
        subprocess.run(
            [
                "solidcraft-cli",
                "snapshot",
                str(path),
                "--out",
                str(OUT / (path.stem + ".png")),
                "--no-grid",
                "--no-axes",
                "--width",
                "900",
                "--height",
                "600",
                "--view",
                "iso",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    print(
        f"{path.name}: {report['body_count']} solids, {report['total']['volume_mm3']:.2f} mm³",
        flush=True,
    )
    return report

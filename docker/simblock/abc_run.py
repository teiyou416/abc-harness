#!/usr/bin/env python3
"""ABC Harness entrypoint for one SimBlock simulation run (installed as /opt/abc-harness/run).

Run from the run directory, which holds `src/` (the SimBlock source, original or edited) and `params.json`
({"params": {...}, "seed": n}). SimBlock reads its parameters from Java constants and seeds its single random
generator with a hard-coded value, so this writes the planned constants and the seed into the source copy,
compiles it with javac, runs it, and leaves the outputs to keep in `out/`: stdout.txt, stderr.txt,
blockList.txt, and static.json. output.json and graph/ only feed SimBlock's visualizer and are not kept.
A bad parameter exits with code 2 and says why on the last line of out/stderr.txt.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

CONFIG_FILE = "main/java/simblock/settings/SimulationConfiguration.java"
MAIN_FILE = "main/java/simblock/simulator/Main.java"
# The closed set of plan parameters: name -> (Java type, minimum, maximum). The capability card documents them.
PARAMS: dict[str, tuple[str, float, float]] = {
    "NUM_OF_NODES": ("int", 2, 10_000),
    "END_BLOCK_HEIGHT": ("int", 1, 100_000),
    "INTERVAL": ("long", 1, 10**12),
    "BLOCK_SIZE": ("long", 1, 10**10),
    "AVERAGE_MINING_POWER": ("long", 1, 10**15),
    "STDEV_OF_MINING_POWER": ("long", 0, 10**15),
    "CBR_USAGE_RATE": ("float", 0.0, 1.0),
    "CHURN_NODE_RATE": ("float", 0.0, 1.0),
}
# Upstream sets END_BLOCK_HEIGHT to 3 with a "TODO revert" note, so a plan must state the chain length it
# wants, and NUM_OF_NODES so metric scripts know it.
REQUIRED_PARAMS = ("NUM_OF_NODES", "END_BLOCK_HEIGHT")
KEEP = {"blockList.txt": "src/dist/output/blockList.txt", "static.json": "src/dist/output/static.json"}


def check(params: dict[str, Any]) -> None:
    unknown = set(params) - set(PARAMS)
    if unknown:
        raise ValueError(f"SimBlock does not accept parameters: {', '.join(sorted(unknown))}")
    missing = [p for p in REQUIRED_PARAMS if p not in params]
    if missing:
        raise ValueError(f"SimBlock plans must set: {', '.join(missing)}")
    for name, value in params.items():
        java_type, low, high = PARAMS[name]
        numeric = (int, float) if java_type == "float" else (int,)
        if isinstance(value, bool) or not isinstance(value, numeric):
            raise ValueError(f"{name} must be a {'number' if java_type == 'float' else 'whole number'}")
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}")


def apply(src: Path, params: dict[str, Any], seed: int) -> list[str]:
    """Write the parameters and seed into the source copy; return the files changed."""
    check(params)
    config = src / CONFIG_FILE
    text = config.read_text(encoding="utf-8")
    for name, value in params.items():
        java_type = PARAMS[name][0]
        literal = f"{float(value)}f" if java_type == "float" else f"{int(value)}{'L' if java_type == 'long' else ''}"
        pattern = re.compile(rf"^(\s*public static final {java_type} {name} = )[^;]+;", re.MULTILINE)
        text = _replace_once(pattern, rf"\g<1>{literal};", text, f"{name} in {CONFIG_FILE}")
    config.write_text(text, encoding="utf-8")
    main = src / MAIN_FILE
    seed_pattern = re.compile(r"^(\s*public static Random random = new Random\()\d+(\);)", re.MULTILINE)
    main.write_text(_replace_once(seed_pattern, rf"\g<1>{int(seed)}L\g<2>", main.read_text(encoding="utf-8"), "seed"),
                    encoding="utf-8")  # fmt: skip
    return [CONFIG_FILE, MAIN_FILE]


def _replace_once(pattern: re.Pattern[str], replacement: str, text: str, what: str) -> str:
    new_text, count = pattern.subn(replacement, text)
    if count != 1:
        raise ValueError(f"expected exactly one {what}, found {count}; the SimBlock source changed")
    return new_text


def main() -> int:
    work = Path.cwd()
    out = work / "out"
    out.mkdir(exist_ok=True)
    data = json.loads((work / "params.json").read_text(encoding="utf-8"))
    try:
        apply(work / "src", data["params"], data["seed"])
    except ValueError as e:
        (out / "stderr.txt").write_text(f"params.json: {e}\n", encoding="utf-8")
        return 2
    shutil.rmtree(work / "build", ignore_errors=True)
    shutil.rmtree(work / "src" / "dist" / "output", ignore_errors=True)
    (work / "build").mkdir()
    (work / "src" / "dist" / "output" / "graph").mkdir(parents=True)
    sources = [str(p) for p in sorted((work / "src" / "main" / "java").rglob("*.java"))]
    with (out / "stdout.txt").open("wb") as stdout, (out / "stderr.txt").open("wb") as stderr:
        code = subprocess.run(["javac", "-nowarn", "-encoding", "UTF-8", "-d", "build", *sources], cwd=work,
                              stdout=stderr, stderr=stderr, check=False).returncode  # fmt: skip
        if code == 0:
            code = subprocess.run(["java", "-cp", "build:src/dist/conf", "simblock.simulator.Main"], cwd=work,
                                  stdout=stdout, stderr=stderr, check=False).returncode  # fmt: skip
    for name, rel in KEEP.items():
        if (work / rel).exists():
            shutil.copyfile(work / rel, out / name)
    return code


if __name__ == "__main__":
    sys.exit(main())

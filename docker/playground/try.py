#!/usr/bin/env python3
"""Try one configuration in the playground the way run_plan runs it (installed as /usr/local/bin/abc-try).

Usage: abc-try [--original] <simulator> '<parameters as a JSON object>' [seed]

It copies /work/src/<simulator> (with --original, the unchanged /work/original/<simulator>, for a baseline) into
a fresh run folder /work/scratch/try/<simulator>-<n>/, writes params.json, and runs the simulator's harness
entrypoint there, which writes the parameters and seed into that copy, runs the simulator, and leaves the raw
output in out/. Then it removes the copy, keeping out/ and params.json, as run_plan keeps only the raw output.
When /work/analysis/metrics.py exists, it measures the run as run_plan does: the raw output and params.json at
/data, the script run with the analysis environment's Python, and /out/metrics.json printed. /data and /out are
emptied before each measurement, so look at an earlier run's output in its own out/. Nothing here counts as a
result.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE, ORIGINAL = Path("/work/src"), Path("/work/original")
SCRATCH, ANALYSIS = Path("/work/scratch"), Path("/work/analysis")
DATA, OUT = Path("/data"), Path("/out")
ANALYSIS_PYTHON = "/opt/analysis/bin/python"
TAIL_LINES = 15


def tail(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    return "\n".join(lines[-TAIL_LINES:]) or "(empty)"


def empty(folder: Path) -> None:
    for child in folder.iterdir():
        shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()


def writable(folder: Path) -> None:
    """Let the owner write every file and folder of a copy: /work/original is read-only, and a copy keeps its modes,
    so the entrypoint could not write the parameters into it."""
    for path in [folder, *folder.rglob("*")]:
        if not path.is_symlink():
            path.chmod(path.stat().st_mode | 0o200)


def main(argv: list[str]) -> int:
    original = "--original" in argv
    argv = [a for a in argv if a != "--original"]
    if len(argv) not in (2, 3):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    simulator, params_text = argv[0], argv[1]
    entrypoint = Path(f"/opt/abc-harness/{simulator}/run")
    if not entrypoint.is_file() or not (SOURCE / simulator).is_dir():
        print(f"unknown simulator {simulator!r}; the playground has {', '.join(sorted(p.name for p in SOURCE.iterdir()))}",
              file=sys.stderr)  # fmt: skip
        return 2
    try:
        params = json.loads(params_text)
        seed = int(argv[2]) if len(argv) == 3 else 1
    except ValueError as e:
        print(f"parameters must be a JSON object and the seed an integer: {e}", file=sys.stderr)
        return 2
    if not isinstance(params, dict):
        print("parameters must be a JSON object, e.g. '{\"simTime\": 86400}'", file=sys.stderr)
        return 2
    tries = SCRATCH / "try"
    tries.mkdir(parents=True, exist_ok=True)
    n = 1 + max((int(p.name.rsplit("-", 1)[1]) for p in tries.glob(f"{simulator}-*") if p.name.rsplit("-", 1)[1].isdigit()),
                default=0)  # fmt: skip
    run = tries / f"{simulator}-{n}"
    shutil.copytree((ORIGINAL if original else SOURCE) / simulator, run / "src")
    writable(run / "src")
    record = {"params": params, "seed": seed}
    (run / "params.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
    code = subprocess.run([str(entrypoint)], cwd=run, check=False).returncode
    shutil.rmtree(run / "src", ignore_errors=True)  # the copy (and SimBlock's large output.json): out/ is the result
    out = run / "out"
    source = "the original source" if original else "your source"
    print(f"run folder: {run} (ran {source}; out/ and params.json kept)\nentrypoint exit code: {code}")
    print(f"--- end of out/stdout.txt ---\n{tail(out / 'stdout.txt')}")
    print(f"--- end of out/stderr.txt ---\n{tail(out / 'stderr.txt')}")
    files = sorted(p for p in out.iterdir() if p.is_file()) if out.is_dir() else []
    print("--- raw output ---\n" + ("\n".join(f"{p.name} ({p.stat().st_size} bytes)" for p in files) or "(none)"))
    script = ANALYSIS / "metrics.py"
    if code != 0 or not script.is_file():
        print("--- metrics ---\n" + ("(the run failed)" if code != 0 else f"(no {script} yet)"))
        return code
    empty(DATA)
    empty(OUT)
    for p in files:
        shutil.copyfile(p, DATA / p.name)
    (DATA / "params.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    measured = subprocess.run([ANALYSIS_PYTHON, str(script)], cwd=OUT, capture_output=True, text=True, check=False)
    result = OUT / "metrics.json"
    print(f"--- metrics ({script}, exit code {measured.returncode}) ---")
    if measured.returncode != 0 or not result.is_file():
        print((measured.stdout + measured.stderr)[-2000:] or "(no /out/metrics.json)")
        return 1
    print(result.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

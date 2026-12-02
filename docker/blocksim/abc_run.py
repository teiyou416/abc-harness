#!/usr/bin/env python3
"""ABC Harness entrypoint for one BlockSim simulation run (installed as /opt/abc-harness/run).

Run from the run directory, which holds `src/` (the BlockSim source, original or edited) and `params.json`
({"params": {...}, "seed": n}). It selects the Bitcoin model, writes the parameters into the Bitcoin block of
`InputsConfig.py`, forces one upstream run (repetitions come from seeds), seeds `random` and `numpy.random`
in `Main.py`, runs BlockSim, and leaves the outputs to keep in `out/`: stdout.txt, stderr.txt, result.xlsx,
and one CSV per sheet. A bad parameter exits with code 2 and says why on the last line of out/stderr.txt.
The Ethereum model is not offered: it fits a 39-component mixture model on every run.
Neither is the Full transaction technique: upstream calls copy.deepcopy and Network.tx_prop_delay in
Models/Transaction.py without importing either, so every Full run with transactions fails
(https://github.com/maher243/BlockSim/issues/8). Tdelay matters only to Full, so it is not a parameter.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

CONFIG_FILE = "InputsConfig.py"
MAIN_FILE = "Main.py"
NUMBER, BOOL, CHOICE, HASH_LIST = "number", "bool", "choice", "hash power list"
# The closed set of plan parameters: name -> (kind, low, high). The capability card documents them.
PARAMS: dict[str, tuple[str, Any, Any]] = {
    "simTime": (NUMBER, 60, 10**7),
    "HASH_POWERS": (HASH_LIST, 2, 100),
    "Binterval": (NUMBER, 1, 10**5),
    "Bdelay": (NUMBER, 0.001, 10**5),  # BlockSim divides by it, and by Tfee and Tsize
    "Bsize": (NUMBER, 0.001, 1000),
    "Breward": (NUMBER, 0, 10**6),
    "hasTrans": (BOOL, None, None),
    "Ttechnique": (CHOICE, ("Light",), None),
    "Tn": (NUMBER, 0, 10**5),
    "Tfee": (NUMBER, 1e-9, 10**6),
    "Tsize": (NUMBER, 1e-9, 1000),
}
REQUIRED_PARAMS = ("simTime", "HASH_POWERS")
BITCOIN_BLOCK = re.compile(r"(    if model == 1:\n.*?)(?=\n    ''' Input configurations for Ethereum model)", re.DOTALL)


def check(params: dict[str, Any]) -> None:
    unknown = set(params) - set(PARAMS)
    if unknown:
        raise ValueError(f"BlockSim does not accept parameters: {', '.join(sorted(unknown))}")
    missing = [p for p in REQUIRED_PARAMS if p not in params]
    if missing:
        raise ValueError(f"BlockSim plans must set: {', '.join(missing)}")
    for name, value in params.items():
        kind, low, high = PARAMS[name]
        if kind == NUMBER:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
                raise ValueError(f"{name} must be a number between {low:g} and {high:g}")
        elif kind == BOOL and not isinstance(value, bool):
            raise ValueError(f"{name} must be true or false")
        elif kind == CHOICE and value not in low:
            raise ValueError(f"{name} must be one of {', '.join(low)}")
        elif kind == HASH_LIST and not (
            isinstance(value, list)
            and low <= len(value) <= high
            and all(not isinstance(v, bool) and isinstance(v, (int, float)) and v > 0 for v in value)
        ):
            raise ValueError(f"{name} must be a list of {low} to {high} positive numbers")


def apply(src: Path, params: dict[str, Any], seed: int) -> list[str]:
    """Write the parameters and seed into the source copy; return the files changed."""
    check(params)
    config_path = src / CONFIG_FILE
    text = config_path.read_text(encoding="utf-8")
    text = _replace_once(re.compile(r"^(    model = )\d+", re.MULTILINE), r"\g<1>1", text, "model selector")
    match = BITCOIN_BLOCK.search(text)
    if match is None:
        raise ValueError("the Bitcoin block of InputsConfig.py was not found; the BlockSim source changed")
    block = _set(match.group(1), "Runs", "1")
    for name, value in params.items():
        if name == "HASH_POWERS":
            nodes = ", ".join(f"Node(id={i}, hashPower={_literal(v)})" for i, v in enumerate(value))
            block = _replace_once(re.compile(r"^(        NODES = )\[Node\(.*?\)\]", re.MULTILINE | re.DOTALL),
                                  rf"\g<1>[{nodes}]", block, "NODES list")  # fmt: skip
            block = _set(block, "Nn", str(len(value)))
        else:
            block = _set(block, name, _literal(value))
    config_path.write_text(text[: match.start(1)] + block + text[match.end(1) :], encoding="utf-8")

    main_path = src / MAIN_FILE
    seeded = (
        "if __name__ == '__main__':\n"
        "    import random as _abc_random\n"
        "    import numpy as _abc_numpy\n"
        f"    _abc_random.seed({int(seed)})\n"
        f"    _abc_numpy.random.seed({int(seed)})\n"
        "    main()"
    )
    main_text = main_path.read_text(encoding="utf-8")
    if main_text.count("if __name__ == '__main__':\n    main()") != 1:
        raise ValueError("expected exactly one main() entry point in Main.py; the BlockSim source changed")
    main_path.write_text(main_text.replace("if __name__ == '__main__':\n    main()", seeded), encoding="utf-8")
    return [CONFIG_FILE, MAIN_FILE]


def _literal(value: Any) -> str:
    return repr(value) if isinstance(value, (bool, str)) else (str(int(value)) if value == int(value) else repr(value))


def _set(block: str, name: str, literal: str) -> str:
    pattern = re.compile(rf"^(        {name} = )[^#\n]*?(\s*(#.*)?)$", re.MULTILINE)
    return _replace_once(pattern, rf"\g<1>{literal}\g<2>", block, f"{name} in the Bitcoin block of {CONFIG_FILE}")


def _replace_once(pattern: re.Pattern[str], replacement: str, text: str, what: str) -> str:
    new_text, count = pattern.subn(lambda m: m.expand(replacement), text)
    if count != 1:
        raise ValueError(f"expected exactly one {what}, found {count}; the BlockSim source changed")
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
    with (out / "stdout.txt").open("wb") as stdout, (out / "stderr.txt").open("wb") as stderr:
        code = subprocess.run([sys.executable, "Main.py"], cwd=work / "src", stdout=stdout, stderr=stderr,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                              check=False).returncode  # fmt: skip
    if code != 0:
        return code
    return subprocess.run([sys.executable, "/opt/abc/xlsx_to_csv.py", str(work / "src"), str(out)],
                          check=False).returncode  # fmt: skip


if __name__ == "__main__":
    sys.exit(main())

"""`abc-harness export`: package a task's simulator source for the researcher."""

from __future__ import annotations

import json
import tarfile
from pathlib import Path

ARCHIVE_NAME = "{task_id}-source.tar.gz"
EXTRAS = ("plan.json", "validation.json", "simulator_revision.txt", "report.md")


class ExportError(Exception):
    pass


def export_task(task_dir: Path) -> Path:
    """Write <task_dir>/export/<task_id>-source.tar.gz: the source snapshot the latest batch ran (or the original,
    if the executed plan has no code change) under src/, plus the plan, the diff, the validation result, and the
    report. A change still in the playground never ran, so it is not exported: the archive matches the report."""
    workspace = task_dir / "workspace"
    manifest_file = task_dir / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else {}
    sha, simulator = manifest.get("source_snapshot"), manifest.get("simulator")
    extras = list(EXTRAS)
    if sha:
        source = workspace / "snapshots" / sha
        extras.append(f"changes/code-{sha[:12]}.diff")
    elif simulator:
        source = workspace / "original" / simulator
    else:
        raise ExportError(f"{task_dir}: no plan ran, so there is no source to export")
    if not source.is_dir():
        raise ExportError(f"{task_dir} no longer holds the source it ran ({source.relative_to(task_dir)})")
    archive = task_dir / "export" / ARCHIVE_NAME.format(task_id=task_dir.name)
    archive.parent.mkdir(exist_ok=True)
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(source, arcname="src")
        for name in extras:
            if (task_dir / name).exists():
                tar.add(task_dir / name, arcname=name)
    return archive

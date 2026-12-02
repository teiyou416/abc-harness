"""`abc-harness export`: package a task's simulator source for the researcher.

The task folder keeps each approved snapshot as its changed files (`record/code/snapshot-<sha>.tar.gz`); the
original source comes from the run image, through the shared export cache. Export rebuilds the snapshot the
latest batch ran and refuses unless it has the approved hash (docs/project-spec.md, "Code changes").
"""

from __future__ import annotations

import shutil
import tarfile
import tempfile
from pathlib import Path

from abc_harness.execution import record
from abc_harness.execution.runner import Runner, RunnerError
from abc_harness.execution.workspace import SnapshotError, cached_export, rebuild_snapshot
from abc_harness.simulators import get_simulator

ARCHIVE_NAME = "{task_id}-source.tar.gz"


class ExportError(Exception):
    pass


def export_task(folder: Path, runner: Runner, export_cache: Path) -> Path:
    """Write <folder>/export/<task_id>-source.tar.gz: the source snapshot the latest batch ran (or the original,
    if the executed plan has no code change) under src/, plus the plan, the diff, and the report. A change still
    in the playground never ran, so it is not exported: the archive matches the report."""
    if not record.is_task_folder(folder):
        raise ExportError(f"{folder} is not a task folder (it has no record/manifest.json)")
    manifest = record.manifest(folder)
    sha, simulator, image = manifest.get("source_snapshot"), manifest.get("simulator"), manifest.get("image_id")
    if not simulator or not image:
        raise ExportError(f"{folder}: no plan ran, so there is no source to export")
    rec = record.record_of(folder)
    extras = [rec / "plans" / f"{str(manifest.get('plan_version'))[:12]}.json", folder / record.REPORT]
    archive = folder / "export" / ARCHIVE_NAME.format(task_id=manifest.get("task_id", folder.name))
    with tempfile.TemporaryDirectory(prefix="abc-export-") as tmp:
        original = Path(tmp) / "original"
        try:
            cached_export(runner, export_cache, image, get_simulator(simulator).source_path_in_image, original)
        except (RunnerError, OSError) as e:
            raise ExportError(f"could not get the original source from image {image}: {e}") from e
        source = original
        if sha:
            saved = rec / record.CODE / f"snapshot-{sha[:12]}.tar.gz"
            if not saved.is_file():
                raise ExportError(f"{folder} does not keep the source snapshot it ran ({saved.name})")
            source = Path(tmp) / "snapshot"
            try:
                rebuild_snapshot(original, saved, source, sha)
            except SnapshotError as e:
                raise ExportError(str(e)) from e
            extras.append(saved.with_suffix("").with_suffix(".diff"))
        archive.parent.mkdir(exist_ok=True)
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(source, arcname="src")
            for path in extras:
                if path.exists():
                    tar.add(path, arcname=path.name)
        shutil.rmtree(source, ignore_errors=True)
    return archive

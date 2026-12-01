import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_uninstall_preserves_user_files_and_accepts_retries(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    uv = bin_dir / "uv"
    uv.write_text("#!/bin/sh\nexit 0\n")
    uv.chmod(0o755)
    home = tmp_path / "abc home"
    repo = tmp_path / "source"
    package = repo / "src" / "abc_harness"
    package.mkdir(parents=True)
    (package / "__init__.py").touch()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.org",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-m",
            "Fixture",
        ],
        cwd=repo,
        check=True,
    )
    env = {
        **os.environ,
        "ABC_HOME": str(home),
        "ABC_BIN": str(bin_dir),
        "ABC_REPO": str(repo),
        "ABC_BRANCH": "main",
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
    }
    subprocess.run(["sh", ROOT / "install.sh"], env=env, check=True)
    script = ["sh", ROOT / "uninstall.sh"]
    credentials = home / ".env"
    credentials.write_text("keep")
    extra = home / "app" / "notes"
    extra.touch()
    assert subprocess.run(script, env=env, check=False).returncode != 0
    assert extra.exists() and (bin_dir / "abc").exists()
    extra.unlink()
    for _ in range(2):
        subprocess.run(script, env=env, check=True)
    assert credentials.read_text() == "keep"
    assert not (home / "app").exists()
    assert not (bin_dir / "abc").exists()
    assert uv.exists()

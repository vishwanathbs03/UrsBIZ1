"""R06 proof tests: pytest isolation & safe newly-created resource cleanup.

Demonstrates that:
1. Active pytest SQLAlchemy engine points inside conftest's newly allocated
   ``ursbiz_pytest_*`` temp root, NEVER ``backend/atlas_ai.db`` or
   ``backend/hackathon_demo.db``.
2. ``cleanup_created_test_resources()`` removes ONLY resources inside
   ``_CREATED_TEMP_ROOTS`` and refuses to delete pre-existing/external DBs.
3. Spawning a real child ``pytest`` process cleans up its own newly created
   ``ursbiz_pytest_*`` dir while leaving any pre-existing sentinel DBs
   untouched byte-for-byte.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import conftest as pytest_conftest


def test_engine_uses_isolated_temp_root_not_persistent_local_dbs() -> None:
    """The active test engine must reside inside conftest._CREATED_TEMP_ROOTS."""
    from app.utils.database import engine

    db_url = str(engine.url)
    assert "atlas_ai.db" not in db_url
    assert "hackathon_demo.db" not in db_url

    db_file = Path(engine.url.database or "").resolve()
    assert pytest_conftest.is_created_test_resource(db_file) is True


def test_cleanup_ignores_preexisting_external_files(tmp_path: Path) -> None:
    """cleanup_created_test_resources skips paths outside _CREATED_TEMP_ROOTS."""
    external_db = tmp_path / "preexisting_local.db"
    sentinel_bytes = b"DO_NOT_DELETE_LOCAL_DB_CONTENT"
    external_db.write_bytes(sentinel_bytes)
    before_sha = hashlib.sha256(external_db.read_bytes()).hexdigest()

    session_root = pytest_conftest._CREATED_TEMP_ROOTS[0]
    created_scratch = session_root / "scratch_artifact.txt"
    created_scratch.write_text("ephemeral", encoding="utf-8")

    result = pytest_conftest.cleanup_created_test_resources(
        [external_db, created_scratch]
    )

    assert str(external_db) in result["skipped_external"]
    assert external_db.exists()
    assert hashlib.sha256(external_db.read_bytes()).hexdigest() == before_sha
    assert not created_scratch.exists()


def test_child_pytest_cleans_only_own_temp_dir_and_preserves_sentinel() -> None:
    """Run pytest in a subprocess; verify pre-existing sentinel DBs stay untouched."""
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    sentinel_path = backend_dir / "ursbiz_r06_sentinel_should_stay.db"
    preexisting_atlas = backend_dir / "atlas_ai.db"
    existed_atlas_before = preexisting_atlas.exists()
    atlas_sha_before = (
        hashlib.sha256(preexisting_atlas.read_bytes()).hexdigest()
        if existed_atlas_before
        else None
    )

    sentinel_payload = b"PREEXISTING_USER_DB_DO_NOT_TOUCH"
    sentinel_path.write_bytes(sentinel_payload)
    temp_root = Path(tempfile.gettempdir()).resolve()
    before_temp_dirs = {p.name for p in temp_root.glob("ursbiz_pytest_*")}

    try:
        env = os.environ.copy()
        env.pop("DATABASE_URL", None)
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-c",
                str(repo_root / "pyproject.toml"),
                str(Path(__file__).resolve()),
                "-k",
                "test_engine_uses_isolated_temp_root_not_persistent_local_dbs",
                "-p",
                "no:cacheprovider",
                "-q",
            ],
            cwd=str(repo_root),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"Child pytest failed:\n{proc.stdout}\n{proc.stderr}"

        # Sentinel outside _CREATED_TEMP_ROOTS must remain completely untouched
        assert sentinel_path.exists()
        assert sentinel_path.read_bytes() == sentinel_payload

        # atlas_ai.db must neither be created nor modified
        if existed_atlas_before:
            assert preexisting_atlas.exists()
            assert (
                hashlib.sha256(preexisting_atlas.read_bytes()).hexdigest()
                == atlas_sha_before
            )
        else:
            assert not preexisting_atlas.exists()

        # No leftover ursbiz_pytest_* dir created by child remains in temp_root
        after_temp_dirs = {p.name for p in temp_root.glob("ursbiz_pytest_*")}
        new_leftovers = after_temp_dirs - before_temp_dirs
        assert new_leftovers == set(), f"Child temp dirs not cleaned: {new_leftovers}"
    finally:
        if sentinel_path.exists():
            sentinel_path.unlink()

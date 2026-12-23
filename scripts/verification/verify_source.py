"""Check the shipped source manifest. Extra files created by installs are outside its scope."""
import hashlib
from pathlib import Path, PurePosixPath


def verify(root: Path) -> int:
    root = root.resolve()
    rows = (root / "SOURCE_SHA256_MANIFEST.txt").read_text(encoding="utf-8").splitlines()
    if not rows:
        raise ValueError("Empty source manifest")
    seen, bad = set(), []
    for line in rows:
        expected, raw = line.split("  ", 1)
        path = PurePosixPath(raw)
        if (not raw or path.is_absolute() or path.as_posix() != raw or ".." in path.parts
                or ":" in raw or "\\" in raw or raw.casefold() in seen):
            raise ValueError("Unexpected path in source manifest")
        seen.add(raw.casefold())
        file = root / path
        if (not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(root)
                or hashlib.sha256(file.read_bytes()).hexdigest() != expected):
            bad.append(raw)
            print("Missing or different", raw)
    print(f"Verified {len(rows)-len(bad)} of {len(rows)} source files")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(verify(Path(__file__).resolve().parents[2]))

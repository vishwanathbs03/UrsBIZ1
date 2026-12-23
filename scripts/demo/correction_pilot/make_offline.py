"""Create a standalone local copy of this fictional workspace without external files."""
import argparse
from pathlib import Path


def bundle():
    root = Path(__file__).resolve().parent
    def read(name):
        return (root / name).read_text(encoding="utf-8")

    page = read("index.html").replace('<link rel="stylesheet" href="studio.css">',
                                     '<style>\n' + read("studio.css") + '\n</style>')
    page = page.replace("script-src 'self' file:;", "script-src 'unsafe-inline';")
    page = page.replace("style-src 'self' file: 'unsafe-inline';", "style-src 'unsafe-inline';")
    for name in ("model.js", "studio.js"):
        page = page.replace(f'<script src="{name}"></script>', '<script>\n' + read(name) + '\n</script>')
    if "<script src" in page or "stylesheet" in page or page.count("<script>") != 2:
        raise ValueError("Unexpected HTML template. Review the offline file manually.")
    return page.encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--check", action="store_true", help="Only compare the existing bundle")
    args = parser.parse_args()
    expected = bundle()
    if args.check:
        if args.destination.read_bytes() != expected:
            raise SystemExit("Bundle differs from the supplied source")
        print("Offline preview matches the source.")
    else:
        with args.destination.open("xb") as stream:
            stream.write(expected)

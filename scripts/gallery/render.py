"""Render the gallery from the repository root without changing published files."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

SOURCE = Path("scripts/gallery")
BUILD = Path("build/gallery")
STYLE = Path("configs/.pymolrc")


def pymol(script):
    """PyMOL can report a script error and still exit successfully."""
    result = subprocess.run(
        ["pymol", "-kcqy", "-d", f"@{STYLE}", str(script)],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    print(result.stdout, flush=True)
    result.check_returncode()
    lines = result.stdout.splitlines()
    failures = ("Error:", "Selector-Error:", "Traceback (most recent call last)")
    if any(line.lstrip().startswith(failures) for line in lines):
        raise RuntimeError(f"PyMOL reported an error in {script}")
    return lines


def render(slug, script, panels):
    output = BUILD / slug
    paths = [output / f"{script}.pse", *(output / f"{panel}.png" for panel in panels)]
    before = {path: path.stat().st_mtime_ns for path in paths if path.exists()}
    pymol(SOURCE / slug / f"{script}.pml")
    for path in paths:
        info = path.stat() if path.is_file() else None
        if not info or not info.st_size or info.st_mtime_ns == before.get(path):
            raise RuntimeError(f"Missing, empty or stale render: {path}")


def make_cover(directory, panel, width):
    # Downsample the approved size. Ray tracing directly at thumbnail size
    # gives the black outlines too much weight, especially on nucleic acids.
    from PIL import Image

    with Image.open(directory / f"{panel}.png") as image:
        cover = image.resize((width, width * 3 // 4), Image.Resampling.LANCZOS)
        cover.save(directory / "cover.png", optimize=True)


def main():
    entries = json.loads((SOURCE / "index.json").read_text(encoding="ascii"))
    print(f"Style SHA-256: {hashlib.sha256(STYLE.read_bytes()).hexdigest()}", flush=True)
    subprocess.run(
        ["bash", str(SOURCE / "bira/prepare_apbs.sh")],
        env={"OMP_NUM_THREADS": "4", "OPENBLAS_NUM_THREADS": "1", **os.environ},
        check=True,
    )
    for entry in entries:
        for script, panels in entry["scripts"].items():
            render(entry["slug"], script, panels)

    if "Gallery verification passed" not in pymol(Path("tests/check_gallery.py")):
        raise RuntimeError("PyMOL did not finish checking the gallery")
    for index, entry in enumerate(entries):
        make_cover(BUILD / entry["slug"], entry["cover"], 960 if index == 0 else 384)
    print(f"Review the PNGs and PyMOL sessions in {BUILD}/")


if __name__ == "__main__":
    main()

"""Set up an isolated renderer and, when needed, a portable Blender."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import venv
import zipfile

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / ".runtime"
VENV = ROOT / ".venv"
VERSION = "4.5.3"
BASE = "https://download.blender.org/release/Blender4.5/"


def unpack_assets():
    manifest = json.loads((ROOT / "asset-checksums.json").read_text(encoding="utf-8"))
    for name, digest in manifest.items():
        archive = ROOT / name
        if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Missing or damaged asset bundle: {name}")
    for archive in sorted(ROOT.glob("assets-*.zip")):
        with zipfile.ZipFile(archive) as bundle:
            for entry in bundle.infolist():
                target = (ROOT / entry.filename).resolve()
                if not target.is_relative_to(ROOT):
                    raise RuntimeError("Unsafe asset path")
            for entry in bundle.infolist():
                target = ROOT / entry.filename
                if not target.exists():
                    bundle.extract(entry, ROOT)


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def find_blender(explicit):
    candidates = [explicit, os.environ.get("BLENDER_PATH"), shutil.which("blender")]
    if os.name == "nt":
        base = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Blender Foundation"
        if base.exists():
            candidates.extend(str(p) for p in sorted(base.glob("Blender */blender.exe"), reverse=True))
    elif sys.platform == "darwin":
        candidates.append("/Applications/Blender.app/Contents/MacOS/Blender")
    local = RUNTIME / "blender"
    if local.exists():
        candidates.extend(str(p) for p in local.rglob("blender.exe" if os.name == "nt" else "blender") if p.is_file())
    return next((str(Path(p).resolve()) for p in candidates if p and Path(p).is_file()), None)


def portable_blender():
    machine = platform.machine().lower()
    if machine not in ("amd64", "x86_64"):
        raise SystemExit("Install Blender 4.2+ for your architecture and set BLENDER_PATH.")
    if os.name == "nt":
        name = f"blender-{VERSION}-windows-x64.zip"
    elif sys.platform.startswith("linux"):
        name = f"blender-{VERSION}-linux-x64.tar.xz"
    else:
        raise SystemExit("Install Blender 4.2+ from blender.org and set BLENDER_PATH.")
    print(f"Downloading official Blender {VERSION} portable archive (~400 MB) from {BASE}", flush=True)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(BASE + f"blender-{VERSION}.sha256", timeout=60) as response:
        sums = response.read().decode("utf-8")
    expected = next((parts[0] for line in sums.splitlines()
                     if (parts := line.split()) and parts[-1].lstrip("*") == name), None)
    if not expected:
        raise RuntimeError("Official checksum missing")
    archive = RUNTIME / name
    urllib.request.urlretrieve(BASE + name, archive)
    digest = hashlib.sha256()
    with archive.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest().lower() != expected.lower():
        archive.unlink()
        raise RuntimeError("Blender checksum mismatch")
    target = RUNTIME / "blender"
    target.mkdir(exist_ok=True)
    if name.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for item in z.namelist():
                if not (target / item).resolve().is_relative_to(target.resolve()):
                    raise RuntimeError("Unsafe archive path")
            z.extractall(target)
    else:
        with tarfile.open(archive) as t:
            t.extractall(target, filter="data")
    archive.unlink()
    return find_blender(None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender")
    parser.add_argument("--no-download", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11 or later is required.")
    unpack_assets()
    RUNTIME.mkdir(exist_ok=True)
    blender = find_blender(args.blender)
    if not blender:
        if args.no_download:
            raise SystemExit("Blender not found. Set BLENDER_PATH or rerun without --no-download.")
        blender = portable_blender()
    if not blender:
        raise SystemExit("Blender executable not found after setup.")
    run(blender, "--version")
    if not VENV.exists():
        venv.create(VENV, with_pip=True)
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run(python, "-m", "pip", "install", "-r", ROOT / "requirements.txt")
    (RUNTIME / "config.json").write_text(json.dumps({"blender": blender}, indent=2), encoding="utf-8")
    print("Setup complete. Run scripts/produce.py using the .venv Python.")


if __name__ == "__main__":
    main()

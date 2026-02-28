#!/usr/bin/env python3
"""Build a Windows .exe for yt_dlp_gui.py and package it as a .zip.

Usage:
    python build_windows_exe.py
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_NAME = "yt-dlp-downloader"
ENTRYPOINT = ROOT / "yt_dlp_gui.py"
ZIP_NAME = f"{APP_NAME}-windows.zip"


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def main() -> None:
    if platform.system() != "Windows":
        raise EnvironmentError("Windows is required to build a .exe. Run this script on Windows.")

    if not ENTRYPOINT.exists():
        raise FileNotFoundError(f"Entrypoint not found: {ENTRYPOINT}")

    # Clean previous artifacts for reproducible output.
    shutil.rmtree(BUILD_DIR, ignore_errors=True)
    shutil.rmtree(DIST_DIR / APP_NAME, ignore_errors=True)
    if (DIST_DIR / ZIP_NAME).exists():
        (DIST_DIR / ZIP_NAME).unlink()

    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onefile",
            "--windowed",
            "--name",
            APP_NAME,
            str(ENTRYPOINT),
        ]
    )

    exe_path = DIST_DIR / f"{APP_NAME}.exe"
    if not exe_path.exists():
        raise FileNotFoundError(f"Build succeeded but EXE not found: {exe_path}")

    package_dir = DIST_DIR / APP_NAME
    package_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(exe_path, package_dir / exe_path.name)

    shutil.make_archive(
        base_name=str(DIST_DIR / f"{APP_NAME}-windows"),
        format="zip",
        root_dir=str(DIST_DIR),
        base_dir=APP_NAME,
    )

    print(f"Created: {DIST_DIR / ZIP_NAME}")


if __name__ == "__main__":
    main()

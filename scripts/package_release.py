#!/usr/bin/env python3
"""Package a built executable and docs into a release zip archive."""

import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTRA_FILES = (
    "Readme.md",
    "LICENSE",
    "date_calculation_example.json",
    "date_calculation_example.py",
)


def build_archive(tag, platform, binary, output_dir):
    """Create ``calcdays-<tag>-<platform>.zip`` and return its path."""
    binary_path = Path(binary)
    if not binary_path.is_absolute():
        binary_path = ROOT / binary_path
    if not binary_path.is_file():
        raise SystemExit(f"Built binary not found: {binary_path}")

    output_path = Path(output_dir)
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.mkdir(parents=True, exist_ok=True)
    archive_path = output_path / f"calcdays-{tag}-{platform}.zip"

    files = [(binary_path, binary_path.name)]
    for name in EXTRA_FILES:
        files.append((ROOT / name, name))

    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for source, arcname in files:
            if not source.is_file():
                raise SystemExit(f"Release file not found: {source}")
            archive.write(source, arcname)

    return archive_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="release tag, e.g. v0.1.0")
    parser.add_argument(
        "--platform",
        required=True,
        help="archive platform suffix, e.g. windows-x64",
    )
    parser.add_argument("--binary", required=True, help="path to built binary")
    parser.add_argument(
        "--output-dir",
        default="release-assets",
        help="directory for the zip archive (default: release-assets)",
    )
    args = parser.parse_args(argv)
    archive_path = build_archive(
        args.tag, args.platform, args.binary, args.output_dir
    )
    print(f"Created {archive_path}")


if __name__ == "__main__":
    main()

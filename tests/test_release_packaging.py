import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from calcdays import __version__

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "package_release.py"


class TestReleasePackaging(unittest.TestCase):
    def test_changelog_contains_current_version(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

        self.assertIn(f"## [{__version__}] - ", changelog)

    def test_package_release_archive_contains_binary_and_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_binary = tmp_path / "calcdays"
            fake_binary.write_bytes(b"fake executable")
            output_dir = tmp_path / "release-assets"

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--tag",
                    f"v{__version__}",
                    "--platform",
                    "linux-x64",
                    "--binary",
                    str(fake_binary),
                    "--output-dir",
                    str(output_dir),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            archive_path = (
                output_dir
                / f"calcdays-v{__version__}-linux-x64.zip"
            )
            self.assertTrue(archive_path.is_file())
            self.assertIn(str(archive_path), result.stdout)
            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
                self.assertEqual(
                    names,
                    {
                        "calcdays",
                        "Readme.md",
                        "LICENSE",
                        "date_calculation_example.json",
                        "date_calculation_example.py",
                    },
                )
                self.assertEqual(
                    archive.read("calcdays"), b"fake executable"
                )

    def test_package_release_rejects_missing_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--tag",
                    "v0.1.0",
                    "--platform",
                    "windows-x64",
                    "--binary",
                    str(Path(tmp) / "missing.exe"),
                    "--output-dir",
                    tmp,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Built binary not found:", result.stderr)
        self.assertIn("missing.exe", result.stderr)


if __name__ == "__main__":
    unittest.main()

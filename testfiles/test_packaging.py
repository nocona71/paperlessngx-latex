"""Validate the CTAN archive, generated TDS layout, and installed package."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile


class Packaging(unittest.TestCase):
    def test_ctan_archive_manifest_and_tds_installation(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
            for name in (
                "build.lua",
                "tex",
                "doc",
                "testfiles",
                "support",
                "README.md",
                "CHANGELOG.md",
                "LICENSE",
            ):
                source = root / name
                destination = project / name
                if source.is_dir():
                    shutil.copytree(source, destination)
                else:
                    shutil.copy2(source, destination)

            build = subprocess.run(
                ["l3build", "ctan"],
                cwd=project,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)

            ctan_archive = project / "paperlessngx-ctan.zip"
            expected_ctan_files = {
                "paperlessngx/paperlessngx.sty",
                "paperlessngx/README.md",
                "paperlessngx/CHANGELOG.md",
                "paperlessngx/LICENSE",
                "paperlessngx/paperlessngx-doc.tex",
                "paperlessngx/paperlessngx-doc.pdf",
            }
            with zipfile.ZipFile(ctan_archive) as archive:
                ctan_files = set(archive.namelist())
            self.assertEqual(ctan_files, expected_ctan_files)

            manifest_result = subprocess.run(
                ["l3build", "manifest"],
                cwd=project,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                manifest_result.returncode,
                0,
                manifest_result.stdout + manifest_result.stderr,
            )
            manifest = (project / "MANIFEST.md").read_text(encoding="utf-8")
            self.assertIn("* paperlessngx.sty", manifest)
            self.assertIn("* LICENSE", manifest)
            self.assertIn("* paperlessngx-doc.pdf", manifest)

            tds_archive = project / "build/distrib/tds/paperlessngx.tds.zip"
            texmf_home = Path(directory) / "texmf"
            with zipfile.ZipFile(tds_archive) as archive:
                tds_files = set(archive.namelist())
                self.assertTrue(
                    {
                        "tex/latex/paperlessngx/paperlessngx.sty",
                        "doc/latex/paperlessngx/README.md",
                        "doc/latex/paperlessngx/LICENSE",
                        "doc/latex/paperlessngx/paperlessngx-doc.pdf",
                    }.issubset(tds_files),
                    tds_files,
                )
                archive.extractall(texmf_home)

            environment = os.environ.copy()
            environment["TEXMFHOME"] = str(texmf_home)
            environment.pop("TEXINPUTS", None)
            subprocess.run(
                ["mktexlsr", str(texmf_home)],
                check=True,
                capture_output=True,
                text=True,
                env=environment,
            )
            located_style = subprocess.run(
                ["kpsewhich", "paperlessngx.sty"],
                check=True,
                capture_output=True,
                text=True,
                env=environment,
            ).stdout.strip()
            self.assertEqual(
                Path(located_style).resolve(),
                (texmf_home / "tex/latex/paperlessngx/paperlessngx.sty").resolve(),
            )

            smoke_dir = Path(directory) / "smoke"
            smoke_dir.mkdir()
            source = smoke_dir / "install-smoke.tex"
            source.write_text(
                "\\documentclass{article}\n"
                "\\usepackage{paperlessngx}\n"
                "\\begin{document}\n"
                "Installed from the TDS archive.\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            smoke = subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    str(source),
                ],
                cwd=smoke_dir,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(smoke.returncode, 0, smoke.stdout + smoke.stderr)
            self.assertTrue((smoke_dir / "install-smoke.pdf").is_file())


if __name__ == "__main__":
    unittest.main()

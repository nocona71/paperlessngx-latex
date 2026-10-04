"""Exercise resolution and PDF inclusion through the fake pngx process."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class AttachmentIntegration(unittest.TestCase):
    def test_latexmk_downloads_and_includes_attachment_without_shell_escape(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            fixture_dir = work / "fixture"
            fixture_dir.mkdir()
            subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-output-directory",
                    str(fixture_dir),
                    str(root / "testfiles/fixtures/attachment.tex"),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )

            document = work / "attachment-integration.tex"
            shutil.copy(root / "testfiles/attachment-integration.tex", document)
            shutil.copy(root / "latexmkrc", work / "latexmkrc")
            calls = work / "pngx-calls"
            environment = os.environ.copy()
            environment["PATH"] = (
                f"{root / 'testfiles/fixtures/bin'}{os.pathsep}{environment['PATH']}"
            )
            environment["TEXINPUTS"] = (
                f"{root / 'tex'}{os.pathsep}{environment.get('TEXINPUTS', '')}"
            )
            environment["PAPERLESSNGX_FIXTURE_PDF"] = str(
                fixture_dir / "attachment.pdf"
            )
            environment["PNGX_CALL_LOG"] = str(calls)
            environment["PAPERLESSNGX_ROOT"] = str(root)

            build = subprocess.run(
                [
                    "latexmk",
                    str(document),
                ],
                cwd=work,
                env=environment,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self.assertEqual(build.returncode, 0, build.stdout)

            self.assertEqual(
                set(calls.read_text(encoding="utf-8").splitlines()),
                {"PNGX_JSON_ERRORS=1 documents download 1339 --file "
                 "build/paperlessngx-cache/1339.pdf"},
            )
            self.assertTrue((work / "build/paperlessngx-map.tex").is_file())
            self.assertEqual(
                (work / "build/paperlessngx-cache/1339.pdf").read_bytes(),
                (fixture_dir / "attachment.pdf").read_bytes(),
            )
            text = subprocess.run(
                ["pdftotext", str(work / "build/attachment-integration.pdf"), "-"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            self.assertIn("Host document before attachment.", text)
            self.assertIn("Paperless attachment fixture content.", text)
            self.assertIn("Host document after attachment.", text)


if __name__ == "__main__":
    unittest.main()

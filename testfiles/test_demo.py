"""Build the `make demo` documents offline through the fake pngx process.

The real demo needs Docker and a Paperless-ngx server; this test checks that
the demo invoice and report template still build and attach correctly.
"""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DemoDocuments(unittest.TestCase):
    def test_report_template_attaches_the_demo_invoice(self):
        template = (ROOT / "demo/report.tex.in").read_text(encoding="utf-8")
        self.assertIn(r"\paperlessattachment{@INVOICE_ID@}", template)
        self.assertIn("@INVOICE_ID@", (ROOT / "scripts/demo").read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            invoice_dir = work / "invoice"
            invoice_dir.mkdir()
            subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-output-directory",
                    str(invoice_dir),
                    str(ROOT / "demo/invoice.tex"),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )

            project = work / "project"
            project.mkdir()
            # 1690 is a document ID the fake pngx accepts.
            (project / "report.tex").write_text(
                template.replace("@INVOICE_ID@", "1690"), encoding="utf-8"
            )
            shutil.copy(ROOT / "latexmkrc", project / "latexmkrc")

            environment = os.environ.copy()
            environment["PATH"] = (
                f"{ROOT / 'testfiles/fixtures/bin'}{os.pathsep}{environment['PATH']}"
            )
            environment["TEXINPUTS"] = (
                f"{ROOT / 'tex'}{os.pathsep}{environment.get('TEXINPUTS', '')}"
            )
            environment["PAPERLESSNGX_ROOT"] = str(ROOT)
            environment["PAPERLESSNGX_FIXTURE_PDF"] = str(invoice_dir / "invoice.pdf")
            environment["PNGX_FIXTURE_VERSION"] = "0.11.1"

            build = subprocess.run(
                ["latexmk", "-interaction=nonstopmode", "report.tex"],
                cwd=project,
                env=environment,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self.assertEqual(build.returncode, 0, build.stdout)

            pdf = project / "build/report.pdf"
            info = subprocess.run(
                ["pdfinfo", str(pdf)], check=True, capture_output=True, text=True
            ).stdout
            self.assertIn("Pages:           2", info)
            text = subprocess.run(
                ["pdftotext", str(pdf), "-"], check=True, capture_output=True, text=True
            ).stdout
            self.assertIn("Expense report, December 2026", text)
            self.assertIn("Example Supplies Ltd.", text)
            self.assertIn("331.90", text)
            self.assertTrue((project / "report.paperless.lock").is_file())


if __name__ == "__main__":
    unittest.main()

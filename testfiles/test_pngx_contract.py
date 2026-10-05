"""Verify the resolver's documented pngx process contract."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class PngxContract(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.resolver = self.root / "scripts/paperlessngx-resolve"
        self.fixture = self.root / "testfiles/fixtures/bin/pngx"
        self.tempdir = tempfile.TemporaryDirectory()
        self.work = Path(self.tempdir.name)
        self.document = self.work / "document.tex"
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1339}\n"
            "\\paperlessattachment[pages=1]{1339}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        self.pdf = self.work / "attachment.pdf"
        self.pdf.write_bytes(b"%PDF-1.4\nfixture\n%%EOF\n")
        self.fake_bin = self.work / "bin"
        self.fake_bin.mkdir()
        self.fake_png = self.fake_bin / "pngx"
        self.fake_png.symlink_to(self.fixture)
        self.log = self.work / "pngx-calls"

    def tearDown(self):
        self.tempdir.cleanup()

    def run_resolver(self, **overrides):
        environment = os.environ.copy()
        environment.update(
            {
                "PATH": f"{self.fake_bin}{os.pathsep}{environment['PATH']}",
                "PAPERLESSNGX_FIXTURE_PDF": str(self.pdf),
                "PNGX_CALL_LOG": str(self.log),
            }
        )
        environment.update(overrides)
        return subprocess.run(
            [
                shutil.which("perl"),
                str(self.resolver),
                str(self.document),
            ],
            cwd=self.work,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def run_tex(self):
        environment = os.environ.copy()
        environment["TEXINPUTS"] = (
            f"{self.root / 'tex'}{os.pathsep}{environment.get('TEXINPUTS', '')}"
        )
        return subprocess.run(
            [
                "pdflatex",
                "-interaction=nonstopmode",
                "-halt-on-error",
                str(self.document),
            ],
            cwd=self.work,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_version_gate_prevents_download_with_unsupported_cli(self):
        result = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.0")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("pngx 0.11.1 or later is required; found 0.11.0", result.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["version"])
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_download_contract_uses_explicit_output_and_json_errors(self):
        result = self.run_resolver()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents download 1339 --file "
                "build/paperlessngx-cache/1339.pdf"
            ],
        )
        self.assertEqual(
            (self.work / "build/paperlessngx-cache/1339.pdf").read_bytes(),
            self.pdf.read_bytes(),
        )
        self.assertIn(
            "{build/paperlessngx-cache/1339.pdf}",
            (self.work / "build/paperlessngx-map.tex").read_text(encoding="utf-8"),
        )

    def test_missing_document_error_is_forwarded_and_exit_code_propagated(self):
        result = self.run_resolver(PNGX_FIXTURE_MODE="missing-document")

        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn('{"error":"Document not found","code":"not_found"}', result.stderr)
        self.assertIn("exit status 3", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_failed_download_error_is_forwarded_and_exit_code_propagated(self):
        result = self.run_resolver(PNGX_FIXTURE_MODE="download-failure")

        self.assertEqual(result.returncode, 4, result.stderr)
        self.assertIn('{"error":"Connection failed","code":"network_error"}', result.stderr)
        self.assertIn("exit status 4", result.stderr)
        self.assertIn("pngx auth status", result.stderr)
        self.assertIn("document 1339 is accessible", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_authentication_failure_includes_setup_guidance(self):
        result = self.run_resolver(PNGX_FIXTURE_MODE="auth-failure")

        self.assertEqual(result.returncode, 5, result.stderr)
        self.assertIn(
            '{"error":"Authentication required","code":"unauthorized"}',
            result.stderr,
        )
        self.assertIn("pngx auth status", result.stderr)
        self.assertIn("pngx auth login", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_zero_exit_without_pdf_is_rejected(self):
        result = self.run_resolver(PNGX_FIXTURE_MODE="invalid-pdf")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("did not write a valid PDF for document 1339", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_pdf_with_header_but_without_eof_is_rejected_as_incomplete(self):
        result = self.run_resolver(PNGX_FIXTURE_MODE="incomplete-pdf")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("downloaded PDF for document 1339 is incomplete", result.stderr)
        self.assertIn("missing a final %%EOF marker", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_zero_exit_without_output_does_not_reuse_stale_pdf(self):
        stale_pdf = self.work / "build/paperlessngx-cache/1339.pdf"
        stale_pdf.parent.mkdir(parents=True)
        stale_pdf.write_bytes(self.pdf.read_bytes())

        result = self.run_resolver(PNGX_FIXTURE_MODE="no-output")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("did not write a PDF for document 1339", result.stderr)
        self.assertFalse(stale_pdf.exists())
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_missing_pngx_reports_installation_guidance(self):
        empty_path = self.work / "empty-path"
        empty_path.mkdir()
        result = subprocess.run(
            [
                shutil.which("perl"),
                str(self.resolver),
                str(self.document),
            ],
            cwd=self.work,
            env={"PATH": str(empty_path)},
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 127, result.stderr)
        self.assertIn("pngx 0.11.1 or later", result.stderr)
        self.assertIn("pngx auth login", result.stderr)

    def test_explicit_version_reference_is_rejected_before_pngx_runs(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1339}{1654}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_resolver()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("explicit file-version references are not supported yet", result.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_missing_map_reports_latex_package_guidance(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\usepackage{paperlessngx}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1339}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_tex()

        self.assertNotEqual(result.returncode, 0)
        output = " ".join(result.stdout.split())
        self.assertIn("No local file was resolved for Paperless document 1339", output)
        self.assertIn("generated paperlessngx-map.tex may be missing or stale", output)

    def test_explicit_version_reference_reports_latex_package_error(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\usepackage{paperlessngx}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1339}{1654}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_tex()

        self.assertNotEqual(result.returncode, 0)
        output = " ".join(result.stdout.split())
        self.assertIn("File-version arguments are not supported yet", output)
        self.assertNotIn("Paperless document 1339", output)


if __name__ == "__main__":
    unittest.main()

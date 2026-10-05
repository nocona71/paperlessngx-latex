"""Verify the resolver's documented pngx process contract."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class PngxContract(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.resolver = (
            self.root
            / "support/texmf/scripts/paperlessngx/paperlessngx-resolve"
        )
        self.fixture = self.root / "testfiles/fixtures/bin/pngx"
        self.tempdir = tempfile.TemporaryDirectory()
        self.work = Path(self.tempdir.name)
        self.document = self.work / "document.tex"
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}\n"
            "\\paperlessattachment[pages=1]{1690}\n"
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
                "PNGX_FIXTURE_VERSION": "0.12.0",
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

    def test_legacy_cli_pins_current_pdf_and_reuses_the_snapshot(self):
        result = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")

        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.work / "build/paperlessngx-cache/1690/current.pdf"
        self.assertEqual(output.read_bytes(), self.pdf.read_bytes())
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents download 1690 --file "
                "build/paperlessngx-cache/1690/current.pdf",
            ],
        )
        lock_path = self.work / "document.paperless.lock"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        checksum = hashlib.sha256(self.pdf.read_bytes()).hexdigest()
        self.assertEqual(lock["format_version"], 3)
        self.assertEqual(
            lock["documents"]["1690"],
            {"mode": "current-pdf", "pdf_sha256": checksum},
        )
        self.assertIn(
            "{build/paperlessngx-cache/1690/current.pdf}",
            (self.work / "build/paperlessngx-map.tex").read_text(encoding="utf-8"),
        )

        self.log.unlink()
        second = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")

        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertFalse(self.log.exists())

    def test_legacy_cli_recreates_only_the_locked_snapshot(self):
        first = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")
        self.assertEqual(first.returncode, 0, first.stderr)
        lock_path = self.work / "document.paperless.lock"
        lock_before = lock_path.read_bytes()
        output = self.work / "build/paperlessngx-cache/1690/current.pdf"
        output.unlink()
        Path(f"{output}.sha256").unlink()
        self.log.unlink()

        second = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")

        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(output.read_bytes(), self.pdf.read_bytes())
        self.assertEqual(lock_path.read_bytes(), lock_before)
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents download 1690 --file "
                "build/paperlessngx-cache/1690/current.pdf",
            ],
        )

    def test_legacy_cli_fails_closed_if_current_pdf_changed_after_cache_loss(self):
        first = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")
        self.assertEqual(first.returncode, 0, first.stderr)
        lock_path = self.work / "document.paperless.lock"
        lock_before = lock_path.read_bytes()
        output = self.work / "build/paperlessngx-cache/1690/current.pdf"
        output.unlink()
        Path(f"{output}.sha256").unlink()
        self.pdf.write_bytes(b"%PDF-1.4\nchanged fixture\n%%EOF\n")

        result = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("no longer matches the snapshot pinned", result.stderr)
        self.assertFalse(output.exists())
        self.assertEqual(lock_path.read_bytes(), lock_before)

    def test_legacy_cli_rejects_explicit_file_versions(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}{1654}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_resolver(PNGX_FIXTURE_VERSION="0.11.1")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("explicit file-version references require pngx 0.12.0", result.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["version"])
        self.assertFalse((self.work / "document.paperless.lock").exists())
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_first_build_locks_current_version_and_downloads_it(self):
        result = self.run_resolver()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents versions 1690 --output json",
                "PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
                "--file build/paperlessngx-cache/1690/1654.pdf",
            ],
        )
        self.assertEqual(
            (self.work / "build/paperlessngx-cache/1690/1654.pdf").read_bytes(),
            self.pdf.read_bytes(),
        )
        self.assertIn(
            "{build/paperlessngx-cache/1690/1654.pdf}",
            (self.work / "build/paperlessngx-map.tex").read_text(encoding="utf-8"),
        )
        lock = (self.work / "document.paperless.lock").read_text(encoding="utf-8")
        self.assertIn('"version_id" : "1654"', lock)

    def test_locked_valid_cache_skips_all_pngx_calls(self):
        first = self.run_resolver()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.log.unlink()

        second = self.run_resolver()

        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertFalse(self.log.exists())

    def test_unlocked_documents_share_one_batched_version_query(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}\n"
            "\\paperlessattachment{1440}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_resolver()

        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            calls,
            [
                "version",
                "PNGX_JSON_ERRORS=true documents versions 1440 1690 --output json",
                "PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
                "--file build/paperlessngx-cache/1690/1654.pdf",
                "PNGX_JSON_ERRORS=true documents download 1440 --version 1654 "
                "--file build/paperlessngx-cache/1440/1654.pdf",
            ],
        )
        self.assertTrue((self.work / "document.paperless.lock").is_file())

    def test_current_and_explicit_alias_share_a_single_download(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}\n"
            "\\paperlessattachment{1690}{1654}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_resolver()

        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(calls.count(
            "PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
            "--file build/paperlessngx-cache/1690/1654.pdf"
        ), 1)

    def test_corrupt_cache_is_redownloaded_using_locked_version(self):
        first = self.run_resolver()
        self.assertEqual(first.returncode, 0, first.stderr)
        cached_pdf = self.work / "build/paperlessngx-cache/1690/1654.pdf"
        cached_pdf.write_bytes(b"%PDF-corrupted\n%%EOF\n")
        self.log.unlink()

        result = self.run_resolver()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(cached_pdf.read_bytes(), self.pdf.read_bytes())
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
                "--file build/paperlessngx-cache/1690/1654.pdf",
            ],
        )

    def test_download_checksum_mismatch_fails_before_lock_or_map_write(self):
        result = self.run_resolver(PNGX_FIXTURE_CHECKSUM="0" * 64)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("does not match the Paperless checksum", result.stderr)
        self.assertFalse((self.work / "document.paperless.lock").exists())
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_missing_locked_version_fails_without_repinning(self):
        checksum = hashlib.sha256(self.pdf.read_bytes()).hexdigest()
        lock_content = json.dumps(
            {
                "format_version": 2,
                "documents": {
                    "1690": {
                        "version_id": "99999",
                        "checksum": checksum,
                        "archive_checksum": checksum,
                    }
                },
            },
            separators=(",", ":"),
        )
        lock_path = self.work / "document.paperless.lock"
        lock_path.write_text(lock_content, encoding="utf-8")

        result = self.run_resolver()

        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("version 99999 are accessible", result.stderr)
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents download 1690 --version 99999 "
                "--file build/paperlessngx-cache/1690/99999.pdf",
            ],
        )
        self.assertEqual(lock_path.read_text(encoding="utf-8"), lock_content)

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
        self.assertIn("document 1690 and version 1654 are accessible", result.stderr)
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
        self.assertIn("did not write a valid PDF for document 1690", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_pdf_with_header_but_without_eof_is_rejected_as_incomplete(self):
        result = self.run_resolver(PNGX_FIXTURE_MODE="incomplete-pdf")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("downloaded PDF for document 1690 is incomplete", result.stderr)
        self.assertIn("missing a final %%EOF marker", result.stderr)
        self.assertFalse((self.work / "build/paperlessngx-map.tex").exists())

    def test_zero_exit_without_output_does_not_reuse_stale_pdf(self):
        stale_pdf = self.work / "build/paperlessngx-cache/1690/1654.pdf"
        stale_pdf.parent.mkdir(parents=True)
        stale_pdf.write_bytes(self.pdf.read_bytes())

        result = self.run_resolver(PNGX_FIXTURE_MODE="no-output")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("did not write a PDF for document 1690", result.stderr)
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

    def test_explicit_version_reference_downloads_without_creating_a_lock(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}{1654}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_resolver()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.log.read_text(encoding="utf-8").splitlines(),
            [
                "version",
                "PNGX_JSON_ERRORS=true documents versions 1690 --output json",
                "PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
                "--file build/paperlessngx-cache/1690/1654.pdf",
            ],
        )
        self.assertFalse((self.work / "document.paperless.lock").exists())

        self.log.unlink()
        second = self.run_resolver()

        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertFalse(self.log.exists())

    def test_non_numeric_version_is_rejected_before_pngx_runs(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}{not-a-version}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_resolver()

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("version IDs must be numeric", result.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.work / "document.paperless.lock").exists())

    def test_missing_map_reports_latex_package_guidance(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\usepackage{paperlessngx}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_tex()

        self.assertNotEqual(result.returncode, 0)
        output = " ".join(result.stdout.split())
        self.assertIn("No local file was resolved for Paperless document 1690", output)
        self.assertIn("generated paperlessngx-map.tex may be missing or stale", output)

    def test_explicit_version_without_mapping_reports_versioned_package_error(self):
        self.document.write_text(
            "\\documentclass{article}\n"
            "\\usepackage{paperlessngx}\n"
            "\\begin{document}\n"
            "\\paperlessattachment{1690}{1654}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )

        result = self.run_tex()

        self.assertNotEqual(result.returncode, 0)
        output = " ".join(result.stdout.split())
        self.assertIn(
            "No local file was resolved for Paperless document 1690 version 1654",
            output,
        )


if __name__ == "__main__":
    unittest.main()

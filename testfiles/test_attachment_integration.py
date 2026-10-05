"""Exercise resolution and PDF inclusion through the fake pngx process."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class AttachmentIntegration(unittest.TestCase):
    def build_fixture_pdf(self, fixture_dir):
        root = Path(__file__).resolve().parents[1]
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
        return fixture_dir / "attachment.pdf"

    def build_environment(self, root, fixture_pdf, work):
        environment = os.environ.copy()
        environment["PATH"] = (
            f"{root / 'testfiles/fixtures/bin'}{os.pathsep}{environment['PATH']}"
        )
        environment["TEXINPUTS"] = (
            f"{root / 'tex'}{os.pathsep}{environment.get('TEXINPUTS', '')}"
        )
        environment["PAPERLESSNGX_FIXTURE_PDF"] = str(fixture_pdf)
        environment["PNGX_CALL_LOG"] = str(work / "pngx-calls")
        environment["PAPERLESSNGX_ROOT"] = str(root)
        environment["PNGX_FIXTURE_VERSION"] = "0.12.0"
        return environment

    def run_latexmk(self, root, work, environment, *options):
        shutil.copy(root / "latexmkrc", work / "latexmkrc")
        build = subprocess.run(
            ["latexmk", *options, "attachment-integration.tex"],
            cwd=work,
            env=environment,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.assertEqual(build.returncode, 0, build.stdout)

    def assert_attachment_was_included(self, work, output_dir, fixture_pdf):
        calls = (work / "pngx-calls").read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            set(calls),
            {
                "version",
                "PNGX_JSON_ERRORS=true documents versions 1690 --output json",
                f"PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
                f"--file {output_dir}/paperlessngx-cache/1690/1654.pdf",
            },
        )
        self.assertTrue((work / output_dir / "paperlessngx-map.tex").is_file())
        self.assertEqual(
            (work / output_dir / "paperlessngx-cache/1690/1654.pdf").read_bytes(),
            fixture_pdf.read_bytes(),
        )
        text = subprocess.run(
            ["pdftotext", str(work / output_dir / "attachment-integration.pdf"), "-"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        self.assertIn("Host document before attachment.", text)
        self.assertIn("Paperless attachment fixture content.", text)
        self.assertIn("Host document after attachment.", text)

    def test_normal_latexmk_command_downloads_and_includes_attachment(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            fixture_dir = work / "fixture"
            fixture_dir.mkdir()
            fixture_pdf = self.build_fixture_pdf(fixture_dir)
            shutil.copy(root / "testfiles/attachment-integration.tex", work)
            environment = self.build_environment(root, fixture_pdf, work)

            self.run_latexmk(root, work, environment)
            self.assert_attachment_was_included(work, "build", fixture_pdf)

    def test_supported_engines_honor_custom_output_directory(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            fixture_dir = work / "fixture"
            fixture_dir.mkdir()
            fixture_pdf = self.build_fixture_pdf(fixture_dir)

            for engine, option in (
                ("pdflatex", "-pdf"),
                ("lualatex", "-lualatex"),
                ("xelatex", "-xelatex"),
            ):
                with self.subTest(engine=engine):
                    engine_work = work / engine
                    engine_work.mkdir()
                    shutil.copy(
                        root / "testfiles/attachment-integration.tex", engine_work
                    )
                    environment = self.build_environment(
                        root, fixture_pdf, engine_work
                    )
                    self.run_latexmk(
                        root,
                        engine_work,
                        environment,
                        option,
                        "-outdir=artifacts",
                        "-auxdir=artifacts",
                    )
                    self.assert_attachment_was_included(
                        engine_work, "artifacts", fixture_pdf
                    )

    def test_explicit_file_version_is_included_without_creating_lockfile(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            fixture_dir = work / "fixture"
            fixture_dir.mkdir()
            fixture_pdf = self.build_fixture_pdf(fixture_dir)
            (work / "attachment-integration.tex").write_text(
                "\\documentclass{article}\n"
                "\\usepackage{paperlessngx}\n"
                "\\begin{document}\n"
                "\\paperlessattachment[pages=-]{1690}{1654}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            environment = self.build_environment(root, fixture_pdf, work)

            self.run_latexmk(root, work, environment)

            self.assertEqual(
                (work / "pngx-calls").read_text(encoding="utf-8").splitlines(),
                [
                    "version",
                    "PNGX_JSON_ERRORS=true documents versions 1690 --output json",
                    "PNGX_JSON_ERRORS=true documents download 1690 --version 1654 "
                    "--file build/paperlessngx-cache/1690/1654.pdf",
                ],
            )
            self.assertFalse((work / "attachment-integration.paperless.lock").exists())
            text = subprocess.run(
                ["pdftotext", str(work / "build/attachment-integration.pdf"), "-"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            self.assertIn("Paperless attachment fixture content.", text)

    def test_document_without_references_skips_pngx_and_generated_mapping(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            shutil.copy(root / "latexmkrc", work / "latexmkrc")
            (work / "plain.tex").write_text(
                "\\documentclass{article}\n"
                "\\usepackage{paperlessngx}\n"
                "\\begin{document}\nNo attachments.\n\\end{document}\n",
                encoding="utf-8",
            )
            environment = os.environ.copy()
            environment["PATH"] = (
                f"{root / 'testfiles/fixtures/bin'}{os.pathsep}{environment['PATH']}"
            )
            environment["TEXINPUTS"] = (
                f"{root / 'tex'}{os.pathsep}{environment.get('TEXINPUTS', '')}"
            )
            environment["PAPERLESSNGX_ROOT"] = str(root)

            build = subprocess.run(
                ["latexmk", "plain.tex"],
                cwd=work,
                env=environment,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )

            self.assertEqual(build.returncode, 0, build.stdout)
            self.assertTrue((work / "build/plain.pdf").is_file())
            self.assertFalse((work / "build/paperlessngx-map.tex").exists())
            self.assertFalse((work / "build/paperlessngx-cache").exists())
            self.assertFalse((work / "pngx-calls").exists())


if __name__ == "__main__":
    unittest.main()

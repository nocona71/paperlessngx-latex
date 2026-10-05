"""Exercise Paperless API -> pngx -> LaTeX against a real Paperless instance."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from seed_paperless import seed_document


class RealPaperless(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[2]
        cls.base_url = os.environ.get("PAPERLESS_E2E_URL", "http://localhost:8000")
        username = os.environ.get("PAPERLESS_E2E_USERNAME", "paperless")
        password = os.environ.get("PAPERLESS_E2E_PASSWORD", "paperless-test-password")
        timeout = int(os.environ.get("PAPERLESS_E2E_TIMEOUT", "300"))
        cls.tempdir = tempfile.TemporaryDirectory(prefix="paperlessngx-e2e-")
        cls.addClassCleanup(cls.tempdir.cleanup)
        fixture_dir = Path(cls.tempdir.name) / "fixture"
        fixture_dir.mkdir()
        print("Building the PDF fixture...", flush=True)
        fixture_build = subprocess.run(
            [
                "pdflatex",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-output-directory",
                str(fixture_dir),
                str(cls.root / "testfiles/fixtures/attachment.tex"),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if fixture_build.returncode != 0:
            raise RuntimeError(
                "Could not build the E2E PDF fixture:\n"
                f"{fixture_build.stdout}{fixture_build.stderr}"
            )

        cls.document_id, cls.token = seed_document(
            cls.base_url,
            username,
            password,
            fixture_dir / "attachment.pdf",
            timeout,
        )

    def compile_document(self, name, body):
        with tempfile.TemporaryDirectory(prefix=f"paperlessngx-{name}-") as directory:
            work = Path(directory)
            (work / "latexmkrc").write_text(
                (self.root / "latexmkrc").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (work / f"{name}.tex").write_text(
                "\\documentclass{article}\n"
                "\\usepackage{paperlessngx}\n"
                "\\begin{document}\n"
                f"{body}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )

            environment = os.environ.copy()
            environment["PAPERLESSNGX_ROOT"] = str(self.root)
            environment["PNGX_URL"] = self.base_url
            environment["PNGX_TOKEN"] = self.token
            environment["TEXINPUTS"] = (
                f"{self.root / 'tex'}{os.pathsep}{environment.get('TEXINPUTS', '')}"
            )
            build = subprocess.run(
                ["latexmk", f"{name}.tex"],
                cwd=work,
                env=environment,
                check=False,
                capture_output=True,
                text=True,
            )
            output = build.stdout + build.stderr
            text = ""
            if build.returncode == 0:
                text = subprocess.run(
                    ["pdftotext", str(work / f"build/{name}.pdf"), "-"],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout
            return build.returncode, output, text

    def test_all_pages_are_included(self):
        print(
            f"Testing all pages for Paperless document {self.document_id}...",
            flush=True,
        )
        result, output, text = self.compile_document(
            "paperless-e2e-all-pages",
            "Host document before attachment.\n"
            f"\\paperlessattachment[pages=-]{{{self.document_id}}}\n"
            "Host document after attachment.",
        )

        self.assertEqual(result, 0, output)
        for expected in (
            "Host document before attachment.",
            "Paperless attachment fixture content.",
            "Paperless attachment fixture page two.",
            "Paperless attachment fixture page three.",
            "Host document after attachment.",
        ):
            with self.subTest(expected_text=expected):
                self.assertIn(expected, text)

    def test_page_selections_include_only_requested_pages(self):
        selections = (
            ("single-page", "2", (2,), (1, 3)),
            ("contiguous-range", "2-3", (2, 3), (1,)),
            ("disjoint-pages", "{1,3}", (1, 3), (2,)),
        )
        for name, pages, included, excluded in selections:
            with self.subTest(selection=pages):
                print(f"Testing Paperless PDF page selection {pages}...", flush=True)
                result, output, text = self.compile_document(
                    f"paperless-e2e-{name}",
                    f"\\paperlessattachment[pages={pages}]{{{self.document_id}}}",
                )

                self.assertEqual(result, 0, output)
                page_text = {
                    1: "Paperless attachment fixture content.",
                    2: "Paperless attachment fixture page two.",
                    3: "Paperless attachment fixture page three.",
                }
                for page in included:
                    self.assertIn(page_text[page], text)
                for page in excluded:
                    self.assertNotIn(page_text[page], text)

    def test_same_document_can_be_embedded_multiple_times(self):
        print(
            f"Testing repeated embedding of Paperless document {self.document_id}...",
            flush=True,
        )
        result, output, text = self.compile_document(
            "paperless-e2e-repeated-embedding",
            f"\\paperlessattachment[pages=2]{{{self.document_id}}}\n"
            f"\\paperlessattachment[pages=2]{{{self.document_id}}}",
        )

        self.assertEqual(result, 0, output)
        self.assertEqual(text.count("Paperless attachment fixture page two."), 2)

    def test_nonexistent_document_id_fails_clearly(self):
        nonexistent_document_id = 0
        print("Testing a nonexistent Paperless document ID...", flush=True)
        result, output, _ = self.compile_document(
            "paperless-e2e-missing-document",
            f"\\paperlessattachment{{{nonexistent_document_id}}}",
        )

        self.assertNotEqual(result, 0, output)
        self.assertIn(f"document {nonexistent_document_id}", output.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)

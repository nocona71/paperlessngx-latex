"""Validate the CTAN archive, generated TDS layout, and installed package."""

import os
from pathlib import Path
import re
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
                "VERSION",
            ):
                source = root / name
                destination = project / name
                if source.is_dir():
                    shutil.copytree(source, destination)
                else:
                    shutil.copy2(source, destination)

            version_file = (project / "VERSION").read_text(
                encoding="utf-8"
            ).strip()
            version_metadata = re.fullmatch(
                r"([0-9]+\.[0-9]+\.[0-9]+)\s+# x-release-please-version",
                version_file,
            )
            self.assertIsNotNone(version_metadata, version_file)
            package_version = version_metadata.group(1)
            style = (project / "tex/paperlessngx.sty").read_text(
                encoding="utf-8"
            )
            package_metadata = re.search(
                r"\\ProvidesPackage\{paperlessngx\}"
                r"\[(\d{4}/\d{2}/\d{2}) v([0-9]+\.[0-9]+\.[0-9]+) ",
                style,
            )
            self.assertIsNotNone(package_metadata, style)
            self.assertEqual(package_metadata.group(2), package_version)
            self.assertIn("# x-release-please-version", style)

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
                "paperlessngx/minimal.tex",
                "paperlessngx/manual-smoke.tex",
                "paperlessngx/scripts/paperlessngx/paperlessngx.latexmkrc",
                "paperlessngx/scripts/paperlessngx/paperlessngx-compile",
                "paperlessngx/scripts/paperlessngx/paperlessngx-init",
                "paperlessngx/scripts/paperlessngx/paperlessngx-uninit",
                "paperlessngx/scripts/paperlessngx/paperlessngx-resolve",
            }
            with zipfile.ZipFile(ctan_archive) as archive:
                ctan_files = set(archive.namelist())
                shipped_license = archive.read("paperlessngx/LICENSE").decode(
                    "utf-8"
                )
                shipped_manual = archive.read(
                    "paperlessngx/paperlessngx-doc.tex"
                ).decode("utf-8")
            self.assertEqual(ctan_files, expected_ctan_files)
            self.assertEqual(
                shipped_license, (project / "LICENSE").read_text(encoding="utf-8")
            )
            self.assertIn("The LaTeX Project Public License", shipped_license)
            self.assertIn("CONDITIONS ON DISTRIBUTION AND MODIFICATION", shipped_license)
            self.assertIn("NO WARRANTY", shipped_license)
            self.assertIn("MAINTENANCE OF THE WORK", shipped_license)
            self.assertGreater(len(shipped_license), 18000)
            self.assertTrue(
                " ".join(shipped_license.split()).endswith(
                    "entitled to make reasonable conjectures as to which files "
                    "comprise the Work."
                )
            )
            for required_section in (
                "Requirements and installation",
                "Including an attachment",
                "Reproducible builds",
                "Troubleshooting",
                "Uninstalling",
                "Maintainer, support, and license",
            ):
                self.assertIn(required_section, shipped_manual)
            self.assertIn(f"Version {package_version}", shipped_manual)
            self.assertIn("# x-release-please-version", shipped_manual)
            self.assertIn(
                "https://github.com/nocona71/paperlessngx-latex/issues",
                shipped_manual,
            )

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
                        "scripts/paperlessngx/paperlessngx-compile",
                        "scripts/paperlessngx/paperlessngx-init",
                        "scripts/paperlessngx/paperlessngx-uninit",
                        "scripts/paperlessngx/paperlessngx-resolve",
                        "doc/latex/paperlessngx/README.md",
                        "doc/latex/paperlessngx/LICENSE",
                        "doc/latex/paperlessngx/paperlessngx-doc.pdf",
                        "doc/latex/paperlessngx/minimal.tex",
                        "doc/latex/paperlessngx/manual-smoke.tex",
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

            fixture_dir = Path(directory) / "fixture"
            fixture_dir.mkdir()
            subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-output-directory",
                    str(fixture_dir),
                    str(project / "testfiles/fixtures/attachment.tex"),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            package_smoke = Path(directory) / "package-smoke"
            package_smoke.mkdir()
            (package_smoke / "package-smoke.tex").write_text(
                "\\documentclass{article}\n"
                "\\usepackage{paperlessngx}\n"
                "\\begin{document}\n"
                "Before.\n"
                "\\paperlessattachment{1690}\n"
                "After.\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            environment["PATH"] = (
                f"{project / 'testfiles/fixtures/bin'}"
                f"{os.pathsep}{environment['PATH']}"
            )
            environment["PAPERLESSNGX_FIXTURE_PDF"] = str(
                fixture_dir / "attachment.pdf"
            )
            environment["PNGX_CALL_LOG"] = str(package_smoke / "pngx-calls")
            environment["PNGX_FIXTURE_VERSION"] = "0.11.1"
            environment.pop("PAPERLESSNGX_ROOT", None)
            unbootstrapped = Path(directory) / "unbootstrapped"
            unbootstrapped.mkdir()
            (unbootstrapped / "unbootstrapped.tex").write_text(
                "\\documentclass{article}\n"
                "\\usepackage{paperlessngx}\n"
                "\\begin{document}\n"
                "\\paperlessattachment{1690}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            isolated_home = Path(directory) / "empty-home"
            isolated_home.mkdir()
            unbootstrapped_environment = environment.copy()
            unbootstrapped_environment["HOME"] = str(isolated_home)
            unbootstrapped_environment["PNGX_CALL_LOG"] = str(
                unbootstrapped / "pngx-calls"
            )
            unbootstrapped_build = subprocess.run(
                [
                    "latexmk",
                    "-g",
                    "-pdf",
                    "-outdir=build",
                    "-auxdir=build",
                    "unbootstrapped.tex",
                ],
                cwd=unbootstrapped,
                check=False,
                capture_output=True,
                text=True,
                env=unbootstrapped_environment,
            )
            unbootstrapped_output = (
                unbootstrapped_build.stdout + unbootstrapped_build.stderr
            )
            self.assertNotEqual(unbootstrapped_build.returncode, 0)
            self.assertIn("No local file was resolved", unbootstrapped_output)
            self.assertIn("paperlessngx-init", unbootstrapped_output)
            self.assertFalse((unbootstrapped / "pngx-calls").exists())
            self.assertFalse(
                (unbootstrapped / "build/paperlessngx-map.tex").exists()
            )

            setup_helper = subprocess.run(
                [
                    "kpsewhich",
                    "--format=texmfscripts",
                    "paperlessngx-init",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=environment,
            ).stdout.strip()
            self.assertTrue(setup_helper)
            setup = subprocess.run(
                ["perl", setup_helper],
                cwd=package_smoke,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(setup.returncode, 0, setup.stdout + setup.stderr)
            project_rc = package_smoke / "latexmkrc"
            self.assertTrue(project_rc.is_file())
            configured_rc = project_rc.read_text(encoding="utf-8")
            self.assertIn("# BEGIN paperlessngx latexmk hook", configured_rc)
            self.assertIn(
                "require $paperlessngx_latexmkrc if $paperlessngx_latexmkrc;",
                configured_rc,
            )

            existing_project = Path(directory) / "existing-project"
            existing_project.mkdir()
            existing_rc = existing_project / "latexmkrc"
            existing_rc.write_text(
                "# Existing project configuration.\n",
                encoding="utf-8",
            )
            existing_setup = subprocess.run(
                ["perl", setup_helper],
                cwd=existing_project,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(
                existing_setup.returncode,
                0,
                existing_setup.stdout + existing_setup.stderr,
            )
            existing_configured_rc = existing_rc.read_text(encoding="utf-8")
            self.assertTrue(
                existing_configured_rc.startswith(
                    "# Existing project configuration.\n"
                )
            )
            setup_again = subprocess.run(
                ["perl", setup_helper],
                cwd=existing_project,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(
                setup_again.returncode,
                0,
                setup_again.stdout + setup_again.stderr,
            )
            self.assertEqual(
                existing_rc.read_text(encoding="utf-8"),
                existing_configured_rc,
            )

            old_hook_project = Path(directory) / "old-hook-project"
            old_hook_project.mkdir()
            old_hook_rc = old_hook_project / "latexmkrc"
            old_hook_rc.write_text(
                "# Existing project configuration.\n"
                "# BEGIN paperlessngx latexmk hook\n"
                "my $paperlessngx_latexmkrc\n"
                "  = `kpsewhich --format=texmfscripts paperlessngx.latexmkrc`;\n"
                "my $paperlessngx_kpsewhich_status = $?;\n"
                "chomp $paperlessngx_latexmkrc;\n"
                "die \"paperlessngx: cannot locate the installed latexmk "
                "configuration\\n\"\n"
                "  if $paperlessngx_kpsewhich_status != 0 "
                "|| !$paperlessngx_latexmkrc;\n"
                "require $paperlessngx_latexmkrc;\n"
                "# END paperlessngx latexmk hook\n",
                encoding="utf-8",
            )
            upgrade = subprocess.run(
                ["perl", setup_helper],
                cwd=old_hook_project,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(upgrade.returncode, 0, upgrade.stdout + upgrade.stderr)
            upgraded_rc = old_hook_rc.read_text(encoding="utf-8")
            self.assertTrue(
                upgraded_rc.startswith("# Existing project configuration.\n")
            )
            self.assertIn(
                "require $paperlessngx_latexmkrc if $paperlessngx_latexmkrc;",
                upgraded_rc,
            )
            self.assertEqual(upgraded_rc.count("# BEGIN paperlessngx latexmk hook"), 1)

            package_build = subprocess.run(
                [
                    "latexmk",
                    "package-smoke.tex",
                ],
                cwd=package_smoke,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(
                package_build.returncode,
                0,
                package_build.stdout + package_build.stderr,
            )
            self.assertTrue(
                (package_smoke / "build/paperlessngx-map.tex").is_file()
            )
            attached_text = subprocess.run(
                [
                    "pdftotext",
                    str(package_smoke / "build/package-smoke.pdf"),
                    "-",
                ],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            self.assertIn("Before.", attached_text)
            self.assertIn("Paperless attachment fixture content.", attached_text)
            self.assertIn("After.", attached_text)

            missing_config_bin = Path(directory) / "missing-config-bin"
            missing_config_bin.mkdir()
            kpsewhich_stub = missing_config_bin / "kpsewhich"
            kpsewhich_stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            kpsewhich_stub.chmod(0o755)
            uninstalled_environment = environment.copy()
            uninstalled_environment["HOME"] = str(isolated_home)
            uninstalled_environment["PATH"] = (
                f"{missing_config_bin}{os.pathsep}{environment['PATH']}"
            )
            uninstalled_rc_load = subprocess.run(
                ["latexmk", "-C", "package-smoke.tex"],
                cwd=package_smoke,
                check=False,
                capture_output=True,
                text=True,
                env=uninstalled_environment,
            )
            uninstalled_output = (
                uninstalled_rc_load.stdout + uninstalled_rc_load.stderr
            )
            self.assertEqual(
                uninstalled_rc_load.returncode,
                0,
                uninstalled_output,
            )
            self.assertIn("latexmkrc", uninstalled_output)

            teardown_helper = subprocess.run(
                [
                    "kpsewhich",
                    "--format=texmfscripts",
                    "paperlessngx-uninit",
                ],
                check=True,
                capture_output=True,
                text=True,
                env=environment,
            ).stdout.strip()
            self.assertTrue(teardown_helper)

            cleanup_project = Path(directory) / "cleanup-project"
            cleanup_project.mkdir()
            cleanup_setup = subprocess.run(
                ["perl", setup_helper],
                cwd=cleanup_project,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(
                cleanup_setup.returncode,
                0,
                cleanup_setup.stdout + cleanup_setup.stderr,
            )
            cleanup = subprocess.run(
                ["perl", teardown_helper],
                cwd=cleanup_project,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(cleanup.returncode, 0, cleanup.stdout + cleanup.stderr)
            self.assertFalse((cleanup_project / "latexmkrc").exists())

            preserved_config = Path(directory) / "preserved-config"
            preserved_config.mkdir()
            preserved_rc = preserved_config / "latexmkrc"
            original_config = "# Preserve project settings.\n"
            preserved_rc.write_text(original_config, encoding="utf-8")
            preserved_setup = subprocess.run(
                ["perl", setup_helper],
                cwd=preserved_config,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(
                preserved_setup.returncode,
                0,
                preserved_setup.stdout + preserved_setup.stderr,
            )
            preserved_cleanup = subprocess.run(
                ["perl", teardown_helper],
                cwd=preserved_config,
                check=False,
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(
                preserved_cleanup.returncode,
                0,
                preserved_cleanup.stdout + preserved_cleanup.stderr,
            )
            self.assertEqual(
                preserved_rc.read_text(encoding="utf-8"),
                original_config,
            )


if __name__ == "__main__":
    unittest.main()

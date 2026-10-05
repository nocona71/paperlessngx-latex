# Changelog

## [1.4.0](https://github.com/nocona71/paperlessngx-latex/compare/paperlessngx-v1.3.0...paperlessngx-v1.4.0) (2026-10-05)


### Features

* prepare for CTAN submission with versioning and documentation updates ([#30](https://github.com/nocona71/paperlessngx-latex/issues/30)) ([b0c8225](https://github.com/nocona71/paperlessngx-latex/commit/b0c8225f3a9f755b0d270440cb379e1a3fd17a9b)), closes [#15](https://github.com/nocona71/paperlessngx-latex/issues/15)

## [1.3.0](https://github.com/nocona71/paperlessngx-latex/compare/paperlessngx-v1.2.0...paperlessngx-v1.3.0) (2026-10-05)


### Features

* add de-bootstrap helper for safe package uninstallation ([#27](https://github.com/nocona71/paperlessngx-latex/issues/27)) ([c89e556](https://github.com/nocona71/paperlessngx-latex/commit/c89e556ad98aadab72454c9efe452e16e565256b))

## [1.2.0](https://github.com/nocona71/paperlessngx-latex/compare/paperlessngx-v1.1.0...paperlessngx-v1.2.0) (2026-10-05)


### Features

* make the CTAN package self-contained ([#25](https://github.com/nocona71/paperlessngx-latex/issues/25)) ([eb1dc9d](https://github.com/nocona71/paperlessngx-latex/commit/eb1dc9da5aaed411a3cfca38417b4ed7b28a8b56))

## [1.1.0](https://github.com/nocona71/paperlessngx-latex/compare/paperlessngx-v1.0.0...paperlessngx-v1.1.0) (2026-10-05)


### Features

* add CTAN release workflow and integrate with Release Please for versioned asset management ([#22](https://github.com/nocona71/paperlessngx-latex/issues/22)) ([06eb233](https://github.com/nocona71/paperlessngx-latex/commit/06eb233c799935420e1da34ad5c8639e97595479))

## 1.0.0 (2026-10-05)


### Features

* add CTAN packaging validation and update build scripts ([#18](https://github.com/nocona71/paperlessngx-latex/issues/18)) ([e59d5e0](https://github.com/nocona71/paperlessngx-latex/commit/e59d5e05af4c6421f6b38751b7dae0fcd81fc5d1)), closes [#12](https://github.com/nocona71/paperlessngx-latex/issues/12)
* add release automation with Release Please for versioning and changelog management ([c8a1b67](https://github.com/nocona71/paperlessngx-latex/commit/c8a1b6739af787bca008316a0e7feec7a4d32868)), closes [#13](https://github.com/nocona71/paperlessngx-latex/issues/13)
* define minimum pngx version and resolver process contract ([df26b30](https://github.com/nocona71/paperlessngx-latex/commit/df26b3011caac94a154fbda4692a8aaf11898892))
* enhance attachment handling and output directory configuration ([f37f381](https://github.com/nocona71/paperlessngx-latex/commit/f37f3810b85ff92fa745c03053721e7215b3cb3a)), closes [#4](https://github.com/nocona71/paperlessngx-latex/issues/4)
* enhance development environment setup and add manual smoke test documentation ([46369ee](https://github.com/nocona71/paperlessngx-latex/commit/46369ee8b75cf15719c929eb0957749a4c4358ac)), closes [#5](https://github.com/nocona71/paperlessngx-latex/issues/5)
* enhance pngx fixture error handling for missing documents and download failures ([#16](https://github.com/nocona71/paperlessngx-latex/issues/16)) ([4a6cb28](https://github.com/nocona71/paperlessngx-latex/commit/4a6cb28fdf4cb6c458a9bffc342db60bdb6bfe44)), closes [#3](https://github.com/nocona71/paperlessngx-latex/issues/3)
* enhance pngx integration with improved error handling and validation for document downloads ([#19](https://github.com/nocona71/paperlessngx-latex/issues/19)) ([83fdd99](https://github.com/nocona71/paperlessngx-latex/commit/83fdd99a00f3c87aa0a80dc4d3bc4c5cee98b9f3)), closes [#11](https://github.com/nocona71/paperlessngx-latex/issues/11)

## Changelog

All notable changes to this project will be documented here.

## Unreleased

- Add a de-bootstrap helper to remove project-local latexmk hooks before package
  uninstall.
- Keep project latexmk hooks harmless when the package configuration is
  uninstalled, and upgrade previously generated hooks on bootstrap reruns.
- Add a packaged per-project bootstrap so installed users can build with
  ordinary `latexmk` without manually selecting the package RC file.
- Add explicit Paperless file-version attachments, implicit source-adjacent
  version lockfiles and integrity-checked version-keyed cache reuse.
- Add release automation via conventional commits + Release Please for versioning,
  changelog generation and GitHub tag/release management.
- Implement current-document attachment resolution through `pngx` and `latexmk`,
  with disposable downloaded PDFs, a generated map, and fixture-backed
  end-to-end coverage.
- Define and enforce the minimum `pngx` version and resolver process contract.
- Document development installation and a manual real-server smoke test.
- Bootstrap repository structure, development environment, architecture decisions and initial roadmap.

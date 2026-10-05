# Changelog

All notable changes to this project will be documented here.

## Unreleased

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

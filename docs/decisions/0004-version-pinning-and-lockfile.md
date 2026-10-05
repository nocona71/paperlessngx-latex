# 0004: Pin implicit document references in a source-adjacent lockfile

- Status: Implemented
- Date: 2026-10-04

## Context

A reference such as `\paperlessattachment{1339}` is convenient but the current
file associated with document 1339 may change later. Rebuilding an archived
LaTeX source must not silently attach different content.

## Decision

An implicit document reference resolves the current Paperless file version once
and records the document ID, version ID, original checksum and archive
checksum in a source-adjacent version-2 JSON lockfile such as:

```text
brief.paperless.lock
```

An explicit version reference bypasses implicit version selection and lockfile
updates.

## Consequences

The lockfile is persistent source metadata and should normally be archived or
version controlled. The build cache remains disposable and is keyed by
document/version; it cannot change the selected Paperless file version.

When only a pngx release without version support is available, unversioned
references use the current-PDF checksum lock described in
[decision 0007](0007-current-pdf-compatibility.md). That reduced mode cannot
restore a historical PDF if the disposable cache is lost after the document
changes.

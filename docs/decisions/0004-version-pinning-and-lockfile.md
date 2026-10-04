# 0004: Pin implicit document references in a source-adjacent lockfile

- Status: Accepted
- Date: 2026-10-04

## Context

A reference such as `\paperlessattachment{1339}` is convenient but the current
file associated with document 1339 may change later. Rebuilding an archived
LaTeX source must not silently attach different content.

## Decision

After version-aware support exists, an implicit document reference resolves the
current Paperless file version once and records at least the document ID,
version ID and checksum in a source-adjacent lockfile such as:

```text
brief.paperless.lock
```

An explicit version reference bypasses implicit version selection.

## Consequences

The lockfile is persistent source metadata and should normally be archived or
version controlled. Locking is intentionally deferred until after the P0
end-to-end MVP, which initially uses current documents only.

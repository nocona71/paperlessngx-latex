# 0005: Treat downloaded Paperless files as a disposable cache

- Status: Accepted
- Date: 2026-10-04

## Context

Downloaded PDFs are needed locally for TeX, but their local path is not a stable
historical identity.

## Decision

Use an XDG-style disposable cache, conceptually:

```text
~/.cache/paperlessngx/<document-id>/<version-id>.pdf
```

For the versionless MVP, the exact temporary/cache filename may be simpler.
Once versioning exists, the authoritative identity is Paperless document ID +
version ID + checksum.

## Consequences

Deleting the cache must not destroy persistent project state. Reproducibility
must rely on the lockfile and Paperless version retention/backups, not on the
cache directory.

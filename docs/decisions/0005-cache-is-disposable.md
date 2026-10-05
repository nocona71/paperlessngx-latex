# 0005: Treat downloaded Paperless files as a disposable cache

- Status: Accepted
- Date: 2026-10-04

## Context

Downloaded PDFs are needed locally for TeX, but their local path is not a stable
historical identity.

## Decision

Use a build-directory-scoped disposable cache:

```text
build/paperlessngx-cache/<document-id>/<version-id>.pdf
```

Each cached PDF has a SHA-256 sidecar to detect local corruption. The sidecar
is not a substitute for the Paperless version checksum stored in the lockfile.
The authoritative Paperless identity is document ID + version ID + checksum.

## Consequences

Deleting the cache must not destroy persistent project state. Reproducibility
must rely on the lockfile and Paperless version retention/backups, not on the
cache directory.

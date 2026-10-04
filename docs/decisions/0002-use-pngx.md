# 0002: Use pngx as the Paperless-ngx CLI boundary

- Status: Accepted
- Date: 2026-10-04

## Context

The project needs authenticated Paperless-ngx access, document download and
machine-readable output. Implementing those concerns again would duplicate a
general Paperless client and enlarge the CTAN package's runtime surface.

`lukasmalkmus/pngx` provides a cross-platform Rust CLI, configuration/authentication,
JSON/NDJSON output, structured errors and active development.

At the time of this decision, `pngx` does not yet expose the Paperless-ngx 3.x
file-version functionality required for reproducible version pinning.

## Decision

Use `pngx` as the external Paperless-ngx integration boundary.

The P0 MVP will use the existing current-document download capability. Exact
Paperless file-version support should preferably be added upstream to `pngx`
rather than implemented as a private REST path in this repository.

## Consequences

- No Python runtime is required by `paperlessngx` itself.
- Authentication remains outside the LaTeX package.
- The minimum supported CLI version and resolver process contract are defined
  in [pngx-contract.md](../pngx-contract.md).
- Tests fake `pngx` at the executable/process boundary.

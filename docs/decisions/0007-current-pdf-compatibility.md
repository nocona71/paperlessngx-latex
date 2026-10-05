# 0007: Pin current PDF content when pngx lacks version support

- Status: Accepted
- Date: 2026-10-05

## Context

pngx 0.11.x can download the current archived PDF but cannot identify or
download a historical file version. Blocking all attachment builds until
version support is released would prevent using the existing download command.

## Decision

For unversioned references, the resolver supports current-file downloads with
pngx 0.11.1 and later. On the first build it stores the downloaded PDF's
SHA-256 in lockfile format 3 and reuses the cached PDF on subsequent builds.
If the cache is missing or invalid, the resolver downloads the current file
and verifies that its SHA-256 still matches the lock. If it differs, the build
fails instead of silently using different content.

Explicit file-version references and restoration of historical versions
require pngx 0.12.0 or later.

## Consequences

The source lock pins the PDF content, but the disposable cache may be the only
remaining copy of that content until pngx can fetch historical versions. Users
should preserve the cached PDF if the Paperless document may change before
version support is available.

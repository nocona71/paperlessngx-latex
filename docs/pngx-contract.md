# Resolver-to-pngx process contract

The resolver uses `pngx` as the sole Paperless-ngx integration boundary.
Unversioned attachments require **pngx 0.11.1 or later**. Explicit file-version
references require **pngx 0.12.0 or later** with file-version support; these
version-aware commands also require a Paperless-ngx 3.0.0 or later server.

## Resolving unpinned references

For all distinct unpinned document IDs without lockfile entries, the resolver
fetches version metadata in one process invocation:

```sh
PNGX_JSON_ERRORS=true pngx documents versions 1339 1440 --output json
```

The command returns a JSON array grouped by requested ID:

```json
[
  {
    "document_id": 1339,
    "versions": [
      {
        "id": 1654,
        "checksum": "Paperless checksum",
        "archive_checksum": "Paperless archive checksum",
        "is_current": true
      }
    ]
  }
]
```

The resolver selects the unique `is_current` version. `checksum` covers the
original file and `archive_checksum` covers the OCR-processed archive; the
archive checksum can be `null` when no archive exists. The resolver verifies
the downloaded archived PDF against `archive_checksum`, falling back to
`checksum` when the archive is absent. Checksums must be SHA-256 hex digests;
unrecognized or malformed values fail closed. It fails if the response does
not contain exactly one current version with an ID and valid checksums for
every requested document. `pngx` owns the Paperless API and authentication
details.

## Current-PDF compatibility mode

With pngx 0.11.x, the resolver cannot ask Paperless for a historical file
version. For an unversioned reference, it instead downloads the current
archived PDF:

```sh
PNGX_JSON_ERRORS=true pngx documents download 1339 \
  --file build/paperlessngx-cache/1339/current.pdf
```

The resolver records the downloaded PDF's SHA-256 in lockfile format 3 and
reuses that exact cached snapshot on later builds. If the cache is missing or
corrupt, it downloads the current PDF again and compares the bytes with the
locked SHA-256. If the Paperless document has since changed, the build fails;
pngx 0.11.x cannot restore the prior file. Keep the cached PDF to retain that
snapshot. Explicit file-version references are not supported in this
compatibility mode.

## Versioned download

Each missing/invalid cache entry is downloaded separately because `--file` is
only supported for one document ID:

```sh
PNGX_JSON_ERRORS=true pngx documents download 1339 \
  --version 1654 --file build/paperlessngx-cache/1339/1654.pdf
```

Without `--original`, `pngx` downloads the archived PDF, preserving the
package's existing PDF-inclusion behavior. The resolver validates the PDF
header and final `%%EOF` marker. It then writes a SHA-256 sidecar to detect
local cache corruption. The Paperless archive checksum is compared with
downloaded bytes; the original checksum is used only when Paperless reports no
archive checksum and serves the original file instead.

## Lockfile and cache

An unversioned reference is pinned on first build in a source-adjacent
`<root-name>.paperless.lock` JSON file. Version-2 entries contain the document
ID, exact version ID, original checksum and archive checksum. The lockfile is
persistent source metadata and should be version controlled or archived.
Current-PDF compatibility mode uses lockfile format 3 entries containing the
downloaded PDF's SHA-256. A later build uses the locked version or content
snapshot and never silently upgrades it.

The disposable cache is keyed by document and version under the build
directory. A cached PDF is reused only if it passes PDF validation and its
sidecar digest matches. Missing or corrupt cache files are downloaded again
using the locked version. Cache deletion does not remove or update the
lockfile. For format-3 snapshots, re-downloading the current file must match
the locked content hash or the build fails.

Explicit syntax, for example `\paperlessattachment[pages=1-2]{1339}{1654}`,
downloads the exact version and does not create or modify a lock entry.

## Errors and incremental builds

- The resolver checks the `pngx` version only when it needs to invoke `pngx`.
  If every requested file has a valid local cache, a repeat build makes no
  `pngx` calls.
- `PNGX_JSON_ERRORS=true` passes structured `pngx` errors through on stderr.
  Resolver context is added for version-list and download failures without
  attempting to duplicate `pngx`'s error taxonomy.
- A missing `pngx`, unparseable/failed version probe, malformed metadata or
  unsupported CLI version fails explicitly. Versioned locks and explicit
  version references never fall back to downloading the current file.
- Missing or invalid PDFs are rejected before the generated map is replaced.
- If the generated map is missing or does not define a requested document or
  version, the LaTeX package raises a `PackageError` directing the user to
  build with `latexmk`.

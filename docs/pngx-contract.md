# Resolver-to-pngx process contract

The resolver uses `pngx` as the sole Paperless-ngx integration boundary. It
requires **pngx 0.12.0 or later**, with Paperless document-version support.
The version-aware commands require a Paperless-ngx 3.0.0 or later server.
The `pngx` feature release is still pending upstream; the fixture tests cover
the expected CLI contract, but a real Paperless build requires that release.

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
persistent source metadata and should be version controlled or archived. A
later build uses the locked version and never silently upgrades it.

The disposable cache is keyed by document and version under the build
directory. A cached PDF is reused only if it passes PDF validation and its
sidecar digest matches. Missing or corrupt cache files are downloaded again
using the locked version. Cache deletion does not remove or update the
lockfile.

Explicit syntax, for example `\paperlessattachment[pages=1-2]{1339}{1654}`,
downloads the exact version and does not create or modify a lock entry.

## Errors and incremental builds

- The resolver checks the `pngx` version only when it needs to invoke `pngx`.
  If every requested version has a valid local cache, a repeat build makes no
  `pngx` calls.
- `PNGX_JSON_ERRORS=true` passes structured `pngx` errors through on stderr.
  Resolver context is added for version-list and download failures without
  attempting to duplicate `pngx`'s error taxonomy.
- A missing `pngx`, unparseable/failed version probe, malformed metadata or
  unsupported CLI version fails explicitly; it never falls back to a current
  unversioned download.
- Missing or invalid PDFs are rejected before the generated map is replaced.
- If the generated map is missing or does not define a requested document or
  version, the LaTeX package raises a `PackageError` directing the user to
  build with `latexmk`.

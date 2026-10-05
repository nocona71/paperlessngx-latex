# Architecture

## Responsibility split

```text
LaTeX source
   |
   | references Paperless document IDs
   v
paperlessngx resolver / latexmk integration
   |
   | stable machine-readable CLI contract
   v
pngx
   |
   | Paperless-ngx REST API
   v
Paperless-ngx
```

The latexmk compiler wrapper invokes the resolver before each TeX engine run.
The resolver scans the root source and its `\input`/`\include` files, obtains
version metadata for newly referenced documents through `pngx`, and records
the selected versions in a source-adjacent `*.paperless.lock` file. It
downloads missing or invalid cached PDFs by exact version and writes the
generated mapping and version-keyed cache below latexmk's configured auxiliary
directory (default `build/`). `paperlessngx.sty` consumes only that local
mapping and the local files.

The `latexmkrc` project configuration enables this flow with a normal
`latexmk document.tex` command. TeX itself does not access the network, start
processes, or require shell escape. When there are no attachment references,
the resolver exits without invoking `pngx` or creating Paperless cache/map
files. Set latexmk's output and auxiliary directories together when relocating
the build products.

## State model

Source-controlled state:

- LaTeX source
- `*.paperless.lock` file containing format version, document IDs, selected
  file-version IDs, original checksums and archive checksums

Generated state:

- document-ID to local-file mapping
- TeX build outputs

Disposable cache:

- downloaded Paperless document files keyed by document and version ID
- SHA-256 sidecars used to detect local cache corruption

## Version model

An unversioned reference resolves the current Paperless file version once and
persists the selected file identity in the source-adjacent lockfile. Explicit
version references bypass the lockfile. Lockfile format version 2 is JSON:

```json
{
  "format_version": 2,
  "documents": {
    "1339": {
      "version_id": "1654",
      "checksum": "<original checksum>",
      "archive_checksum": "<archive checksum or null>"
    }
  }
}
```

The cache is not authoritative for version identity. It is reused only when
its PDF structure is valid and its local SHA-256 sidecar matches the file.
New archived downloads are also checked against Paperless's archive checksum
(or the original checksum when the version has no archive), which is retained
in the lockfile.

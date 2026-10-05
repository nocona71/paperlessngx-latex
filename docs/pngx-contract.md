# Resolver-to-pngx process contract

The resolver uses `pngx` as the sole Paperless-ngx integration boundary. The
minimum supported CLI version is **0.11.1**.

## Invocation

For each distinct document ID referenced by the TeX source, the resolver runs:

```sh
PNGX_JSON_ERRORS=true pngx documents download <document-id> \
  --file build/paperlessngx-cache/<document-id>.pdf
```

The resolver checks `pngx --version` once per build that contains attachments
and rejects versions older than 0.11.1. It invokes the download command once per
distinct ID. The `--file` option is used only with one ID, as required by the
CLI. The output path is relative to the build's working directory; an existing
target is removed before download so a failed command cannot reuse stale bytes.

`pngx` retains ownership of Paperless URL, credentials, authentication and HTTP
behavior. Configure it separately with `pngx auth login` or its documented
environment/configuration options.

## Result and error handling

- Exit status `0` is accepted only if the requested path exists and begins with
  the `%PDF-` signature. A successful command with missing or invalid output
  is a resolver error.
- A nonzero `pngx` exit status is returned by the resolver. The resolver's
  contextual message is added to stderr; the structured JSON error emitted by
  `pngx` on stderr is passed through unchanged. `PNGX_JSON_ERRORS=true` enables
  that machine-readable format, with `error` and `code` fields, without parsing
  or duplicating `pngx`'s error taxonomy. The contextual message recommends
  checking `pngx auth status`/`pngx auth login` and verifying access to the
  requested document.
- If `pngx` is unavailable, the resolver exits `127` and reports the required
  version and `pngx auth login` setup.
- An unparseable or failed version probe, or an unsupported old version, fails
  before any document download is attempted.
- A download must start with `%PDF-` and end with a PDF `%%EOF` marker (allowing
  trailing PDF whitespace). Invalid or incomplete downloads are rejected before
  a map is generated.
- Explicit file-version arguments and lockfiles are not supported by the
  current-document MVP. The resolver rejects numeric explicit-version syntax
  before invoking `pngx`; the LaTeX package also reports an actionable package
  error if such an argument reaches TeX.
- If the generated map is missing or does not define a requested document, the
  LaTeX package raises a `PackageError` that directs users to build with
  `latexmk` and check the resolver setup.

Successful downloads are mapped by document ID in the generated
`build/paperlessngx-map.tex`; both the mapping and cached PDFs are disposable
build output.

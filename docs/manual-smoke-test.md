# Manual Paperless-ngx smoke test

This opt-in test checks the integration against a real Paperless-ngx instance.
It is not part of `make check` or CI; routine tests use the fake `pngx` process
and need no Paperless server or credentials.

## Prerequisites

- A reachable Paperless-ngx server.
- `pngx` 0.11.1 or later on `PATH`.
- A Paperless document ID that your account can download and whose archived
  document is a PDF.
- The repository's LaTeX dependencies (`make check` can verify these).

## Configure

From the repository root:

```sh
cp .env.example .env
```

Edit `.env` with your server URL and the accessible document ID. `.env` is
ignored by Git. Keep API tokens out of this file; `pngx` owns credential storage.
Load the two non-secret settings in the current shell and log in:

```sh
set -a
. ./.env
set +a

pngx auth login
pngx auth status
```

Enter the Paperless server URL and API token when prompted. Supplying only
`--url` switches this command to non-interactive mode, which requires both
`--url` and `--token`; omitting both avoids placing the token in shell history.
`pngx auth status` should confirm that the configured server is reachable.

In the repository Dev Container, `pngx` stores this configuration under
`/home/vscode/.config/pngx`, backed by a dedicated named volume so it persists
across container rebuilds. Outside the Dev Container, `pngx` uses its normal
user configuration directory.

## Install and build

Install the development copy of the LaTeX package into your TeX user tree:

```sh
make install
```

Edit [doc/examples/manual-smoke.tex](../doc/examples/manual-smoke.tex) and
replace `1339` with the ID from `.env`. Then build using the repository's
latexmk integration:

```sh
PAPERLESSNGX_ROOT="$PWD" latexmk \
  -outdir=build/smoke -auxdir=build/smoke \
  doc/examples/manual-smoke.tex
```

Open `build/smoke/manual-smoke.pdf`. It should contain the host text followed
by the Paperless PDF. The downloaded document and transient mapping are in:

- `build/smoke/paperlessngx-cache/<document-id>.pdf`
- `build/smoke/paperlessngx-map.tex`

These files are disposable. The document is downloaded again on the next build.
Remove generated files with `make clean` when finished.

## Troubleshooting

- **`pngx` missing or too old:** install pngx 0.11.1 or later and ensure it is
  on `PATH`; check with `pngx --version`.
- **Authentication or server error:** run `pngx auth status`, then repeat
  `pngx auth login --url "$PNGX_URL"`. Confirm the URL is reachable from this
  machine and that the token has document read/download access.
- **Document not found:** check that the ID is correct and visible to the
  configured account.
- **Download succeeds but PDF inclusion fails:** choose a document whose
  archived file is a valid PDF, and inspect the resolver diagnostics in the
  terminal output.

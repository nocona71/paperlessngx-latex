# Manual Paperless-ngx smoke test

This opt-in test checks the integration against a real Paperless-ngx instance.
It is not part of `make check` or CI; routine tests use the fake `pngx` process
and need no Paperless server or credentials.

## Prerequisites

- A reachable Paperless-ngx server.
- `pngx` 0.11.1 or later on `PATH`; use 0.12.0 or later for explicit
  file-version references.
- A Paperless document ID that your account can download and whose archived
  document is a PDF.
- The repository's LaTeX dependencies (`make check` can verify these).

## Configure

Log in to the Paperless-ngx server and verify the connection:

```sh
pngx auth login
pngx auth status
```

Enter the server URL and API token when prompted. The token is stored by `pngx`;
do not put it in a project `.env` file or on the command line. The status
command should confirm that the configured server is reachable.

In the repository Dev Container, `pngx` stores this configuration under
`/home/vscode/.config/pngx`, backed by a dedicated named volume so it persists
across container rebuilds. Outside the Dev Container, `pngx` uses its normal
user configuration directory.

## Install and build

Install the development copy of the LaTeX package into your TeX user tree:

```sh
make install
```

Build [doc/examples/manual-smoke.tex](../doc/examples/manual-smoke.tex) using
the repository's latexmk integration:

```sh
PAPERLESSNGX_ROOT="$PWD" latexmk \
  -outdir=build/smoke -auxdir=build/smoke \
  doc/examples/manual-smoke.tex
```

Open `build/smoke/manual-smoke.pdf`. It should contain the host text followed
by the Paperless PDF. The downloaded document and transient mapping are in:

- `build/smoke/paperlessngx-cache/<document-id>/<version-id>.pdf`
- `build/smoke/paperlessngx-map.tex`
- `doc/examples/manual-smoke.paperless.lock`

The cache and mapping are disposable. The source-adjacent lockfile is
persistent; keep or remove it as appropriate. A valid cache is reused on the
next build. Remove generated files with `make clean` when finished.

## Troubleshooting

- **`pngx` missing or too old:** install pngx 0.11.1 or later and ensure it is
  on `PATH`; explicit file-version references require 0.12.0 or later. Check
  with `pngx --version`.
- **Authentication or server error:** run `pngx auth status`, then repeat
  `pngx auth login`. Confirm the server URL is reachable from this machine and
  that the token has document read/download access.
- **Document not found:** check that the ID is correct and visible to the
  configured account.
- **Download succeeds but PDF inclusion fails:** choose a document whose
  archived file is a valid PDF, and inspect the resolver diagnostics in the
  terminal output.

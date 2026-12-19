# Real Paperless-ngx end-to-end tests

The E2E suite exercises the integration boundary that unit and fixture-backed
tests cannot: a real Paperless-ngx server, the `pngx` executable, the package's
`latexmk` resolver hook, and the PDF produced by LaTeX.

## Development services

The VS Code devcontainer uses `.devcontainer/compose.yml` to start three
services:

- `dev` is the development container and runs the test command.
- `paperless` is the Paperless-ngx API and document store.
- `broker` is Redis, which Paperless uses for background document processing.

The development container waits for Paperless and Redis health checks. Inside
the Compose network it reaches Paperless at `http://paperless:8000`. The
Paperless image defaults to `3.2.1`; set `PAPERLESS_VERSION` when starting the
services to try another image tag.

Run the E2E suite from the devcontainer with:

```sh
make e2e
```

From the host, start the required services and use their published port:

```sh
PAPERLESS_VERSION=3.2.1 docker compose -f .devcontainer/compose.yml \
  up --detach --wait broker paperless
PAPERLESS_E2E_URL=http://localhost:8000 make e2e
```

The default test account is `paperless` with password
`paperless-test-password`. These credentials are only for the disposable
development service. `PAPERLESS_E2E_USERNAME`, `PAPERLESS_E2E_PASSWORD`, and
`PAPERLESS_E2E_TIMEOUT` can override the defaults.

## Test flow

`make e2e` runs `testfiles/e2e/test_real_paperless.py`. Its test class builds
the multi-page PDF fixture in a temporary local directory, then
`testfiles/e2e/seed_paperless.py`:

1. Waits for the Paperless API and requests an API token.
2. Uploads the fixture using Paperless's public document-consumption endpoint.
3. Polls the returned task until processing completes.
4. Searches by the unique generated title to obtain the Paperless document ID.

Each test case writes a temporary LaTeX document that references that ID and
runs `latexmk`. The project's `latexmkrc` invokes the package resolver, which
uses `pngx` to fetch the PDF into the build cache and generate the local
attachment map. LaTeX then includes the downloaded PDF through `pdfpages`.
`pdftotext` checks the resulting output; compiler logs are retained and shown
when compilation fails.

The live cases check:

- inclusion of every page;
- single-page, contiguous-range, and disjoint-page selections;
- embedding the same Paperless document more than once;
- a clear failure when referencing nonexistent document ID `0`.

The fixture and compiled host documents are stored in temporary directories
and removed after the run. The uploaded Paperless document is different: it is
stored in the Paperless Docker volumes and remains there after the test. The
CI job uses disposable volumes and removes them after each run. To remove the
development instance's volumes manually, use:

```sh
docker compose -f .devcontainer/compose.yml down --volumes
```

This deletes all Paperless data in those volumes, not just E2E fixtures.

## Demo

`make demo` (`scripts/demo`) reuses the `broker` and `paperless` services from
`.devcontainer/compose.yml` under a separate Compose project,
`paperlessngx-demo`, so its volumes never mix with the development or E2E
stack. It uploads `demo/invoice.tex` as a PDF with the same seeding helper the
E2E test uses, builds `demo/report.tex.in` with the document ID filled in, and
removes the stack with `down --volumes` on exit unless `KEEP=1` is set. `pngx`
runs with an empty `XDG_CONFIG_HOME` plus `PNGX_URL`/`PNGX_TOKEN`, so a
developer's real `pngx` configuration is never used. `testfiles/test_demo.py`
builds the same demo documents offline through the fake `pngx` as part of
`make check`.

## CI

Pull requests run `make check` and build the documentation first. Only after
those checks pass does the `paperless-e2e` job start its Paperless version
matrix (`3.2.1` and `latest`). Each matrix run installs `pngx` `0.11.1`, the
minimum released version supported for current-PDF downloads, starts an
isolated Paperless/Redis stack, runs `make e2e`, and removes the volumes even
if the test fails.

The normal `make check` suite remains offline and does not require Docker or a
Paperless server. It uses a fake `pngx` executable to test the resolver's
process contract; the live suite is specifically for validating the real
service/API-to-PDF path using `pngx`'s current-PDF mode. Explicit historical
file-version support requires `pngx` `0.12.0` or later and is currently covered
by the fake-process contract tests. Add a live `pngx` matrix entry when a
versioned-download release is available.

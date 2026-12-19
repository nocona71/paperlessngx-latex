# paperlessngx

[![CI](https://github.com/nocona71/paperlessngx-latex/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nocona71/paperlessngx-latex/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fnocona71%2Fpaperlessngx-latex%2Fmain%2F.release-please-manifest.json&query=%24%5B'.'%5D&label=version&prefix=v&color=blue)](https://github.com/nocona71/paperlessngx-latex/releases/latest)
[![License: LPPL 1.3c](https://img.shields.io/badge/license-LPPL%201.3c-green)](LICENSE)
[![Engines](https://img.shields.io/badge/engines-pdfLaTeX%20%7C%20LuaLaTeX%20%7C%20XeLaTeX-informational)](#build-an-attachment)
[![No shell-escape](https://img.shields.io/badge/shell--escape-not%20required-success)](#architecture)
[![pngx](https://img.shields.io/badge/pngx-%E2%89%A5%200.11.1-orange)](https://github.com/lukasmalkmus/pngx)
[![Paperless-ngx](https://img.shields.io/badge/Paperless--ngx-integration-17541f)](https://docs.paperless-ngx.com/)

A LaTeX package for attaching documents stored in Paperless-ngx.

> [!CAUTION]
> **Deprecated.** This package is superseded by
> [pdfannex-paperless](https://github.com/nocona71/pdfannex-paperless), a
> Paperless-ngx source adapter for [pdfannex](https://github.com/nocona71/pdfannex).
> pdfannex adds a list of annexes, cross references, bookmarks and one lock for
> local and Paperless PDFs. `paperlessngx` keeps working for existing documents
> but gets no new features. To move a document, follow the
> [migration guide](https://github.com/nocona71/pdfannex-paperless/blob/main/docs/migration.md).
> Neither package is available on CTAN; both are CTAN ready.

The intended user-facing API is deliberately small:

```latex
\usepackage{paperlessngx}

\begin{document}
Hello.

\paperlessattachment{1339}
\paperlessattachment[pages=1-2]{1339}{1654}
\end{document}
```

Unversioned references are pinned to the current Paperless file version on
their first build. A second argument selects an exact file version.

## See it in action

![Find a document's ID in Paperless-ngx, reference it with
\paperlessattachment{4} in a LaTeX file, build with latexmk, and get a PDF with
the Paperless document attached](docs/media/paperlessngx-demo.gif)

Recorded with real applications against a throwaway Paperless-ngx server; all
documents are fictional. Full-quality version:
[docs/media/paperlessngx-demo.mp4](docs/media/paperlessngx-demo.mp4).

## Try it without your own Paperless-ngx

With Docker, `pngx` and a TeX distribution installed, run from a checkout of
this repository:

```sh
make demo
```

The demo starts a throwaway Paperless-ngx server on `localhost:8000`, uploads
a sample invoice, and builds a short LaTeX report that attaches it with
`\paperlessattachment`. The result is `build/demo/report.pdf`. The server and
its data are removed afterwards; `KEEP=1 make demo` leaves it running so you
can browse it (user `paperless`, password `paperless-test-password`), and
`PAPERLESS_PORT` selects another port. The demo points `pngx` at the demo
server only and never reads or changes your own `pngx` configuration.

## Architecture

```text
.tex source
    |
    v
latexmk / resolver
    |
    v
pngx  ------> Paperless-ngx REST API
    |
    v
local disposable cache + generated map
    |
    v
paperlessngx.sty -> pdfpages
```

TeX itself must not access the network and must not require `--shell-escape`.

## Build an attachment

Unversioned attachments work with `pngx` 0.11.1 or later. With `pngx` 0.11.x,
the resolver downloads the current archived PDF and records its SHA-256 in the
lockfile. It reuses the cached snapshot; if the cache is lost after the
Paperless document changes, the resolver fails rather than silently attaching
the new file. `pngx` 0.12.0 or later adds explicit file-version selection and
the ability to restore a pinned historical version
([upstream support work](https://github.com/lukasmalkmus/pngx/issues/35)).
Configure `pngx` with `pngx auth login`.

Install the package's TDS archive using your TeX distribution's package
manager. The archive includes the resolver, `latexmk` configuration, and a
project bootstrap helper, so a separate checkout of this repository is not
needed. From the project directory, run the bootstrap command once:

```sh
perl "$(kpsewhich --format=texmfscripts paperlessngx-init)"
```

This creates or extends the project's `latexmkrc` without replacing existing
contents. It resolves the installed configuration through `kpsewhich`, so the
project configuration does not contain a machine-specific installation path.
Rerunning the bootstrap updates its managed hook while preserving the rest of
the project configuration.
After that, build normally:

```sh
latexmk document.tex
```

The finished PDF is written to `build/document.pdf`, not next to
`document.tex`: the package's `latexmk` configuration sets both the output and
auxiliary directory to `build/`, where the generated map and PDF cache also
live. Point your PDF viewer or editor preview at `build/document.pdf`; use
`-outdir`/`-auxdir` (see below) to choose a different directory.

### If you ran `latexmk` before bootstrapping

An attachment build may report that no local file was resolved and that
`paperlessngx-map.tex` is missing or stale. This can happen when `latexmk` was
run before the project hook was installed: the resolver did not run, so the
message does not necessarily mean the Paperless document ID is wrong. Run the
bootstrap command above from the project directory, then run `latexmk` again.
See [Build an attachment](#build-an-attachment) for the setup steps.

Configure TeXstudio or another editor to use `latexmk` from the project
directory rather than calling pdfLaTeX directly. The build configuration
invokes the resolver before each TeX engine run. It stores selected versions or
current-PDF snapshot hashes in the source-adjacent `document.paperless.lock`.
Versioned PDFs are downloaded to
`build/paperlessngx-cache/<document-id>/<version-id>.pdf`; current snapshots
use `current.pdf`. The generated map and cache are disposable; the lockfile is
persistent source metadata and should be archived with the TeX source. Rebuilds
reuse the pinned content and never silently replace it with a newer file. To
refresh an implicit reference, remove its entry from the lockfile before
rebuilding. Neither TeX nor the LaTeX package contacts Paperless-ngx or invokes
external programs.

Use `\paperlessattachment[pages=-]{1339}` to include all pages from the pinned
version, or `\paperlessattachment[pages=1-2]{1339}{1654}` to choose a specific
version. The optional first argument remains reserved for `pdfpages` options.

For a project using a custom output directory, pass matching latexmk output
and auxiliary directories, for example:

```sh
latexmk -outdir=artifacts -auxdir=artifacts document.tex
```

The resolver runs only when attachment references are found; a document
without references does not invoke `pngx` or create Paperless cache/map files.

Attachment builds are supported with pdfLaTeX (the latexmk default), LuaLaTeX
(`latexmk -lualatex`) and XeLaTeX (`latexmk -xelatex`). The fixture-backed
integration tests exercise PDF download and inclusion with all three engines,
including when build outputs use a custom directory. The integration is
engine-neutral: resolution happens in the build layer, and TeX only includes
the prepared local PDF; no engine-specific network or process features are
required.

For the opt-in real-server installation and smoke-test walkthrough, see
[docs/manual-smoke-test.md](docs/manual-smoke-test.md), which configures the
Paperless-ngx connection through `pngx auth login`.

## Real Paperless-ngx end-to-end test

The devcontainer starts a sibling Paperless-ngx service and Redis broker using
`.devcontainer/compose.yml`. Paperless uses SQLite and isolated Docker volumes;
the test account and credentials are for this disposable development instance
only. Override `PAPERLESS_VERSION` when starting the stack to test another
supported Paperless image tag. The default is the pinned `3.2.1` release.

The fast `make check` suite remains independent of Docker and a live server.
To run the real integration from the devcontainer, use:

```sh
make e2e
```

To run it from the host instead, start the Paperless services and point the
test at the published port:

```sh
PAPERLESS_VERSION=3.2.1 docker compose -f .devcontainer/compose.yml \
  up --detach --wait broker paperless
PAPERLESS_E2E_URL=http://localhost:8000 make e2e
docker compose -f .devcontainer/compose.yml down --volumes
```

The E2E test builds a small PDF fixture, obtains a Paperless API token, uploads
the PDF through `/api/documents/post_document/`, waits for its task to finish,
and looks up its generated document ID. It then resolves and downloads that
document through `pngx`, compiles it with the LaTeX package, and verifies the
attachment's text in the resulting PDF. It also checks single-page, contiguous,
and disjoint page selections; repeated embeddings; and the failure path for a
nonexistent document ID. The document ID is printed when the test succeeds.
CI runs this flow against both the pinned release and `latest`; both runs use
disposable Paperless volumes that are removed afterward.
See [docs/e2e-testing.md](docs/e2e-testing.md) for the service layout, data
flow, configuration, cleanup, and CI details.

## Uninstalling

Before uninstalling the package, run the de-bootstrap command from each
bootstrapped project directory:

```sh
perl "$(kpsewhich --format=texmfscripts paperlessngx-uninit)"
```

It removes only the managed hook between `# BEGIN paperlessngx latexmk hook`
and `# END paperlessngx latexmk hook`, preserving other project settings. If
the hook was the entire `latexmkrc`, the file is removed as well. The command
is safe to rerun. A previously bootstrapped project can also keep the hook
without breaking `latexmk` after package removal, but the hook remains until
cleaned up. If the package is already uninstalled, remove the managed block
manually from each project's `latexmkrc`.

After cleaning project hooks, uninstall the package through your TeX
distribution's package manager.
Documents that still load `paperlessngx` or use `\paperlessattachment` still
need the package to compile.
The source-adjacent `*.paperless.lock` files are persistent project metadata
and are not removed automatically; keep or delete them with the source as
appropriate. Generated maps and cached PDFs are disposable and may be removed
with the project's build directory.

## Releases

This project uses conventional commits plus Release Please to keep versioning and
changelog generation low-friction. Merge pull requests to `main` with
`feat:`, `fix:`, `docs:` or similar conventional commit messages; Release Please
creates or updates the release PR, bumps the version, updates
`CHANGELOG.md`, and tags the corresponding GitHub release when the PR is merged.

The package version is tracked in `VERSION`, which Release Please keeps in sync
with the generated tag.

When Release Please creates a GitHub Release, it invokes the
`Build CTAN release archive` workflow. That workflow checks the tagged source,
builds the package, and attaches a versioned
`paperlessngx-ctan-v<version>.zip` asset to the release. It can also be run
manually for an existing release tag from the Actions tab. CTAN submission
remains a separate manual step; the attached archive is ready for review and
upload to CTAN.

## Development

The canonical development environment is the VS Code Dev Container.

Useful commands:

```sh
make check
make test
make e2e
make demo
make doc
make package
make clean
```

`make check` also builds the CTAN archive in a temporary project copy and
verifies its contents, TDS installation layout, and installed-package smoke
test.

`make test` runs the l3build regression tests (`testfiles/*.lvt`) with
pdfLaTeX, LuaLaTeX and XeLaTeX; `make check` runs them too. They cover the TeX
layer alone: how `\paperlessattachment` looks up files in the generated map,
passes `pdfpages` options through, and reports missing entries or invalid
version IDs. `\includepdf` is replaced by a logging stub and the map comes
from `testfiles/support/paperlessngx-map.tex`, so no PDF or `pngx` is needed.
After an intentional output change, regenerate the expected logs with
`l3build save <test-name>` and review the `.tlg` diff.

`make package` writes the CTAN archive to `build/paperlessngx-ctan.zip`.

One-time project bootstrap after creating the GitHub repository:

```sh
make bootstrap-issues
```

If you start from this repository archive and the GitHub remote does not exist yet:

```sh
make publish-bootstrap
```

This creates `nocona71/paperlessngx-latex`, pushes `main`, creates the initial labels and imports the development issues. It is intentionally a one-time bootstrap helper, not a synchronization mechanism.

## Scope

`paperlessngx` is a LaTeX integration layer. It does not implement a second general-purpose Paperless-ngx client. API access, authentication and generic Paperless operations belong in `pngx` where possible.

See [docs/architecture.md](docs/architecture.md), [docs/development-plan.md](docs/development-plan.md), and [docs/decisions](docs/decisions/).
The supported `pngx` CLI contract is documented in
[docs/pngx-contract.md](docs/pngx-contract.md).

## License

LaTeX Project Public License 1.3c or later. See [LICENSE](LICENSE).

## Maintainer and support

The current maintainer is [nocona71](https://github.com/nocona71). Report
issues or request support through the
[GitHub issue tracker](https://github.com/nocona71/paperlessngx-latex/issues).

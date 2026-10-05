# paperlessngx

A LaTeX/CTAN package for attaching documents stored in Paperless-ngx.

> Status: MVP implementation in progress.

The intended user-facing API is deliberately small:

```latex
\usepackage{paperlessngx}

\begin{document}
Hello.

\paperlessattachment{1339}
\end{document}
```

The MVP resolves current documents through [`pngx`](https://github.com/lukasmalkmus/pngx), downloads them outside TeX, and includes them with `pdfpages`. Paperless file-version pinning is planned immediately after the MVP.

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

Install `pngx` (version 0.11.1 or later) and configure it once with
`pngx auth login`. From this repository checkout, run:

```sh
latexmk document.tex
```

The included `latexmkrc` invokes the resolver before each TeX engine run. It
downloads referenced documents to `build/paperlessngx-cache/`, writes the
disposable `build/paperlessngx-map.tex` mapping, and lets `pdfpages` include the
local PDFs. Neither TeX nor the LaTeX package contacts Paperless-ngx or invokes
external programs. Re-run latexmk when you want to refresh attachments to their
current Paperless versions.

For a separate TeX project, copy this repository's `latexmkrc` into that
project and set `PAPERLESSNGX_ROOT` to this checkout's path before running
`latexmk`.

The default auxiliary/build directory is `build/`. To move all intermediate
files, the resolver cache and the map to another directory, configure both
latexmk output and auxiliary directories, for example:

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

## Releases

This project uses conventional commits plus Release Please to keep versioning and
changelog generation low-friction. Merge pull requests to `main` with
`feat:`, `fix:`, `docs:` or similar conventional commit messages; Release Please
creates or updates the release PR, bumps the version, updates
`CHANGELOG.md`, and tags the corresponding GitHub release when the PR is merged.

The package version is tracked in `VERSION`, which Release Please keeps in sync
with the generated tag.

## Development

The canonical development environment is the VS Code Dev Container.

Useful commands:

```sh
make check
make test
make doc
make package
make clean
```

`make check` also builds the CTAN archive in a temporary project copy and
verifies its contents, TDS installation layout, and installed-package smoke
test.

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

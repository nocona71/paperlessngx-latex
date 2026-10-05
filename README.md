# paperlessngx

A LaTeX/CTAN package for attaching documents stored in Paperless-ngx.

> Status: MVP implementation in progress.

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

The resolver requires `pngx` 0.12.0 or later with file-version support
([upstream support work](https://github.com/lukasmalkmus/pngx/issues/35)).
That release is not yet published; until it is available, real Paperless builds
cannot use this resolver version. Once installed, configure it with
`pngx auth login`. From this repository checkout, run:

```sh
latexmk document.tex
```

The included `latexmkrc` invokes the resolver before each TeX engine run. It
stores selected versions in the source-adjacent `document.paperless.lock` and
downloads exact versions to
`build/paperlessngx-cache/<document-id>/<version-id>.pdf`. The generated map
and cache are disposable; the lockfile is persistent source metadata and
should be archived with the TeX source. Rebuilds use the locked version even
when Paperless has newer versions. To refresh an implicit reference, remove
its entry from the lockfile before rebuilding. Neither TeX nor the LaTeX
package contacts Paperless-ngx or invokes external programs.

Use `\paperlessattachment[pages=-]{1339}` to include all pages from the pinned
version, or `\paperlessattachment[pages=1-2]{1339}{1654}` to choose a specific
version. The optional first argument remains reserved for `pdfpages` options.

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

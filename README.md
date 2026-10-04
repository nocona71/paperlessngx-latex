# paperlessngx

A LaTeX/CTAN package for attaching documents stored in Paperless-ngx.

> Status: bootstrap / pre-MVP.

The intended user-facing API is deliberately small:

```latex
\usepackage{paperlessngx}

\begin{document}
Hello.

\paperlessattachment{1339}
\end{document}
```

The first MVP resolves the current document through [`pngx`](https://github.com/lukasmalkmus/pngx), downloads it outside TeX, and includes it with `pdfpages`. Paperless file-version pinning is planned immediately after the MVP.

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

## License

LaTeX Project Public License 1.3c or later. See [LICENSE](LICENSE).

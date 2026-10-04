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
The resolver scans the root source and its `\input`/`\include` files, downloads
each referenced current document through `pngx documents download`, and writes
the generated mapping and cached PDFs below latexmk's configured auxiliary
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
- future per-document lockfile

Generated state:

- document-ID to local-file mapping
- TeX build outputs

Disposable cache:

- downloaded Paperless document files

## Version model

The first MVP deliberately uses the current Paperless document and does not pin
Paperless file versions. Version-aware reproducibility is the first major
post-MVP capability.

Paperless file identity is expected to use:

```text
document ID + version ID + checksum
```

The cache is not the authority for historical identity.

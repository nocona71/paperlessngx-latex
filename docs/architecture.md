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

The resolver prepares local files and a generated mapping before TeX needs them.
`paperlessngx.sty` consumes only local files.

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

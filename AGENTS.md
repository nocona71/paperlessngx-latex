# Agent guidance

## Project goal

Build a CTAN-quality LaTeX package that attaches documents stored in Paperless-ngx while keeping TeX itself deterministic and offline.

## Architectural boundaries

- `paperlessngx` is a LaTeX integration layer, not a generic Paperless-ngx API client.
- Prefer extending or consuming `pngx` over duplicating Paperless API/authentication logic here.
- TeX must not perform network access.
- Do not require `--shell-escape`.
- Persistent source state and disposable build/cache state must remain clearly separated.
- Do not silently change lockfile or generated-map formats once introduced.
- Automated tests must not depend on a live Paperless-ngx server.

## Public API direction

Planned baseline:

```latex
\paperlessattachment{1339}
```

Planned explicit version form:

```latex
\paperlessattachment{1339}{1654}
```

The optional first argument is reserved for `pdfpages` options:

```latex
\paperlessattachment[pages=-]{1339}
```

## Development environment

Use the VS Code Dev Container in `.devcontainer/` when practical. The repository-level developer contract is expressed through `make` targets.

Before declaring work complete:

1. Run `make check`.
2. Add or update tests for behavioral changes.
3. Keep changes focused on one issue/concern.
4. Report assumptions and remaining risks.

## Git workflow

- Do not develop directly on `main` for feature work.
- Use one logical feature per branch.
- Keep commits small and focused.
- Do not force-push shared history.
- Do not create commits or push unless explicitly requested.

## Generated and persistent files

Persistent/source-controlled:

- `.tex` sources
- future `*.paperless.lock` files

Disposable/generated:

- `build/`
- generated `*.paperless-map`
- downloaded Paperless files in the cache

## Testing

Tests should fake the `pngx` executable at the process boundary. Do not mock an internal Paperless client that this project does not own.

# Initial development plan

This is the seed roadmap used to bootstrap GitHub Issues. After the initial
import, GitHub Issues become the source of truth; this document remains a
historical starting point rather than a synchronized backlog.

## P0 — first usable vertical slice

1. **P0-001 — MVP: end-to-end current-document attachment**  
   Make `\paperlessattachment{<document-id>}` work from normal `latexmk` through
   resolver -> `pngx` -> local PDF -> generated map -> `pdfpages`. No Paperless
   file-version support and no lockfile yet.

2. **P0-002 — Define and implement the resolver-to-pngx contract**  
   Establish exact commands, JSON/error handling, output-path behavior and a
   minimum supported `pngx` version for the MVP.

3. **P0-003 — Add fixture-backed end-to-end tests**  
   Exercise the complete local integration with a fake `pngx`; CI must not need
   a Paperless server or credentials.

4. **P0-004 — Add latexmk integration for transparent builds**  
   A normal `latexmk document.tex` must trigger resolution without requiring
   shell escape or a custom front command.

5. **P0-005 — Document MVP installation and real-server smoke test**  
   Provide a short path from package + `pngx` installation to a real attachment.

## P1 — reproducibility and compatibility

6. **P1-001 — Add Paperless file-version support upstream to pngx**  
   Expose version listing/metadata and download by exact Paperless version ID.

7. **P1-002 — Add implicit version pinning and lockfiles**  
   Resolve an unversioned document once and persist document/version/checksum.

8. **P1-003 — Add explicit version syntax**  
   Support `\paperlessattachment{1339}{1654}` without changing the optional
   `pdfpages` argument position.

9. **P1-004 — Add versioned cache and checksum verification**  
   Cache by document/version and verify downloaded bytes against Paperless
   checksums.

10. **P1-005 — Validate pdfLaTeX, LuaLaTeX and XeLaTeX**  
    Run integration coverage across all three supported engines and document any
    engine-specific limitations.

11. **P1-006 — Harden diagnostics and missing-dependency UX**  
    Clear errors for missing/incompatible `pngx`, auth problems, missing
    documents/versions, corrupt cache and unresolved mappings.

## P2 — distribution and polish

12. **P2-001 — Harden l3build/CTAN packaging**  
    Produce a clean TDS-compatible CTAN archive and validate manifest/license/docs.

13. **P2-002 — Add release automation**  
    Adopt conventional commits/release-please or equivalent once the package has
    a stable release shape.

14. **P2-003 — Prepare first CTAN submission**  
    Complete package metadata, manual, release checklist and manual CTAN upload.

15. **P2-004 — Improve resolver performance for multiple attachments**  
    Avoid redundant `pngx` calls/downloads and keep normal incremental builds fast.

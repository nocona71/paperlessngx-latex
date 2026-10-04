# 0001: Keep paperlessngx a LaTeX integration layer

- Status: Accepted
- Date: 2026-10-04

## Context

Including Paperless-ngx documents in LaTeX requires LaTeX syntax, resolution of
document references, local files, build-tool integration and eventually
reproducible version pinning. Generic Paperless API operations already belong in
dedicated clients.

## Decision

`paperlessngx` is a LaTeX/CTAN integration layer, not a general-purpose
Paperless-ngx client.

In scope:

- LaTeX commands for Paperless document references;
- build-time resolution into local files;
- LaTeX build integration;
- version locking and reproducibility;
- CTAN packaging and documentation.

Out of scope unless required by the integration boundary:

- general Paperless search/edit/upload functionality;
- a second generic authentication/configuration stack;
- a competing Paperless REST client.

## Consequences

The project should remain small. General Paperless capabilities should be
contributed upstream to the selected CLI where practical.

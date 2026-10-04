# 0003: Keep network and process execution outside TeX

- Status: Accepted
- Date: 2026-10-04

## Context

TeX can execute external commands only under shell-escape policies and network
access from TeX/LuaTeX introduces portability, security and reproducibility
concerns.

## Decision

TeX itself must not access Paperless-ngx or invoke `pngx`.

A build-layer integration (initially latexmk + resolver) prepares the required
local files and a transient mapping before or as part of the normal build.

`--shell-escape` must not be required.

## Consequences

`paperlessngx.sty` stays small and consumes local mappings/files only. Build-tool
integration is a first-class component of the project.

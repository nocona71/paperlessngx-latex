# 0006: Test against a fake pngx process boundary

- Status: Accepted
- Date: 2026-10-04

## Context

CI must be deterministic and must not need credentials, a NAS or a live
Paperless-ngx instance. The project also does not own an internal Paperless
client abstraction anymore.

## Decision

Automated integration tests replace `pngx` on PATH with a deterministic fixture
executable implementing only the CLI contract required by the test.

A separate documented manual smoke test may use a real Paperless instance.

## Consequences

Tests validate our adapter contract without testing `pngx` itself or duplicating
its internals.

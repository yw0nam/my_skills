---
name: tdd-testing
description: TDD-based testing philosophy and red-green loop without commit-order ceremony. Use when choosing test seams, writing or reviewing tests, building features or fixing bugs with red-before-green vertical slices, or deciding what to mock.
---

# TDD Testing

TDD is the red → green loop guided by behavioral testing discipline: verify observable behavior at pre-agreed public seams, work in vertical slices, and prove each test fails before the implementation passes it—without splitting `test:` and `feat:`/`fix:` into separate commits.

Before writing tests, read the repository's `docs/agent-guide/testing.md` (if present) for repo-specific layout and commands, plus `GLOSSARY.md` and relevant ADRs so test names and boundary vocabulary match the domain.

## What a good test is

A test earns its place by what its failure means: a user-visible behavior, a contract, a config schema, a wire format, or a documented public result is broken. A test whose failure means none of these is noise.

- Test observable behavior through **public interfaces** (exported functions, HTTP routes, CLI commands, UI events), never internal helpers or private structure.
- Write tests that read like specifications and survive internal refactors unchanged.
- Assert exact expected values (or specific error types/messages) from an independent source of truth—known literals or worked examples from the spec.
- When multiple inputs share the same setup, add a row to a parameterised table instead of duplicating test blocks.

See [`tests.md`](tests.md) for concrete good vs. bad examples and [`mocking.md`](mocking.md) for system-boundary mocking and testable interface design.

## Seams: where tests go

A **seam** is the public boundary where you observe behavior without reaching inside. Tests live at seams, never against internals.

Settle the seams before writing any test: list each proposed seam with one line on what it catches and what it misses.

- **Standalone**: confirm the seams with the user before writing tests.
- **Inside `dev-workflow`**: step 2 settles the seams as a design decision and step 3 lists the exact test cases at those seams; keep to the spec's seams and stop to report if none fits.

When the interface shape itself is uncertain (module depth, boundary placement, adapter surface), consult `codebase-design` for the shared vocabulary.

## Anti-patterns

- **Implementation-coupled**: mocking internal collaborators, calling private helpers, asserting internal call counts/order, testing a private constant in isolation, or verifying via a side channel (raw database/internal field inspection instead of the public interface). The tell: the test breaks on a behavior-preserving refactor.
- **Tautological**: recomputing the expected value with the same logic as the code under test, or asserting a production constant against itself. Expected values must be independent literals that can disagree with a buggy implementation.
- **Loose assertions**: checking only that a value is defined, truthy, or non-empty, or that *any* error was thrown. Assert the exact value or the specific error type/message.
- **Horizontal slicing**: writing all tests upfront before any implementation. Bulk upfront tests lock in imagined structure instead of real behavior and miss what the first slice reveals.

## Red → green loop

- **Red before green.** Write one failing test at an agreed seam, run it, and verify it fails for the intended reason before writing production code.
- **Vertical slices.** Work one **tracer bullet** at a time: one seam, one failing test, the least code that turns it green, repeat—letting each slice inform the next.
- **No commit split.** Do not force a separate `test:` commit before `feat:` or `fix:`. Land the tests and implementation together once the slice is green, and cite the observed red failure in verification or the PR body when proving a bug fix or new behavior.
- **Tests for existing behavior.** When adding a test to code that already works, prove it can go red: temporarily alter the production line in a throwaway edit, observe the failure, restore the line, and name that line in verification.
- **Protect existing tests.** Never delete, skip, or loosen an existing test just to turn a run green. Update or remove an existing test only when behavior changes on purpose or the test pins no behavior or contract, and state the reason.
- **Refactoring belongs to review.** Keep the red → green cycle focused on minimal passing code; structural cleanup belongs in the review stage (`code-review`), not mid-loop.

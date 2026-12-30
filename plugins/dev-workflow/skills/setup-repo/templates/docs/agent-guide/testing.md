# Writing tests

Read before writing or changing a test. These rules cover what review judges; lint and CI check the rest. They apply to every language in the repository; each language keeps its own test layout, parameterisation and mocking tools.

## What a test is for

A test earns its place by what its failure means: a behaviour a user sees, a contract, a config schema, a wire frame, or an exported function's documented result is broken. A test whose failure means none of these is noise and is not written.

Tests verify observable behaviour through public interfaces, read like specifications, and survive internal refactors unchanged.

Not tested: an implementation constant's value in isolation (a value that is itself a documented contract is a contract), a library's or the platform's behaviour, a call on an internal helper, a call on a collaborator that no caller can observe, and a fact a sibling test already asserts. A collaborator call is observable when it crosses the module's external boundary: OS, network, UI or storage I/O; a dependency passed in as an argument is one way that boundary is exposed.

The same setup with another input is a row in the sibling's parameterised table, not a new test. A file's test count is not a measure of coverage.

## Seams

A **seam** is the public boundary where behaviour is observed without reaching inside. Tests live at seams, never against internals. Settle the seams before writing tests, noting what each seam catches and what it misses.

## Anti-patterns

- **Implementation-coupled**: mocking internal collaborators, calling private helpers, asserting internal call counts/order, testing a private constant in isolation, or verifying via a side channel (raw storage or internal state instead of the public interface).
- **Tautological**: recomputing the expected value with the same logic as the code under test, or asserting a production constant equal to itself.
- **Loose assertions**: checking only that a value is defined, truthy, or non-empty, or that any error was raised.
- **Horizontal slicing**: writing all tests upfront before any implementation instead of working in vertical slices.

## Placement and names

1. A test sits beside the code it pins, and its file name starts with that source file's name, following the language's convention (`x.test.ts`, `x_test.go`, `test_x.py`). A test that pins a feature folder through its public entry takes the feature's name.
2. A test file is named after the code it pins. A fix, an issue, or a PR never names it.
3. Before adding a test, read the existing tests of the same unit. The same setup with another input is a new row in that file's table.

## Assertions

4. Call the public entry: the exported function, the factory, the UI event, the HTTP route. A test of the helper behind it stays green when the entry stops calling the helper.
5. Expected values are independent literals (or worked examples from the spec). A value computed by the code under test, or read from a production constant, moves with that code.
6. Assert the exact value. A check that something is defined, truthy or non-empty, or that any error was raised, also passes for a wrong value; an error check names the message or the error type.

## Red before green

7. Work in vertical slices: write one failing test at an agreed seam, run it to verify it fails (**red**) for the intended reason, then write the least code that turns it **green**, and repeat. Tests and implementation land together in the `feat:` or `fix:` commit; no separate `test:` commit is required. A bug fix that ships a test shows that test failing without the fix. Refactoring belongs to review, not mid-loop.
8. A test added to behaviour that already works is shown failing: change the production line its path takes in a throwaway worktree, watch the test fail, restore the line. The PR body names that line.

## Existing tests

9. An existing test is never deleted, skipped, or loosened to turn a run green. When behaviour changes on purpose, the PR summary lists each changed assertion and its reason. A test that meets § What a test is for may always be written. A PR that touches a test file repairs or folds its tests while keeping every distinct behaviour and contract covered, and deletes a test that pins neither; a failing assertion is never removed in place of fixing the behaviour or revising its contract on purpose. The PR summary lists each deleted test with its reason.

## Mocks and outside services

10. Mock at system boundaries only (external APIs, clock/randomness, OS/network/storage when a real test double or test DB is impractical), never your own internal modules or collaborators. Inject boundary dependencies as arguments rather than instantiating them inside business logic, and prefer narrow operation-specific interfaces over a generic dispatcher that forces conditional logic inside mocks. A mocking library covers only what a test cannot pass in: the platform, a third-party SDK, the network.
11. A mock is typed against the real module, so a changed signature breaks the test at compile time.
12. A test that reaches a real service is gated by an environment variable and the service's key, and CI skips it. {{fill: the live-test convention, e.g. "`*.live.test.ts` files run only with `LIVE=1`"}}

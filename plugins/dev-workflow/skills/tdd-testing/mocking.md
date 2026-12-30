# System-Boundary Mocking

Mock only where your system meets the outside world, never across your own internal modules.

## Where mocks belong

**Mock at system boundaries only:**

- Third-party HTTP APIs (payments, email, identity providers, webhooks)
- Non-determinism (clock, timers, random generators, UUIDs)
- OS, process, or filesystem boundaries when a real temp dir or fixture is impractical
- Databases only when an in-memory or ephemeral test database is impractical (prefer a real test DB or in-memory store when fast and deterministic)

**Never mock:**

- Your own domain modules, services, or helper functions
- Internal collaborators inside the seam under test
- Anything you control that can run directly in-process

## Type safety and live tests

- **Type every fake/mock against the real contract** so a renamed method or changed parameter breaks the test at compile time.
- **Gate tests that reach real external services** behind an explicit environment variable and credentials (for example `LIVE=1`), skipped by default in CI.

## Designing boundaries for testability

### 1. Inject boundary dependencies

Pass external clients, clocks, and storage handles in rather than constructing them inside business logic.

```typescript
// GOOD: boundary dependency is injected and easy to substitute in tests
function sendReceipt(order: Order, mailer: Mailer, now: () => Date) {
  return mailer.send({ to: order.email, sentAt: now(), totalCents: order.totalCents });
}

// BAD: hard-wired client forces module-level monkey-patching
function sendReceipt(order: Order) {
  const mailer = new SmtpMailer(process.env.SMTP_URL!);
  return mailer.send({ to: order.email, sentAt: new Date(), totalCents: order.totalCents });
}
```

### 2. Prefer narrow, operation-specific interfaces

Expose one typed method per external operation instead of a single generic dispatcher that forces conditional branching inside test doubles.

```typescript
// GOOD: each operation has its own typed signature and simple fake
interface BillingClient {
  getCustomer(id: string): Promise<Customer>;
  charge(customerId: string, amountCents: number): Promise<ChargeResult>;
}

// BAD: every test mock has to parse URLs and HTTP methods
interface GenericHttpClient {
  request(method: string, path: string, body?: unknown): Promise<unknown>;
}
```

Narrow interfaces keep fakes small, eliminate branching inside test setup, and document which external calls a test exercises.

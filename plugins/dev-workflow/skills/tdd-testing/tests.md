# Good and Bad Tests

Concrete patterns for behavioral tests at public seams. Examples use TypeScript syntax; the rules apply in every language.

## Public interface vs. implementation coupling

Test what callers observe through the public entry, not how internals collaborate.

```typescript
// GOOD: verifies observable outcome through the public entry
test("applying a valid coupon discounts the order total", () => {
  const order = createOrder([{ sku: "book", unitPriceCents: 2000, qty: 1 }]);
  const result = applyCoupon(order, "SAVE10");
  expect(result).toEqual({ ok: true, totalCents: 1800, appliedCode: "SAVE10" });
});

// BAD: asserts internal collaborator wiring and breaks on refactor
test("applyCoupon calls discountEngine.compute", () => {
  const spy = vi.spyOn(discountEngine, "compute");
  applyCoupon(order, "SAVE10");
  expect(spy).toHaveBeenCalledTimes(1);
});
```

## Interface verification vs. side-channel verification

Read back state through the public API rather than inspecting storage or private fields directly.

```typescript
// BAD: reaches past the public interface into raw storage
test("registerAccount inserts a row", async () => {
  await registerAccount(store, { email: "ada@example.com" });
  const rows = await db.query("SELECT email FROM accounts WHERE email = ?", ["ada@example.com"]);
  expect(rows.length).toBe(1);
});

// GOOD: verifies round-trip behavior through the public boundary
test("registered account can be looked up by id", async () => {
  const created = await registerAccount(store, { email: "ada@example.com" });
  const loaded = await getAccount(store, created.id);
  expect(loaded).toEqual({ id: created.id, email: "ada@example.com" });
});
```

## Independent literals vs. tautological assertions

Expected values must come from an independent source of truth, never recomputed the same way as the implementation.

```typescript
// BAD: duplicates production formula; passes even if the formula is wrong
test("sumInvoice totals line items with tax", () => {
  const lines = [{ price: 100 }, { price: 50 }];
  const expected = Math.round(lines.reduce((acc, l) => acc + l.price, 0) * (1 + TAX_RATE));
  expect(sumInvoice(lines)).toBe(expected);
});

// GOOD: independent worked literal
test("sumInvoice totals line items with 10% tax", () => {
  expect(sumInvoice([{ price: 100 }, { price: 50 }])).toBe(165);
});
```

## Exact assertions vs. loose checks

Loose checks stay green when a function returns the wrong value or fails for the wrong reason.

```typescript
// BAD: passes for any non-empty string or any unrelated crash
expect(parsePort("abc")).toThrow();
expect(formatSlug("Hello World")).toBeTruthy();

// GOOD: pins the exact contract
expect(() => parsePort("abc")).toThrow(new InvalidPortError("port must be an integer between 1 and 65535"));
expect(formatSlug("Hello World")).toBe("hello-world");
```

## Parameterised tables for shared setup

When only inputs and expected outputs vary under the same setup, add a row to the table instead of copying the test block.

```typescript
test.each([
  { input: "Hello World", expected: "hello-world" },
  { input: "  multiple   spaces ", expected: "multiple-spaces" },
  { input: "v2.0_release!", expected: "v2-0-release" },
])("formatSlug normalizes $input", ({ input, expected }) => {
  expect(formatSlug(input)).toBe(expected);
});
```

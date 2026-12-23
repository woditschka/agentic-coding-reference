How this project realizes the brief in Go with the standard `testing` package.

### Naming in Go

Go imposes the `TestXxx` prefix. Within it, the name still states the outcome: `TestSummaryRendersCacheMissRate`, not `TestSummary1`. A subtest name completes that sentence.

### Go Test Idioms

| Principle | Realization |
|-----------|-------------|
| Assertions | Standard comparisons, and `cmp.Diff` (go-cmp) for a struct with exported fields; no assertion library. The `if` around `t.Errorf` is the assertion, not a branch |
| Data-driven tests | A table with named fields and `t.Run()`; the body has no branch per case |
| Failure message | The call, its input, got and want: `Fee(%d) = %v, want %v` |
| Helpers | `t.Helper()` first; a setup error ends the test with `t.Fatal` |
| Independence | No test changes a package-level variable. `t.Setenv()` and `t.TempDir()` give a test its own environment and files |
| Cleanup | `t.Cleanup()` and `t.TempDir()` |
| Shared test code | Functions and `some…` constants in a `_test.go` file of the package. Once a second package needs them, they move to `internal/testutil`, exported and qualified: `testutil.SomeEmail`. A function that builds a domain type or the tested object stays in its own package's `_test.go`, which avoids an import cycle. No suite struct is embedded |
| Doubles | A small hand-written fake behind the interface its consumer declares |

### The Go Shape

A type with invariants hides its fields and has one constructor function whose error return is the invariant check: `NewOrder(customer, lines) (Order, error)`. A value type without invariants exposes its fields, and a keyed composite literal names every argument at the call site: `Address{Street: "Alexanderplatz 1", City: "Berlin"}`.

Attributes the domain lets vary are `With` methods on a value receiver, which return a copy. Functional options belong to infrastructure components, never to domain types. A named default is a test helper that fails the test on a constructor error and returns the value: `func anOrder(t *testing.T) Order`. One value may follow the handle when the name announces it: `aLoanStartedOn(t, leapDay)`. Table cases carry the varied values as named struct fields.

### Worked Example in Go

The step-by-step form is inspired by Gerard Meszaros, *xUnit Test Patterns*. A library charges a fee for each day a loan is late. The first draft of its test:

```go
func TestFee(t *testing.T) {
	loan, _ := NewLoan("Ada", "978-3", time.Date(2026, 3, 1, 0, 0, 0, 0, time.UTC))
	fee := loan.FeeAt(time.Date(2026, 3, 18, 0, 0, 0, 0, time.UTC))
	if fee.Days > 0 {
		if fee.Cents != 150 {
			t.Error("wrong fee")
		}
	}
}
```

The steps to the bar:

1. Name the outcome: `TestFee` becomes `TestLateLoanCostsTheDailyRatePerDay`.
2. Remove the branch: no `if` around the assertion.
3. Hide what does not matter: borrower, book and start move into `aLoan`.
4. Name what matters: the return date becomes the due date plus `daysLate`.
5. Derive the expectation: `150` becomes `daysLate * DailyRateCents`.
6. Compare the whole value: one `Fee` against one `Fee`.

```go
func TestLateLoanCostsTheDailyRatePerDay(t *testing.T) {
	const daysLate = 3
	loan := aLoan(t)

	got := loan.FeeAt(loan.DueDate().AddDate(0, 0, daysLate))

	want := Fee{Days: daysLate, Cents: daysLate * DailyRateCents}
	if diff := cmp.Diff(want, got); diff != "" {
		t.Errorf("FeeAt(%d days late) mismatch (-want +got):\n%s", daysLate, diff)
	}
}

func aLoan(t *testing.T) Loan {
	t.Helper()
	loan, err := NewLoan(someBorrower, someBook, someStart)
	if err != nil {
		t.Fatalf("NewLoan: %v", err)
	}
	return loan
}
```

The rule needs no database and no clock, so this is a unit test. The handler that returns the fee keeps one test, which shows that the response carries the loan's fee.

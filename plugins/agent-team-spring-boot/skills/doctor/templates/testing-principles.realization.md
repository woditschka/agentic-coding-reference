How this project realizes the brief in Java with JUnit and AssertJ.

### Naming in Java

The style is behavior-driven and inspired by John Ferguson Smart's *JUnit Kung Fu*. The class names the scenario and the method names the outcome. Every test class ends in `Test`, so Maven and Gradle both run it by default:

| Test Type | Naming Convention |
|-----------|-------------------|
| Unit test class | `WhenYou{Action}Test` |
| Integration test class | `{Feature}Test` |
| Test method, parameterized or not | `the{Subject}Should{Outcome}()` |

### Java Test Idioms

| Principle | Realization |
|-----------|-------------|
| Assertions | AssertJ only: `assertThat(actual).isEqualTo(expected)`, never JUnit's `assertEquals` or `assertTrue` |
| Whole-object comparison | A record against a record; `usingRecursiveComparison().ignoringFields(...)` where an id or timestamp is generated |
| Several checks on one object | One chain, never separate `assertThat()` calls |
| Strings | `startsWith`, `contains`, `matches` |
| Collections | `containsExactly`, `containsExactlyInAnyOrder`, `hasSize`, `extracting`, `singleElement`, `allSatisfy`; no index access, no loop |
| Exceptions | `assertThatThrownBy(...)` |
| Amounts | `isEqualByComparingTo` for a lone `BigDecimal`, since `equals` also compares the scale |
| Data-driven tests | `@ParameterizedTest` with `@CsvSource`; the method name covers every row |
| Repeated checks | AssertJ's own vocabulary first; a custom assertion class at the third repeat |
| Independence | No `static` field a test changes, no `@TestMethodOrder`, no `Lifecycle.PER_CLASS`. JUnit builds a new object per test, so an instance field is its own. An injected bean is not: it lives in the cached context, so each test sets a stateful fake before it acts |
| Cleanup | `@TempDir` for files; a persistent object is registered when it is created, and one extension, held in a non-static `@RegisterExtension` field, runs the registered deletions in reverse order, children before parents: `cleanup.register(() -> loans.delete(loan))` |
| Shared test code | A `final` class of static functions and constants, used through `import static`: `SOME_EMAIL`, `aLoan()`, `aFeeCalculator()`. A test varies a default through withers, `aLoan().withBorrower(BLOCKED_BORROWER)`. No abstract test class. A shared Spring setup is a composed annotation that carries the slice and imports a `@TestConfiguration`; a container is a `@ServiceConnection` bean there |

### Worked Example in Java

The step-by-step form is inspired by Gerard Meszaros, *xUnit Test Patterns*. A library charges a fee for each day a loan is late. The first draft of its test:

```java
@Test
void testFee() {
    Loan loan = new Loan("Ada", "978-3", LocalDate.of(2026, 3, 1));
    Fee fee = loan.feeAt(LocalDate.of(2026, 3, 18));
    if (fee.days() > 0) {
        assertEquals(3, fee.days());
        assertEquals(new BigDecimal("1.50"), fee.amount());
    }
}
```

The steps to the bar:

1. Name the scenario and the outcome: `testFee` becomes `WhenYouReturnALoanLateTest` and `theFeeShouldChargeEachDayLate`.
2. Remove the branch: no `if` around the assertions.
3. Hide what does not matter: borrower, book and start move into `aLoan()`.
4. Name what matters: the return date becomes the due date plus `DAYS_LATE`.
5. Derive the expectation: `1.50` becomes the daily rate times `DAYS_LATE`.
6. Compare the whole value: one `Fee` against one `Fee`.

```java
class WhenYouReturnALoanLateTest {
    @Test
    void theFeeShouldChargeEachDayLate() {
        final int DAYS_LATE = 3;
        Loan loan = aLoan();

        Fee fee = loan.feeAt(loan.dueDate().plusDays(DAYS_LATE));

        assertThat(fee).isEqualTo(
            new Fee(DAYS_LATE, Loan.DAILY_RATE.multiply(BigDecimal.valueOf(DAYS_LATE))));
    }

    private static Loan aLoan() {
        return new Loan(SOME_BORROWER, SOME_BOOK, SOME_START);
    }
}
```

The rule needs no Spring context, no database and no clock, so this is a unit test. The controller that returns the fee keeps one test, which shows that the response carries the loan's fee.

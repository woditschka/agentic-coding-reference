<!-- harness: 2026-12-22 -->
# Testing Principles

This document defines how this project writes, structures, and organizes tests. § Language Realization closes it with the stack's idioms and, where the stack ships one, a worked example.

## Tests Are Specifications

A reader sees in seconds what world a test lives in, what action triggers the behavior, and what the world looks like afterward. A test that needs longer is too complex. Nothing in it restates what the code already says: no phase comments, no assertion messages on self-evident checks, no narration.

## Four-Phase Test Structure

Every test arranges its world, acts, asserts, and cleans up, ideally automatically. Blank lines separate the phases. The body is a straight line: no branch and no loop decides what is asserted.

## Independent Tests

Each test stands on its own: it passes alone and in any order, whichever tests ran before it. It builds the state it needs and reads nothing another test left behind. A fixture is shared only when no test can change it. Where one is slow to build, it is built once and each test works on its own copy. A database, server or framework context may be shared as infrastructure; the data and state a test puts in it belong to that test alone.

## Test Pyramid

| Layer | Scope | I/O | Share |
|-------|-------|-----|-------|
| **Unit** | One function or class, or a client with its real collaborators | None: pure logic | ~80% of tests |
| **Integration** | Several components | Real filesystem, database, or framework | ~15% of tests |
| **E2E** | Full pipeline | Real input, real output | ~5% of tests |

The layers are the levels of abstraction the code is written at, and a test lives at the level of the unit it drives. A seam is a public function or type that a client calls. A unit is the smallest seam with logic of its own: a pure function, a value object, an aggregate root. The layer above is its client. Tests of a client are sociable: they run the real collaborators and assert only the composition.

The first test at a seam is red before the seam exists, so testability decides where the seams go. The test is the API's first client: an awkward call changes the API, never the test. The cycle is the `tdd-workflow` skill's.

## Seams

A test attaches to a seam: the aggregate root, the command, the public function. It imports what a client imports, never the file that happens to hold a helper, so code that moves between files moves no test.

A private helper is covered through its root. Extraction earns a suite only when the extracted unit carries a decision table a client would otherwise repeat. A rule reachable through no public seam is a design smell: the root that owns the rule becomes public, and its internals stay private. A helper's visibility is never widened for a test.

A rule the design doc assigns below the boundary is tested there, without the framework. A rule it assigns to the boundary layer (request binding, normalization, response shaping) is tested at that layer. Extracting it for a unit test is placement drift, not pyramid progress.

### Decisions Apart From I/O

A rule reaches the unit layer when its code touches no database, file, network or clock. This is the Humble Object pattern: one function gathers the facts, and a second, pure function decides over them. The decision's cases are unit tests. One integration test shows that the gathering code reads the real source and hands the facts on. A rule the design assigns below the boundary that only a framework can reach is separated first.

## Coverage

Every decision path and every equivalence class of a unit's inputs appears once, in the unit's own suite, with limit values tested where the code compares. A limit value counts as a class of its own. A one-line predicate earns one data-driven test: a row per class, with the expected answer as a column. Its name is true of every row, as in "a loan is late only after its due date". A data-driven test makes one assertion over its table. A decision table earns one when every row yields the same kind of outcome (a value, a refusal, a side effect). Rows that differ in outcome kind, in setup, or by a branch in the body are separate tests. This holds where the boundary layer owns the rule: the values one rule refuses are rows of one test, as with an empty and a malformed date. Two rules on one form are two tests.

A rule is covered when breaking it fails a test in the suite of the unit that owns it.

The client above tests only the logic it adds: which collaborators it consults in which situation, and how it composes their results. It takes one representative path per decision, never a collaborator's case table. A higher-level test whose only assertion is a value a collaborator computes is reduced. Its cases move down, and one assertion stays that shows the collaborator's result is used.

Line coverage is measured, never targeted. A drop signals untested behavior; a rise proves nothing by itself.

## The Cost of a Test

A good suite lets the next contributor change the code with confidence and little effort. Each rule is proven once, where it lives, and each layer above shows that it uses the rule. Every test then catches a defect no other test catches, and a failure points at one cause. A test that adds no such defect is paid for on every refactor. Removing it improves the suite as much as adding a missing one.

A test repeats others when every defect it would catch already fails a test at its own layer or a lower one, whatever the names or inputs. A repeat, where one goes:

```text
owner of the rule    input at the limit     accepted
                     input over the limit   refused
client of the rule   some input             shows the owner's answer
                     input at the limit     shows the owner's answer   <- goes: the tests above fail for every defect it catches
```

No repeat, although the input is the same:

```text
owner of the rule    bad input   refused                  catches a wrong rule
client of the rule   bad input   passes the refusal on    catches a client that ignores the rule
program              bad input   ends with an error       catches a failure nobody sees
```

Where a repeat is in doubt, each defect it could catch is planted in the code: a condition negated, a branch skipped, a result dropped. The tests that stay are seen to fail for it. The plant is undone by hand, because git would also drop uncommitted work. A test that alone catches a defect stays, or moves to the lowest layer that can hold it. The only proof of a criterion, an edge case, a security refusal or a connection stays. A coverage trace that names a test does not make it the only proof.

A finding names the defect it prevents, and one that adds work without naming a defect is itself the defect. A behavior-preserving change that rewrites more test lines than source lines has found tests coupled to structure.

## Mocking Policy

Real implementations come first, at every layer.

| Principle | Rule |
|-----------|------|
| **Real objects first** | Value objects, domain objects and internal services are never mocked |
| **Real I/O for integration** | Real files, a real datastore, real test data |
| **Doubles only at system boundaries** | HTTP clients, sockets, external APIs |
| **Hand-write doubles** | A simple implementation, no mock framework. The slice's design record names the double per boundary |

A double answers with what the test gave it, and the test asserts the outcome. A call is asserted only where the call is the outcome, as with a message sent to an external system. A clock or source of randomness that a result depends on is passed in, as an argument or through the constructor. The test passes a fixed value and never reads or patches the real one. A unique id that no expectation reads is exempt.

More setup than assertion means the production code needs a simpler interface, not that the test needs mocks.

## Test Naming

A name reads as a specification: the class or file names the scenario, the method or function names the expected outcome, never the production method it calls. The name of a data-driven test is one sentence that is true of every row. A distinct behavior is its own test.

## Three-Tier Data Naming Convention

| Tier | Purpose | Naming Convention | Example |
|------|---------|-------------------|---------|
| **Meaningful** | Affects the expected outcome | Role-describing name | `QUANTITY`, `DISCOUNT_RATE` |
| **Irrelevant** | Required by the API, no bearing on the outcome | `SOME_` / `ANY_` prefix, or a named default: a function that returns a ready object | `SOME_EMAIL`, `anEmployee()` |
| **Mystery** | Bare literal with no explanation | **Eliminate** | `42`, `"hello@x.com"` |

A value that a rule compares or calculates with is meaningful and is named for its role, never with a `SOME_` or `ANY_` prefix. A value that only passes through, the same going in and coming out, may carry `SOME_`: `aLoan().withBorrower(SOME_BORROWER)`, where the receipt names `SOME_BORROWER`. A named value that copies a production constant is hidden coupling: read the constant, or assert through the behavior it shapes. A value that decides the outcome sits in the method, where the reader needs it, or at the top of its file when several tests there read it. It never moves to the shared module, even when two files repeat it. An irrelevant value sits at the top of its file, and moves to the shared module once a second file needs it.

## Test Data Construction

A domain type has one public way to come into being: its constructor, or one named creator where the name adds meaning or input is normalized. That entry point takes every mandatory parameter and enforces the invariants. An attribute the domain lets vary, mandatory or optional, varies through `with` copies on the type, `owner.withAddress(address)`, each routed through the same entry point. Attributes that belong together form a value object with one wither. A change a business rule governs is a named operation, never a wither.

Production, persistence mapping, and tests construct the same way. There is no test-only builder, factory, or second construction path.

An instance whose values do not matter hides behind a **named default**, `aShipment()`: a function without logic that calls the entry point with irrelevant values. A handle the test framework needs is a parameter it may take. A test that cares about one attribute starts there and names it, through one wither or a named argument where the language has them. Where the type has no wither for it, the default may take the one value its name announces: `aLoanStartedOn(LEAP_DAY)`. A value object is constructed directly when each argument is a role-named value: `new Money(DAILY_RATE, EUR)`. Where instances share a datastore or run in parallel, the default generates unique values from a counter or UUID.

```text
BAD:  createShipment("WH-01", "Seattle", "Portland", 12.5, "FastFreight", 2)   -- a test-only factory; which value matters is invisible
BAD:  aLoan("Ada", 3, true)                                                   -- a default with a list of values; none of them has a name
BAD:  new Vehicle(anEngine(), aTransmission(), ELECTRIC)                       -- the reader sees objects the outcome ignores
GOOD: aShipment().withCarrier(FAST_FREIGHT).withWeight(OVERWEIGHT_KG)          -- the type's own API; the varied values are visible
```

## Derived Expectations

An expected value that is a function of the inputs is written as that function, so the reader verifies it by reading: `gross - (gross * TAX_RATE)`, never `142.50`.

A computed value sits inside a whole expected object when the test writes the function there. An expected object that computes the value with the tested code repeats the same mistake and proves nothing; that value is asserted on its own, against the explicit function.

## Assertions

| Principle | Rule |
|-----------|------|
| The most direct assertion available | It states the intent exactly and fails with a rich message. An assertion whose failure would not explain itself carries a message |
| One concern per test | Several assertions on one result are fine; unrelated concerns are not |
| Whole-object comparison | Compare a complete expected object, not picked-apart fields |
| Collection-aware assertions | No index access |
| Only what the test owns | Another unit's values are covered by its own suite ([Coverage](#coverage)) |

## Cleanup

Fixtures are in memory where nothing persists, and cleanup is then empty. A persistent object is registered when it is created, and shared code cleans every registered object in reverse order, children before parents, catching errors one by one. No test writes its own teardown.

## Shared Test Code

Tests share code by composition, never by inheritance. A test class has no base class of the project, so its own body shows every world it builds and every step it takes. The behavior several implementations promise is one data-driven test over them; each row is a function that builds one implementation. Where they need different framework contexts, the checks are functions that each suite calls.

| What is shared | Form |
|----------------|------|
| The world a test acts in | A function that builds it and returns an object the test holds; cleanup is registered where it is built |
| The tested object, ready for use | A function like a named default, `aFeeCalculator()`, that builds a new object per call. It hides only what no expectation depends on; a deciding value or double is passed in: `aFeeCalculatorCharging(DAILY_RATE)` |
| A step on that world | A method of that object |
| A repeated check | A function, or a custom assertion. A function that builds a world asserts nothing |
| An irrelevant value or named default | A constant or function of one shared module, read by its bare name where the language allows it: `SOME_EMAIL`, `anEmployee()` |

These form one shared vocabulary. A new test reuses it before it adds to it, and a test takes only the parts it reads.

## Edge Case and Boundary Testing

A suite covers these where the unit's input admits them:

- **Amount:** empty input, a single item, a number that is negative, out of range or too large for its type.
- **Shape:** an absent value, a missing field, a value of the wrong type, special characters and Unicode.
- **Surroundings:** missing configuration, missing state on a first run, corrupted data.

Inputs the code should treat alike need one case, not one each. Beyond the inputs, two kinds of behavior have tests:

- **Errors:** every error scenario the system design documents has a test. The design decides the reaction (a rejection, a recovery, a warning), and the test asserts that reaction.
- **State:** this applies where the unit keeps state between runs. A second run without changes produces identical output; new, changed and removed items are detected; state survives a round trip through serialization. An interrupted save leaves the former state readable, and state an older version wrote still loads.

### Concurrency Testing

Shared mutable state has concurrent-access tests with real concurrency primitives. Interleavings are choreographed deterministically, never with sleeps, and blocking operations carry timeouts.

### Adversarial Input Testing

Every decoder of untrusted input has tests for malformed, truncated and oversized input, which is rejected at the boundary. A pattern taken from input is untrusted input too: an invalid one is rejected. Fuzz targets cover the decoders where the build or the test code already carries the stack's fuzzer, or this brief names one.

## Test Smells

Most names follow Gerard Meszaros, *xUnit Test Patterns*. A review names the smell and its fix:

| Smell | Sign | Fix |
|-------|------|-----|
| General Fixture | The setup builds more than the test reads | Named defaults for the minimal world |
| Test Code Duplication | The same setup, check or irrelevant constant in several suites | The shared vocabulary |
| Test Base Class | A test class inherits setup, helpers or tests from the project | An object or function the test calls |
| Interacting Tests | The result of a test depends on which tests ran before it | Its own state, built by the test |
| Eager Test | One test drives several behaviors | One test per behavior |
| Conditional Test Logic | A loop or branch decides what is asserted | A straight-line body |
| Slow Test | A rule assigned below the boundary is proven through a framework, database or process | The decision apart from its I/O |
| Fragile Test | A rearrangement that keeps behavior fails the test | An assertion at the public seam |
| Poor defect localization | One broken rule fails many tests | The rule proven once, at its owner |

## Language Realization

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

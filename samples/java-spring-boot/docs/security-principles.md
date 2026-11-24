<!-- harness: 2026-06-26 -->
# Security Principles

This brief specializes the harness's non-negotiable security laws for this project. The four laws — security as an emergent property, defense in depth, least privilege, fail secure — are harness-owned: a project decides *how* it meets them, never *whether*. This document carries that "how": the project's trust-boundary map and the stack's state-of-the-art security defaults. The feature-implementer designs against it; the security-reviewer enforces it; the exhaustive item-by-item checklist lives in the `security-checks` skill.

## Trust Boundaries

A trust boundary is any point where data or control crosses from less-trusted to more-trusted. Every boundary the change introduces or crosses gets the same treatment.

| At the boundary | The rule |
|---|---|
| External input arrives (request, file, env, message) | Validate type, range, and shape before use; reject what the contract does not allow |
| A secret is read (token, key, password) | It never reaches a log, an error message, a URL, or a process argument |
| A secret is stored | It lives in the environment or a secret store, never in committed source |
| A privilege is exercised (file, network, process, query) | Grant the minimum scope; deny by default |
| An error crosses back out | The message carries debugging context inward, never internal detail outward |

Internal code, past the boundary, trusts its contracts — defensive checks belong at the boundary, not scattered through the core.

## Language Realization

State-of-the-art defaults for this Spring Boot (webmvc + Modulith) project, derived from its dependency policy and threat model (`docs/system-design.md`). These are the bar a change starts from, not a floor to argue down.

| Class | Principle at risk | High-bar default |
|---|---|---|
| Supply-chain surface | Least privilege | Spring Boot BOM only; versions pinned through the BOM, never floated in `build.gradle`; new artifacts ADR-gated; transitive deps audited via `./gradlew dependencies`. See `docs/system-design.md` § Dependency Policy |
| Deserialization | Fail secure | Jackson with safe defaults; no `enableDefaultTyping`, no untrusted `@JsonTypeInfo`; SnakeYAML safe loading only; XML parsers resolve no external entities; never Java native `Serializable` for external data |
| Web input validation | Defense in depth | Treat request bodies, params, and headers as untrusted; validate at the controller boundary and reject before a service sees them. If a validation starter is added, enforce with Bean Validation (`jakarta.validation`) |
| Injection | Fail secure | No external input in `Runtime.exec`/`ProcessBuilder`; no user input evaluated as SpEL; if persistence is added, bind query parameters, never string-build them |
| Output & headers | Defense in depth | Escape user-derived content before rendering; no request-supplied text in Thymeleaf preprocessing (`__${...}__`); set Content-Security-Policy and HSTS; SLF4J parameterized logging with no sensitive fields |
| Secrets & configuration | Least privilege | Secrets externalized from `application.yml`, never committed; loaded from env or a secret manager |
| Module boundaries | Least privilege | Cross-module access only through a module's public API; the Modulith boundary test fails the build on a violation |
| Randomness | Fail secure | Security-relevant randomness drawn from `SecureRandom`, never `java.util.Random` |
| Concurrency | Fail secure | Singleton beans hold no unsynchronized mutable state; shared collections use concurrent types or stay thread-confined; executors bounded and shut down; interleavings tested deterministically (`CountDownLatch`), never `Thread.sleep` |
| Resources | Fail secure | Bounded allocations and request size limits; try-with-resources; graceful behavior under load |

The exhaustive item-by-item sweep — detection patterns, supply chain verification, and the full severity table — lives in the `security-checks` skill, which the security-reviewer runs.

## Standing Gaps

Checks the project does not run, and why: an unconfigured dependency scanner, a scan the runtime cannot reach. A reviewer states a listed gap in one clause and raises nothing for it. A gap not listed here is a finding; the `security-checks` skill says how it is raised and how it reaches this list.

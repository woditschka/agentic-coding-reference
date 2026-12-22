The defaults a change in this Spring Boot project starts from:

| Class | High-bar default |
|---|---|
| Supply-chain surface | Spring Boot BOM only; versions pinned through the BOM, never floated in `build.gradle`; new artifacts ADR-gated; transitive deps audited via `./gradlew dependencies`. See `docs/system-design.md` § Dependency Policy |
| Deserialization | Jackson with safe defaults; no default typing (`activateDefaultTyping`; `enableDefaultTyping` on Jackson 2), no untrusted `@JsonTypeInfo`; SnakeYAML safe loading only; XML parsers resolve no external entities; never Java native `Serializable` for external data |
| Web input validation | Treat request bodies, params, and headers as untrusted; validate at the controller boundary and reject before a service sees them. If a validation starter is added, enforce with Bean Validation (`jakarta.validation`) |
| Injection | No external input in `Runtime.exec`/`ProcessBuilder`; no user input evaluated as SpEL; if persistence is added, bind query parameters, never string-build them |
| Output & headers | Escape user-derived content before rendering; no request-supplied text in Thymeleaf preprocessing (`__${...}__`); set Content-Security-Policy and HSTS; SLF4J parameterized logging with no sensitive fields |
| Authorization | Denied by default and checked on the server for each request; CSRF protection stays on for session-based forms |
| Secrets & configuration | Secrets externalized from `application.yml`, never committed; loaded from env or a secret manager |
| Module boundaries | Cross-module access only through a module's public API; the Modulith boundary test fails the build on a violation |
| Randomness | Security-relevant randomness drawn from `SecureRandom`, never `java.util.Random` |
| Concurrency | Singleton beans hold no unsynchronized mutable state; shared collections use concurrent types or stay thread-confined; executors bounded and shut down; interleavings tested deterministically (`CountDownLatch`), never `Thread.sleep` |
| Resources | Bounded allocations and request size limits; try-with-resources; graceful behavior under load |

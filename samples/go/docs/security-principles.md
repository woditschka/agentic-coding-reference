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

The defaults a change in this Go project starts from:

| Class | High-bar default |
|---|---|
| Dependency trust | The standard library first, then libraries that security-conscious Go projects such as Kubernetes and Prometheus depend on. Anything else, and those projects' own clients, is flagged for an ADR |
| Supply-chain integrity | `scripts/agent-team/build-tool.sh scan-vulnerabilities` runs `go mod verify` and `govulncheck` at security review; `go.sum` committed; transitive set reviewed via `go list -m all` on change |
| Untrusted input | Validate decoded JSON/YAML at the boundary; bound request bodies with `http.MaxBytesReader`; reject malformed input |
| Command & path injection | Never build a shell string; `exec.Command` with an argument slice. Open untrusted paths through `os.Root` |
| Authorization | Denied by default and checked on the server for each request |
| Secrets | From env or a secret manager, never source or CLI args; never logged; compared with `subtle.ConstantTimeCompare` |
| Cryptography & randomness | `crypto/*` first, then `golang.org/x/crypto`, never homegrown; passwords through argon2id or bcrypt, never a plain hash; `crypto/rand` for tokens and salts |
| Transport security | `net/http` with TLS 1.2 minimum (prefer 1.3); never `InsecureSkipVerify`; client and server timeouts always set |
| Concurrency & resources | `go test -race` clean; propagate `context` cancellation; `defer` every `Close`; bound allocations |
| Log & output safety | `log/slog` structured fields; strip newlines from logged external values (log injection); escape any rendered output |
| Type safety | Check the `ok` of every type assertion |

## Standing Gaps

Checks the project does not run, and why: an unconfigured dependency scanner, a scan the runtime cannot reach. A reviewer states a listed gap in one clause and raises nothing for it. A gap not listed here is a finding; the `security-checks` skill says how it is raised and how it reaches this list.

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

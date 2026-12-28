---
name: security-checks
description: >-
  Security-review checklist, threat model, severity classification, and
  supply chain verification — language-agnostic, with per-section slots a
  stack fills in. Load when conducting security reviews.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
reads:
  - docs/security-principles.md
metadata:
  version: "1.1"
  author: team
---

## Core Security Principles

This review enforces four non-negotiable laws: security as an emergent property, defense in depth, least privilege, fail secure. They are harness-owned, defined in [`tdd-principles.md`](../tdd-workflow/tdd-principles.md) § Secure by Design. How this project meets them — its trust boundaries and the stack's high-bar defaults — lives in the project-owned [`docs/security-principles.md`](../../../docs/security-principles.md), the same brief the feature-implementer designs against. Read both before reviewing and enforce what they say, not remembered defaults. This skill holds the language-agnostic checklist; the **Stack-specific checks** slots are where this project records the vulnerability classes and controls its technology imposes.

## Security Checklist

### Input Validation
- [ ] External responses validated before use
- [ ] Numeric values range-checked
- [ ] Output encoded/escaped for its sink (no injection into HTML, SQL, shell, logs)
- [ ] Pattern matching bounded (no catastrophic backtracking)
- [ ] Structured-input parsing uses safe defaults
- [ ] Deserialization never constructs arbitrary types from untrusted data (JSON polymorphism, YAML tags, native serialization)
- [ ] Request binding targets a request-scoped structure, or a persisted type behind an explicit field allow-list; a persisted type is never bound whole (mass assignment)

### Injection Prevention
- [ ] No command injection (no shell execution with untrusted input)
- [ ] Log injection prevented (newlines and control characters stripped from logged values)
- [ ] Template and query injection prevented (parameterized, never concatenated)
- [ ] Template-engine expression evaluation takes no untrusted input (server-side template injection)
- [ ] XML parsing disables external entity resolution (XXE)

### Credential and Sensitive Data Handling
- [ ] Secrets never logged, even at debug level
- [ ] No credentials hardcoded in source — search the diff; `token`, `password`, `secret`, `key` are the starting set, not the list. Secrets take many names; the project's security brief and its trust-boundary map define what counts. Judge every hit in context.
- [ ] Credentials loaded from environment or a secret store, not command-line arguments
- [ ] Sensitive data not included in error messages
- [ ] No credentials in URLs (use headers or a secret store)
- [ ] Security-relevant randomness comes from a cryptographic generator, never a seeded general-purpose PRNG

### Network Security
- [ ] Connection timeouts set on all outbound operations
- [ ] No hardcoded endpoints
- [ ] Transport security configured appropriately for the deployment context

### Resource Management
- [ ] Memory and response-size bounds enforced for external calls
- [ ] Concurrent-unit leaks prevented
- [ ] Cancellation propagated through the call tree
- [ ] Server timeouts configured (read, write, idle)
- [ ] File descriptors and handles closed deterministically

### Container / Deployment Security
- [ ] Container image builds successfully: a container build, where the stack binds one, rides the gate; trust the `build-pass`, never re-run it
- [ ] Runs as a non-root user
- [ ] No unnecessary capabilities
- [ ] Read-only filesystem where possible
- [ ] Health endpoints expose no sensitive information
- [ ] Secrets mounted from an external source, not baked into the image

### Data Flow Constraints
- [ ] No sensitive data in logs or served responses
- [ ] Served error messages contain no internal details

### Supply Chain Security
- [ ] Dependency integrity verified (lockfile checksums match)
- [ ] The lockfile is committed
- [ ] No unnecessary dependencies
- [ ] New dependencies from approved sources only (see `docs/system-design.md`)
- [ ] Container base image from a trusted registry
- [ ] Multi-stage build separates build and runtime, where applicable

### Pattern Consistency

Security as an emergent property (§ Core Security Principles) implies one way per concern: when two implementations secure the same concern differently, the divergence hides whichever one is wrong.

- [ ] A concern the codebase already secures (escaping, validation, resource handling) is secured the same way here
- [ ] Divergence from the neighboring implementation of the same concern carries an inline justification; unjustified divergence is a finding, even without its own exploit path
- [ ] Consistency judges how a secured concern is secured, never whether an unsecured one passes. Extending a pre-existing weakness to a new path is a finding; its description names the existing scope, and the new reach sets its severity
- [ ] On a fix round, the fix this review asked for stays on the slice's routes. A delta on a route or flow the slice's bullets do not name is `clarify` to `product-requirements-expert` on `changes_requested`, never approved through (review-workflow tag rule)
- [ ] A remediation that adds a validation or another business rule is never `autofix`. It rides `blocked` and names no home. Its rating sets the record's `severity`: `critical` at CRITICAL or HIGH, `fixable` below. On a conjectural path it is a `recommendations` entry (review-workflow tag rule)
- [ ] A removed or weakened check — an auth annotation, an ownership test, a validation, an escaping call — is a finding unless the diff replaces it with an equal or stronger control

## Stack-Specific Security Checks

The classes below recur in every language but take a stack-specific form. Record this stack's concrete checks in each slot, or in `docs/security-principles.md` § Language Realization.

### Concurrency Safety
- [ ] No data races; shared state is synchronized or avoided
- [ ] Cancellation handled in every concurrent unit
- [ ] **Stack-specific checks:** {{FILL: race tooling, concurrency primitives}}

### Error Handling
- [ ] Errors checked, never silently ignored
- [ ] Error messages do not leak internal detail to external callers
- [ ] Failures at API boundaries are contained, not propagated as crashes
- [ ] **Stack-specific checks:** {{FILL: error/exception idioms, boundary recovery}}

### Type and Memory Safety
- [ ] Unsafe or low-level constructs justified, or absent
- [ ] Type conversions and casts are checked
- [ ] Null/absent and bounds conditions guarded before access
- [ ] **Stack-specific checks:** {{FILL: unsafe constructs, null/bounds idioms}}

## Severity Classification

Rate by reachability and the harm an attacker gains, not by which bucket the issue's name suggests. Severity drives the `blocked` gate, so a reachable medium outranks an unreachable critical.

Reachability is rated from the attacker path — the input, the boundary it crosses, the operation it reaches — so a `blocked` finding states that path concretely. A finding whose path stays conjectural is still reported, at the severity its demonstrated reach supports — never `blocked`.

### CRITICAL (BLOCKED)
- Credential exposure in logs or errors
- Remote code execution vectors
- Authentication bypass
- Unvalidated external input to sensitive operations

### HIGH (BLOCKED)
- Transport security disabled without justification
- Missing input validation on external data
- Resource exhaustion without bounds
- Data races in security-critical code

### MEDIUM
- Sensitive data in verbose error messages
- Missing timeouts on network operations
- Overly permissive container configuration
- Audit-logging gaps

### LOW
- Information disclosure in health endpoints
- Missing rate limiting
- Verbose logging in the production default

## Detection Patterns

Grep the production roots declared in `scripts/layout.toml` for the shapes below, in this stack's spelling. A hit is a candidate, never a verdict: read each in context and rate it per § Severity Classification. Each pattern is a regular expression in the Grep tool's dialect; plain `grep` reads it with `-E`.

- `exec|system|spawn|popen|Runtime`: process or shell execution — an argument that is not a literal carries injection risk
- `SELECT|INSERT|UPDATE|DELETE` beside a concatenation or interpolation marker: query assembled from strings instead of bound parameters
- `deserial|unmarshal|readObject|pickle|yaml.*load`: untrusted input deserialized into arbitrary types
- `innerHTML|raw|unescape|safe`: escaping bypassed on the way to an output sink
- `token|password|secret|api[_-]?key`: hard-coded credentials (the starting set, not the list — § Credential and Sensitive Data Handling)
- `verify=False|InsecureSkipVerify|rejectUnauthorized|trustAll`: transport-security verification disabled
- `\.\./|path.*join|readFile|openFile`: path assembled from input — check for normalization and a containment test
- `random|rand\(`: non-cryptographic randomness in a security-relevant value
- `/tmp/`: system tmp usage (should use `.scratch/tmp/`)

- [ ] **Stack-specific checks:** {{FILL: this stack's dangerous-call spellings and their grep patterns}}

## Supply Chain Verification

### Automated Checks

Run dependency hygiene through the gate:

```bash
scripts/agent-team/build-tool.sh check-dependencies
scripts/agent-team/build-tool.sh scan-vulnerabilities
```

The first must pass. If integrity verification fails, the review is **BLOCKED**. The second looks for known advisories and, where the scanner can, whether vulnerable code is called. When it reports that no scanner is bound, state in one clause that no advisory match ran; raise no finding and no recommendation for it. An unconfigured scanner is the project's standing gap, recorded once in its security brief, never restated per review: the grader reads a recommendation as a reservation against this change. A gap the brief does not list is named once. It is a `blocked` finding when the change fails a row of the brief because of it; otherwise one `approved_aspects` clause calls it an unlisted gap and names the control. Listing it under the brief's § Standing Gaps is the owner's edit after the run, proposed by `doc-sync`; the reviewer edits no brief and never targets the human. Report only checks that actually ran — an un-run check is "not run", never clean.

- [ ] **Stack-specific checks:** {{FILL: integrity command, vulnerability scanner, advisory source}}

### Manual Checks

After automated checks pass, inventory the resolved dependency tree and review for unexpected packages, typosquatting, and unknown sources.

### Advisory Output Interpretation

Prioritize each advisory along two dimensions — reachability and severity:

**Reachability:**
- **Reachable** — vulnerable code is executed by this project
- **Present, not called** — dependency present, vulnerable path not invoked
- **Declared, not used** — declared in the manifest, vulnerable package not imported

**Severity:** CRITICAL, HIGH, MEDIUM, LOW per standard scoring.

**Prioritization matrix:**

| Reachability | + CRITICAL/HIGH | + MEDIUM/LOW |
|--------------|-----------------|--------------|
| Reachable | Fix immediately | Fix this release |
| Present, not called | Fix this release | Fix when convenient |
| Declared, not used | Fix when convenient | Backlog |

# vibe-dev Follows the Vibe Major Line

**Status:** Accepted

## Context

[ADR 2026-11-28](2026-11-28-mistral-vibe-as-a-fourth-tool.md) pinned the `vibe-dev` image to one Mistral Vibe release, 3.1.5. Its reason was a missing backstop. Vibe drops a setting name it does not know without a word. Its telemetry posts to the inference host, so the egress allow-list cannot hold it back. A release that renamed the telemetry switch would send telemetry from a session that declares it off.

The pin had a cost. By 2026-12-02 the facts the launcher relies on were read again, on 3.2.0. Every further release would need a pin bump before an operator could run it. `opencode-dev` already follows one major line of its tool, and `vibe-dev update` exists to refresh the tool layer.

The launcher declares nine settings. Four apply to every session: telemetry, update checks, experiments and mouse capture. Five apply under `--ow`: the model catalog, the providers, the models, the active model and the request timeout. All nine are fields of one class in Vibe's config schema, `vibe.core.config.vibe_schema.VibeConfigSchema`, in the 3.2.0 package.

## Options Considered

1. **Keep the pin and bump it per release.** Rejected: each release waits on a maintainer, and the pin protects only the releases nobody has read.
2. **Follow the major line with no check.** Rejected: it accepts the silent telemetry case the pin existed for.
3. **Follow `latest`.** Rejected: a new major may reorder the config layers or rename the variables, and a build would cross to it unread.
4. **Follow the major line, and fail the build when a declared setting is gone.** Chosen.

## Decision

**The `vibe-dev` image installs the newest release of Vibe's 3.x line, and its build fails when that release no longer defines a setting the launcher declares.**

- **The default is the bare major.** `ARG VIBE_VERSION=3` becomes the pip range `mistral-vibe==3.*`. `VIBE_MAJOR` in the profile is the same value, and the suite holds the two equal.
- **The build reads the installed schema.** After the install, the image stage imports `VibeConfigSchema` and exits non-zero, naming each missing field. A failed build leaves the previous image in place.
- **The checked names are the launcher's own.** The suite derives the field names from the variables the profile declares and holds the Dockerfile's list equal to them.
- **One release or another major stays a choice.** `VIBE_DEV_VIBE_VERSION=<x.y.z>` installs one release, and `latest` crosses majors.
- **The `upgrade-deps` skill re-reads the facts when the line moves on.**

This replaces one decision of ADR 2026-11-28, the pinned release. The rest of that record stands.

## Consequences

**Positive**

- A new 3.x release reaches an operator at the next `vibe-dev update`, with no edit to this repository.
- A release that renames or drops a declared setting never becomes an image.

**Negative**

- The check covers a field's name, not its meaning. A release that keeps `enable_telemetry` and changes what it gates passes the build.
- The check imports a module path of the 3.2.0 package. A release that moves the class fails every build until the path follows, with the settings intact.
- The check has run against the 3.2.0 package on the host, and not in an image build.
- Facts with no schema field are unguarded: the config layer order, the key's precedence over `.env`, and the hook payload the message guard reads.
- The trust in PyPI is TLS alone. Any 3.x release published there enters the image at the next update, and the session runs with the held key in its environment.
- An eval run on Vibe records the harness version and not the Vibe release it ran on.

## Implementation

- `tools/agent-dev/Dockerfile`: the default and the schema check in the vibe stage.
- `tools/agent-dev/agent_dev_profiles.py`: `VIBE_MAJOR`.
- `tools/agent-dev/tests/test_profiles.py`: the default equals the profile's major, and the checked names equal the declared settings.
- `tools/agent-dev/README.md`: the image stage paragraph.

# The Plugins Ship Alone on a Branch

**Status:** Accepted (`main` is no marketplace any more, by [2026-12-17](2026-12-17-the-plugins-leave-main.md); a root `.gitignore` joins the branch's content, by [2026-12-10](2026-12-10-the-plugin-keeps-its-engines-in-the-project.md))

> Amendment 2026-12-10 ([the plugin keeps its engines in the project](2026-12-10-the-plugin-keeps-its-engines-in-the-project.md)): the branch also carries a root `.gitignore`, rendered from `harness/marketplace/branch-gitignore`, for operating-system metadata and bytecode. The one commit per release stands.

> Amendment 2026-12-16 ([the agent team ships as files on a branch](2026-12-16-the-agent-team-ships-as-files-on-a-branch.md)): the script is `harness/release-branch.sh` and builds a second branch, `agent-team`, for the tools the plugins do not serve.

> Amendment 2026-12-17: the branch has carried three releases, so the README and the adoption guide install from it, and the guide's pinned example names an `mp-v` tag.

> Amendment 2026-12-17 ([the plugins leave `main`](2026-12-17-the-plugins-leave-main.md)): the sentence "`main` stays a marketplace" no longer holds. The branch is built from the release's source when its tag holds no plugins.

## Context

The reference repository is the plugin marketplace: `.claude-plugin/marketplace.json` and `plugins/` sit on `main` beside the source they are built from ([ADR](2026-06-14-distribution-channels.md)). A project that adds the marketplace clones all of it. At v0.6.2 the three plugins hold 5.8 MB, and the repository's packed history holds 74 MB of source, samples, eval results, slides and documentation.

A plugin user reads none of that. A team that reviews what it installs has to tell the plugin apart from the rest first. A downstream that republishes selected releases has no place to take one release's plugins from.

Claude Code accepts a ref when a marketplace is added: `owner/repo#ref` in the command, a `ref` field in settings. A branch ref is followed on update, and a relative plugin source resolves from the marketplace root at that ref. The plugin version is read from each `plugin.json`, which a release stamps.

## Options Considered

1. **A second repository for the plugins.** One more remote, one more set of credentials at release, and issues split across two places.
2. **Sparse paths on `main`.** A marketplace source can name `sparsePaths`, so a clone fetches `.claude-plugin/` and `plugins/` alone. It needs no release machinery. The consumer writes the paths in a settings file, the command shorthand does not carry them, and the default branch still shows the whole reference.
3. **A generated branch in this repository.**

## Decision

Option 3. The branch `marketplace` holds the plugins of the latest release and nothing else of the reference.

- **Content.** The release's `.claude-plugin/` and `plugins/`, the `LICENSE`, and a `README.md` rendered from `harness/marketplace/branch-readme.md`.
- **One commit per release.** Each release adds one commit on the previous one, and one tag `mp-v<version>` on that commit. The tag is a prefix form: a suffix on `v<version>` reads as a pre-release and would match the patterns the release tooling uses for `v*`.
- **Built from the tag.** `harness/marketplace-branch.sh build <version>` reads every file from the tag `v<version>` through git plumbing, never from the working tree. `harness/release-version.sh` runs it after it creates the tag.
- **Pushed with the release.** `scripts/push.sh` lists the branch and its tag beside the release commit and tag, and pushes all in one atomic push.
- **Held to the tag.** The pre-push hook passes the branch or an `mp-v*` tag only when its tree equals the one rebuilt from the release tag it names, and that tag lies in the checked-out history. The battery holds a local branch to the latest release the same way.

The branch carries the files the recorded scan read ([ADR](2026-12-07-a-release-scans-its-plugins-first.md)), so the scan gate needs no second rule.

`main` stays a marketplace. A project that adds the repository without a ref gets what it got before.

## Consequences

**Positive**

- `/plugin marketplace add woditschka/agentic-coding-reference#marketplace` fetches the plugins alone and follows each release.
- `#mp-v<version>` names one release's plugins, for a team that pins and for a downstream that republishes.
- What a team reviews before it installs is the whole content of the branch.

**Negative**

- A user who omits the ref still clones the whole reference. Nothing on `main` redirects them.
- The release flow builds, checks and pushes a second ref, and a release cut on a clone that lacks the branch continues the published one only after a fetch.
- The branch starts with the first release cut after this decision. Earlier releases have no slim tag: their tags hold no README template to build from.
- The hook and the push command hold the pushed tip and every commit beneath it to its release. Each check rebuilds one tree per release on the branch.
- A clone that holds a local branch fails the battery once a newer release tag is in its history, until the branch is built for that release.
- The branch README is one more generated text, and a change to its template shows at the next release.
- How Claude Code refreshes a marketplace added at a tag ref is not documented beyond "pin".

## Not Decided

- A branch for a tool other than Claude Code. It would take a suffixed name and its own manifest.

## Implementation

1. `harness/marketplace-branch.sh` with `build`, `check` and `verify`, and `harness/tests/test_marketplace_branch.py`.
2. `harness/release-version.sh` builds the branch after the tag.
3. `scripts/push.sh` lists and pushes the branch and its tags; `.githooks/pre-push` holds them to their release.
4. The battery's marketplace step runs `check`.
5. The adoption guide and the changelog name the two refs.

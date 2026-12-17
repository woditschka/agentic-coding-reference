# The Plugins Leave Main

**Status:** Accepted

## Context

The plugins are generated from `/harness`. They are published twice: on the branch `marketplace`, one commit per release ([ADR](2026-12-07-the-plugins-ship-alone-on-a-branch.md)), and on `main`, where `plugins/` and `.claude-plugin/` sit beside their source. The copy on `main` is 495 files and 5.7 MB.

- Every harness change is committed a second time in generated form, and a reader of a diff or a search meets both.
- The battery carries a step that holds the copy to the source, and the maintainer loop a step that renews it.
- A user who adds the repository without a ref clones the whole reference and gets whatever `main` holds, released or not.

A release's plugins were built again from its `harness/` and `LICENSE` alone, for v0.6.3 to v0.6.6. Each build equals the published files. One build takes about three seconds.

## Options Considered

1. **Keep both.** No project has to change anything. The cost above stays.
2. **A pointer on `main`.** A `marketplace.json` there would name the branch as the source of each plugin. A project added without a ref keeps working. Two manifests then describe one marketplace, and the second has to be tested and kept.
3. **The branch alone.**

## Decision

Option 3. `main` holds the source, and the branch `marketplace` is the one place the plugins are published.

- **Built on demand.** `harness/package-marketplace.py` writes to `.scratch/marketplace/`, which git ignores. The battery, the scan and the install tests build the plugins they read.
- **The branch is built from the tag's source.** `harness/release-branch.sh` runs the packager the release tag holds, on the files that tag holds. A tag up to v0.6.6 holds its plugins, and they are read as before.
- **The bench builds its own.** A dev run copies the working tree and builds the plugins from the copy. Uncommitted edits are measured, with no step before the run.
- **One folder for local files.** `.scratch/` at the root also takes the push gate's record, the step times and the lint caches. A project that uses the harness keeps its temporary files under the same name.

The cut is hard: nothing on `main` redirects a project that added the repository without a ref.

## Consequences

**Positive**

- A harness change is one diff, and the plugins cannot lag behind their source.
- A dev run measures the tree as it stands.
- A plugin user always gets a release.

**Negative**

- A marketplace added without a ref, at `main`, or at a `v<version>` tag after v0.6.6 finds no plugins. The installed plugin keeps its version until the marketplace is added again with `#marketplace`. Only the changelog and the adoption guide say so, since an update cannot reach that project.
- A plugin change is reviewed at its source. The built text is seen after a build.
- The push check runs the packager of every release on the branch that holds no plugins in its tag. Each costs about two seconds, on each of the four checks a release push makes.
- Python's output decides the branch's content. A later Python that wrote JSON differently would make an unpublished branch differ from its rebuild.

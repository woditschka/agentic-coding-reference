---
name: init
description: Scaffold the project-owned files this harness plugin needs — AGENTS.md, .claude/settings.json, scripts/layout.toml, scripts/backlog.sh, scripts/stack.sh, the seven docs/ briefs, and the .gitignore block — from the plugin's bundled skeletons. Marketplace channel by construction; no clone of the reference needed. The plugin's materialize skill runs it on a project that lacks these files. It replaces no project file; an AGENTS.md the project wrote first gains the harness chapters.
---

# Plugin init (marketplace)

This plugin bundles the harness `init` scaffolder, so a new project onboards without a clone of the reference. A project that still carries its rules as `CLAUDE.md` gets no second rules file here: the install renames the one it has. It lays down only what the **project owns and commits**: the `AGENTS.md` rules file (managed chapters filled), `.claude/settings.json`, `scripts/layout.toml` — with `channel = "marketplace"` declared by construction — `scripts/stack.sh` (what each build check runs), `scripts/backlog.sh` (the `/next` tracker connector, unbound until a team binds it), the seven `docs/` briefs, and the `.gitignore` runtime block. It replaces no project file; an `AGENTS.md` the project wrote first gains the harness chapters; re-running only fills gaps. The runtime surfaces stay in the plugin cache; the engines arrive with the plugin's materialize skill.

In Claude Code it carries the shared skill namespace: `/{{PLUGIN_NAMESPACE}}:init`.

## Process

1. Confirm the target is this plugin's stack ({{STACK}}). A stack with a build marker needs the marker present: this scaffolder adopts a project, it never generates build files. The generic stack has no marker, and no other stack's marker may be present. A different stack means a different `{{PLUGIN_NAMESPACE}}-*` plugin.
2. Gather identity, inferring where possible and asking only on a miss: the project name (build files, or the directory name — confirm it) and a one-line description.
3. The tool surface is Claude Code: the plugins serve it alone, so the tools-csv is `claude`. A project that also runs another tool installs from the copy or the manifest channel.
4. Run the bundled scaffolder — the channel argument is pinned to `marketplace`, never inferred:

   ```
   python3 -I -B "${CLAUDE_PLUGIN_ROOT}/init.py" {{STACK}} "$PWD" "<name>" "<description>" "" "<tools-csv>" marketplace
   ```

5. Tell the user what landed and what is theirs to fill (the briefs carry `{{FILL}}` slots; the doctor names every gap), then continue with `/{{PLUGIN_NAMESPACE}}:materialize`, which installs the engines and verifies them. When that skill started this scaffold, return to its step 3.

## Notes

- A project that already has the files: no file is replaced; the run reports the gaps it filled, if any. An `AGENTS.md` the project wrote first gains the harness text under each harness-managed heading. A chapter the project wrote under such a heading is kept directly after the harness chapter, as `## <title> (project)`, and the run names it. Where that heading is taken, the chapter is kept as `## <title> (project 2)`, or under the next free number. A legacy `CLAUDE.md` is left for the install, which folds it and keeps such a chapter the same way.
- The declared channel makes a later `/materialize` from a reference clone install only the engines — the plugin surfaces are never duplicated into the tree.
- Scaffolding from a reference clone (`/init <path> marketplace`) remains equivalent; this skill exists so the clone is not required.

---
name: init
description: Scaffold the project-owned files this harness plugin needs — AGENTS.md, .claude/settings.json, scripts/layout.toml, scripts/backlog.sh, the seven docs/ briefs, and the .gitignore block — from the plugin's bundled skeletons. Marketplace channel by construction; no clone of the reference needed. Run once before marketplace-setup on a project that lacks these files; it never overwrites an existing one.
---

# Plugin init (marketplace)

This plugin bundles the harness `init` scaffolder, so a new project onboards without a clone of the reference. A project that still carries its rules as `CLAUDE.md` gets no second rules file here: setup renames the one it has. It lays down only what the **project owns and commits**: the `AGENTS.md` rules file (managed chapters filled), `.claude/settings.json`, `scripts/layout.toml` — with `channel = "marketplace"` declared by construction — `scripts/backlog.sh` (the `/next` tracker connector, unbound until a team binds it), the seven `docs/` briefs, and the `.gitignore` runtime block. It never overwrites a file that already exists; re-running only fills gaps. The runtime surfaces stay in the plugin cache; the engine sliver arrives via `marketplace-setup` afterward.

In Claude Code it carries the shared skill namespace: `/{{PLUGIN_NAMESPACE}}:init`.

## Process

1. Confirm the target is this plugin's stack ({{STACK}}): the build marker must already exist — this scaffolder adopts a project, it never generates build files. A different stack means a different `{{PLUGIN_NAMESPACE}}-*` plugin.
2. Gather identity, inferring where possible and asking only on a miss: the project name (build files, or the directory name — confirm it) and a one-line description.
3. Ask which tool surfaces to declare (claude always on; copilot, opencode, vibe optional). Offer no default: none is pre-selected, and the answer is required before step 4. Pass the chosen set as the tools-csv, `claude` included.
4. Run the bundled scaffolder — the channel argument is pinned to `marketplace`, never inferred:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/init.py" {{STACK}} "$PWD" "<name>" "<description>" "" "<tools-csv>" marketplace
   ```

5. Tell the user what landed and what is theirs to fill (the briefs carry `{{FILL}}` slots; the doctor names every gap), then run `/{{PLUGIN_NAMESPACE}}:marketplace-setup` to install the engine sliver and verify.

## Notes

- A project that already has the files: nothing is overwritten; the run reports the gaps it filled, if any.
- The declared channel makes a later `/materialize` from a reference clone install only the engine sliver — the plugin surfaces are never duplicated into the tree.
- Scaffolding from a reference clone (`/init <path> marketplace`) remains equivalent; this skill exists so the clone is not required.

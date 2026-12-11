# agent-team plugins {{VERSION}}

This branch holds the Claude Code plugins of the [Agentic Coding Reference](https://github.com/woditschka/agentic-coding-reference), release {{VERSION}}, and nothing else of that repository. It is generated at each release and never edited by hand.

## Install

```
/plugin marketplace add woditschka/agentic-coding-reference#marketplace
/plugin install agent-team-<stack>@agent-team
```

`<stack>` is `go`, `spring-boot` or `generic`. Restart Claude Code, then run `/agent-team:materialize` in the project.

The ref `#marketplace` follows each release. The ref `#mp-v{{VERSION}}` stays at this one.

## What is here

| Path | Content |
|---|---|
| `.claude-plugin/marketplace.json` | The list of plugins |
| `plugins/agent-team-<stack>/` | One plugin per stack. Each carries a `README.md` and a `SECURITY.md` |
| `LICENSE` | The license of the reference, which covers the plugins |
| `.gitignore` | Keeps operating-system metadata and Python bytecode out of a checkout |

## Where the rest is

The source the plugins are built from, the documentation, and the changelog are on the [`main` branch](https://github.com/woditschka/agentic-coding-reference). The [adoption guide](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adoption-guide.md) covers install, upgrade and team setup. Issues and changes go to `main`: a change made on this branch is replaced by the next release.

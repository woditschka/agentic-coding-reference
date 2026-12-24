# References

The external sources the harness draws on, and the ones that argue against it. Each entry gives title, author, date and link, then one sentence on what it means for this repository.

This page is the index. A document that cites a source keeps its own link. The page-level lists stay with their owners: [`cross-tool-strategy.md` § Sources](cross-tool-strategy.md#4-sources) for the tool documentation, the header of [`open-weight-models.md`](open-weight-models.md) for the provider pages. An entry without a date is a living page.

## Principles and Practice

- [Claude's new constitution](https://www.anthropic.com/news/claude-new-constitution) — Anthropic, 2026-01-22. The source of the split between hard constraints and explained reasons that every harness instruction follows ([ADR](adr/2026-06-03-principles-over-rigid-rules.md)).
- [*AI Engineering*](https://www.oreilly.com/library/view/ai-engineering/9781098166298/) — Chip Huyen, O'Reilly, 2025. The book that shaped the understanding underneath the project ([project history](project-history.md)).
- [XP × AI Unconference](https://xpunconf.org/) — Berlin, 2025-09. One of the gatherings whose conversations shaped the thinking before the launch ([project history](project-history.md)).
- [Canon TDD](https://newsletter.kentbeck.com/p/canon-tdd) — Kent Beck, 2023-12-11. The source of the living test list, worked one item at a time, that the implementer's [TDD cycle](../harness/core/.claude/skills/tdd-workflow/SKILL.md) follows.
- [Test Driven Development](https://www.martinfowler.com/bliki/TestDrivenDevelopment.html) — Martin Fowler, 2023-12-11. The warning against neglecting the refactoring step, which the cycle answers by having the implementer clean up code and tests and state what it did.
- [A Dissection of the Test-Driven Development Process](https://arxiv.org/abs/1611.05994) — Davide Fucci et al., 2016-11-18. A study of 39 professionals that ties better results to small, steady steps rather than to test-first order, which is why the cycle takes one test at a time.

## Review and Verification

- [The Standard of Code Review](https://google.github.io/eng-practices/review/reviewer/standard.html) — Google eng-practices, undated. The rule that a reviewer approves a change that improves code health, which the review loop's approve-with-nits verdict applies ([ADR](adr/2026-07-14-review-convergence.md)).
- [Large Language Models Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798) — Jie Huang et al., 2023-10-03. The finding that self-correction without external feedback degrades correct work, which is why a review round needs a grounded finding ([ADR](adr/2026-07-14-review-convergence.md)).

## Sources That Challenge the Design

- [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) — Lance Martin, claude.dev, 2026-12-08. It argues against fixed sub-agent roles, intermediate quality review steps and prescribed steps, and this harness uses all three deliberately.

**Open question for a future ADR.** The article's case is that structure built for earlier models costs more than it returns on current ones. It keeps a check on finished work against completion criteria, required approvals, and steps whose order or completeness matters. It asks for an evaluation before and after each change, comparing score and cost. Which of the harness's roles, review steps and fixed stages still earn their place under that test is unanswered. The [eval bench](../evals/README.md) is the instrument for the answer. The [resilience-first doctrine](adr/2026-07-12-resilience-first-improvement-doctrine.md) states how an outside argument is judged and its disposition recorded.

## Agent Tools

- [Claude Code documentation](https://code.claude.com/docs/en/overview) — Anthropic. The reference for the rules file, skills, subagents, permissions and the sandbox that the Claude Code target is built on.
- [GitHub Copilot CLI documentation](https://docs.github.com/en/copilot/how-tos/copilot-cli) — GitHub. The reference for the custom agents, instructions and skills that the Copilot target is built on.
- [OpenCode documentation](https://opencode.ai/docs/) — OpenCode. The reference for the agent, permission and provider keys that the OpenCode target is built on.
- [Mistral Vibe documentation](https://docs.mistral.ai/vibe/code/cli) — Mistral AI. The reference for the installation, configuration and agent format of the Vibe target.
- [codex source](https://github.com/openai/codex) — OpenAI. The Codex CLI target is built from this source at 0.177.3, the tool's help text and its documentation ([`codex-cli.md`](codex-cli.md)).
- [mistral-vibe source](https://github.com/mistralai/mistral-vibe) — Mistral AI. The Vibe target is built from this source and the documentation together ([`mistral-vibe.md`](mistral-vibe.md)).
- [sandbox-runtime](https://github.com/anthropic-experimental/sandbox-runtime) — Anthropic. The package the Claude Code sandbox derives from, and the source for the local-binding setting [`native-sandbox.md`](native-sandbox.md) relaxes.

## Skills and Community Collections

- [Agent Skills open standard](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — Anthropic. The portable skill format specification behind the one `.agents/skills/` tree the tools share.
- [anthropics/skills](https://github.com/anthropics/skills) — Anthropic. A skills marketplace in the same format, usable across the tools.
- [awesome-copilot](https://github.com/github/awesome-copilot) — GitHub. Community agents, skills and instructions for the Copilot side.
- [everything-claude-code](https://github.com/affaan-m/everything-claude-code) — affaan-m. A collection for agent optimization across tools, listed with the community sources of the cross-tool strategy.

## Open-Weight Models and Measurement

- [Open models lag state-of-the-art closed models by 4 months](https://epoch.ai/data-insights/open-closed-eci-gap) — Jack Edwards and Luke Emberson, Epoch AI, 2026-05-29. One of the two public sources that bound how far an open-weight model sits from the pinned models.
- [SWE-bench Leaderboards](https://www.swebench.com/) — SWE-bench. The second of those sources, and the closest public proxy to the implementer's job.
- [Ollama, Anthropic compatibility](https://docs.ollama.com/api/anthropic-compatibility) — Ollama. The provider interface the pinned-model mapping was verified against.
- [vLLM, online serving](https://docs.vllm.ai/en/latest/serving/online_serving/) — vLLM. The serving interface behind the self-hosted rows of the provider mapping.
- [spring-petclinic](https://github.com/spring-projects/spring-petclinic) — Spring. The fixed subject project of the eval bench and the worked example of the [adoption guide](adoption-guide.md).

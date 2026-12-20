# A Project's Own Chapter Survives First Contact

**Status:** Accepted

## Context

Five chapters of `AGENTS.md` are the harness's, found by their heading and rewritten on every refresh ([2026-06-12](2026-06-12-docs-as-harness-project-api.md)). That decision accepts one loss: a project that writes inside a managed chapter loses that text on refresh.

The loss was accepted for a project that already runs the harness. Such a project has been told which headings are managed, and step 9 of the materialize procedure reviews the diff.

A project that meets the harness for the first time was told nothing. A code review on 2026-12-20 ran `init` on a project with its own `AGENTS.md`. The file held `## Writing Standards` with one line of house rules. The run printed `1 pre-existing kept`, and the line was gone. The plugin's setup does the same on a project it has never scaffolded.

The five headings are common words: Memory, Writing Standards, Scratch Directory, Documentation Updates, Agent Usage. A rules file written before the harness can hold any of them.

## Options Considered

1. **Keep the replacement and report it.** Rejected: the text is still lost, and a project without git has no diff to recover it from.
2. **Stop and ask before the first refresh.** Rejected: `init` and the plugin's setup run without a person, and a stop leaves the project half scaffolded.
3. **Leave the project's chapter in place and add no harness text.** Rejected: the doctrine then never reaches the project, and the doctor passes on a chapter that is not the harness's.
4. **Keep the project's chapter beside the harness chapter, once, on first contact.** Chosen.

## Decision

**On first contact the refresh keeps a chapter the project wrote under a managed heading, directly after the harness chapter, as `## <title> (project)`.**

- **First contact is stated by the caller and confirmed by the file.** `init` passes `--first-contact` when the rules file existed before the run and the project has no layout file. The plugin's setup passes it when the project has no layout file. Both installers also pass it for a rules file they folded from a legacy `CLAUDE.md` in the same run. `init` leaves a legacy file as it is, so the refresh after the fold is the first to read it. The refresh then keeps a chapter only when the file carries no stamp line.
- **Only the project's text is kept.** A heading with nothing below it is the skeleton's slot. A body equal to the source is the harness text already. Neither is kept.
- **A kept chapter is never written over.** Where the file already holds the `(project)` heading, the text is kept as `## <title> (project 2)`, or under the next free number.
- **A heading inside a comment bounds no chapter.** A `## ` line between `<!--` and `-->` is content, as one inside a code block is. A managed chapter whose comment never closes stops the refresh before it writes.
- **The run names each kept heading.** The refresh prints a second report line. `init` repeats it at once with the instruction to merge or delete, so a run that stops in a later step has said it. The installers print it with the refresh report.
- **Every later refresh is unchanged.** A stamped file is rewritten from heading to heading, as the earlier decision states.
- **The review step reads the kept chapter.** Step 9 of the materialize procedure proposes merging what still applies into a chapter of the project's own.

## Consequences

**Positive**

- The first install removes no line a project wrote under a managed heading before the harness came. That holds on both channels, for an `AGENTS.md` and for a legacy `CLAUDE.md`.
- The doctrine still lands under its canonical heading, so the doctor's `required-chapter` check holds.

**Negative**

- A rules file can carry a `(project)` chapter that repeats or contradicts the doctrine above it until a person merges it.
- A project that copied the chapters of an older release into an unstamped file gets them kept as its own text.
- The plugin's setup reads a project with no layout file and no stamp as first contact, whatever its history. Both installers read a folded `CLAUDE.md` with no stamp the same way.
- A file that is read as first contact twice with new text under a managed heading gains a numbered `(project N)` chapter each time.
- A project with an unclosed comment in a managed chapter gets a refusal to resolve by hand before the install completes.

## Implementation

- `harness/rules-file/refresh-chapters.py`: `--first-contact`, `with_project_chapter`, and the `kept:` report line.
- `harness/init.py`: passes the option and names the kept chapters.
- `harness/marketplace/setup.sh`: passes the option for a project with no layout file, and for a rules file it folded in the same run.
- `harness/materialize.py`: passes the option for a rules file it folded in the same run.
- `harness/materialize-procedure.md` step 9, `docs/harness-project-api.md` § The AGENTS.md Managed Chapters: the kept chapter.

## References

- [2026-06-12-docs-as-harness-project-api](2026-06-12-docs-as-harness-project-api.md) — the managed chapters and the accepted loss this decision narrows
- [2026-06-11-materialize](2026-06-11-materialize.md) — the install whose review step reads the kept chapter
- [2026-11-24-agents-md-as-the-rules-file](2026-11-24-agents-md-as-the-rules-file.md) — the rules file the chapters live in

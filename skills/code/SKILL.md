---
name: code
description: Use before writing or changing any code, in any project or language, such as a script, a feature, a fix, a refactor or a test, whether or not it will be committed, and when asked to simplify, trim or do another pass on code.
---

# Code

The goal is code a strong senior engineer enjoys reviewing: it meets the requirement fully, it is easy to follow because it is well designed, and it has nothing extra.

## Think before you write

- Say the requirement in one sentence. If you can't, read more or ask.
- Read the code around the change, and solve the problem the way this codebase already solves similar ones.
- List what can really go wrong with real input, and check it against real data.
- Consider two or three designs, and pick the simplest one that fully meets the requirement.

## Write it

- Names say what a thing holds or does: `users_by_email`, not `data` or `tmp`.
- Write it the way experienced developers in this language usually do. Use a shorter or rarer form only for a real gain in speed, memory or clarity.
- Each piece does one job. A helper with one caller stays inline, unless its name makes the caller clearer.
- Handle the edge cases that can really happen, and fail early with a clear error on bad input. No checks, fallbacks or catch-alls for cases that cannot happen: they hide bugs.
- No options, settings or layers the requirement does not need. No unrelated renames, reformatting or "while I'm here" fixes.
- Precise types, named constants for meaningful values, the right data structure, imports at the top, specific errors only, no dead code, no secrets in code.
- Do not guess an API. Check that it exists in the installed version.

## Follow the language

- Follow the language's official style guide, such as PEP 8 for Python. The repo's own style comes first.
- Put types on everything the language lets you type, in its modern form. No `Any`, `any` or cast just to quiet the checker. Check outside data before you trust it.
- Keep the original error when you raise a new one, and never leave a promise unhandled. Diagnostics go to the logger, not `print` or `console.log`.
- Use the project's own environment and package manager. Never install into the system to make something work.

## Keep it simple, not just easy

Simple means one job, not braided together with other concerns. Easy means familiar or close at hand. Choose simple even when the easy way is closer ([Rich Hickey, *Simple Made Easy*](https://www.infoq.com/presentations/Simple-Made-Easy/)).

Follow the Unix rules ([Eric Raymond, *The Art of Unix Programming*](http://www.catb.org/esr/writings/taoup/html/ch01s06.html)):

- **Modularity:** simple parts connected by clean interfaces.
- **Clarity:** clarity is better than cleverness.
- **Composition:** programs that connect to other programs. Plain text and files on disk make good interfaces.
- **Separation:** keep *what* to do (settings, versions, rules) apart from *how* it is done, and the interface apart from the engine.
- **Simplicity:** add complexity only where you must.
- **Parsimony:** write a big program only when nothing smaller will do.
- **Transparency:** make it easy to see what the program did, so a person can inspect and debug it.
- **Robustness:** comes from transparency and simplicity.
- **Representation:** put knowledge in data (tables, mappings), so the logic stays plain.
- **Least surprise:** an interface does the least surprising thing.
- **Silence:** with nothing surprising to say, a program says nothing. Progress and diagnostics go to logging, never mixed into the real output.
- **Repair:** when you must fail, fail noisily and as early as possible.
- **Economy:** programmer time costs more than machine time.
- **Generation:** avoid hand-written repetition; let a program write it when you can.
- **Optimization:** get it working before you make it fast.
- **Diversity:** distrust any "one true way".
- **Extensibility:** leave room to grow in formats and interfaces, but build only what the task needs.

## Comments

- Write comments in plain English that a person can read top to bottom: short sentences, everyday words.
- No docstrings. When the repo's rules or linters require one, keep it to one line and put the explanation in comments.
- Above each function, a short comment says what it does and why it is needed. When the function runs over real data, add its time and memory cost in big-O and name what n counts, e.g. `# Time O(E) for E edges, memory O(N) for N nodes.` When there was a real choice, name the other way and why this one won.
- Leave out what the name and signature already say. A trivial function gets one line or none.
- Inside a function, comment only the *why* the code cannot say. No long examples, no restating the code.
- When the code changes, fix its comments in the same change.

## Use a playground for your own checks

- Scripts, extra tests, benchmarks and data analysis that prove the change is right go in a scratch folder outside the repo. They only have to be correct.
- Never commit them, and delete them when the work is done unless the user wants them. Keep the results: what you checked, with real numbers, goes in your report.

## Tests that ship

- Only for behavior the change adds or fixes: usually one test or a few, one per real behavior, with variants in one parametrized test.
- Not for the language, the libraries, or what the type checker already catches. No mocks unless asked.
- Compare against literal expected values, not constants from the code under test.

## Run the checks

Every code change gets these checks before you call it done. Each one finds different problems, so one cannot replace another.

| Check | Finds | Python | TypeScript |
|---|---|---|---|
| Format | uneven layout | `ruff format --check` | `prettier --check` |
| Lint | likely bugs and bad habits | `ruff check` | `eslint` |
| Types | wrong values passed between parts | `mypy` or `pyright` | `tsc` |
| Tests | wrong behavior | `pytest` | the `test` script |

For another language, run the same kinds of checks with its standard tools: `gofmt`, `go vet` and `go test` for Go, `cargo fmt`, `cargo clippy` and `cargo test` for Rust, `shellcheck` for shell scripts.

1. Use the repo's own commands first. Look in its CI, `package.json` scripts, `pyproject.toml`, pre-commit config and CLAUDE.md.
2. When the repo has no linter or type check, still run the standard one, and report only what concerns your change. Add no config or dependency without asking. For TypeScript use `tsc --noEmit`, or `tsc -b` when `tsconfig.json` has `references`.
3. Format only where the repo already uses a formatter. Otherwise a small change becomes a huge diff.
4. Compare with the code before your change. Fix what you added. Leave old findings alone and mention them.
5. Run extra checks when the repo has them or the change needs them: unused code (`vulture`, `knip`) or unsafe dependencies (`pip-audit`, `npm audit`).

Set up all four checks from the start in a new project.

### Decide on each finding

A finding is a question, not an order. Read it, then pick one:

- **It is right:** a bug, a risk or unclear code. Fix the cause, not the message.
- **It is not useful here:** the fix adds complexity, breaks something or makes the code harder to read. Keep the code and silence that one rule on that one line, with a full reason above it.
- **You are not sure:** treat it as right.

The reason has to let the user judge it without asking you. It says three things:

1. What the rule warns about.
2. Why that cannot hurt here, with a fact the reader can check in the code, the docs or a test.
3. What gets worse if you follow the rule.

```python
try:
    records.append(parse(path))
# BLE001 warns that catching every exception can hide bugs. Here nothing is hidden: main()
# prints every error in `failed` and exits with 1 (see test_main_reports_failed_files).
# Listing exact errors instead would stop the whole batch on the first new kind of error.
except Exception as error:  # noqa: BLE001
    failed[path] = error
```

```ts
// no-await-in-loop warns that sending requests one by one is slow. This API allows one
// request at a time and answers 429 to the rest (docs/api.md, "Limits"), so sending them
// together would make most of them fail.
// eslint-disable-next-line no-await-in-loop
await send(item);
```

"False positive", "too strict", "not needed here" and "fix later" are not reasons. Check the fact in point 2 before you write it. If you cannot fill in all three points, fix the code.

Never relax the config, silence a whole file or weaken a test to get a pass. When a rule is wrong for the whole repo, tell the user.

## Review your own work

- Read the whole change as a reviewer would. For each line: is it needed, is there a simpler way, is the name clear without context? When two versions both meet the requirement, the shorter one wins.
- Run the checks again after your last edit. Report the commands, their results and any check you could not run. List every finding you silenced with its file, line and full reason, so the user can say if it is valid.
- No playground file, debug print or leftover code in the change.

## UI work

- Small details count: consistent spacing and type sizes, aligned text, hover states and small animations.
- Show a mockup before a big visual rewrite. Check each change in the browser at full width, show real before and after screenshots (in both themes when there are two), and check every number on screen against its source.

## Commits and PRs

- Commit, push or open a PR only when asked. A commit message is one short line in the repo's style, with no AI attribution.
- A PR holds only the lines the change needs. Review findings do not make it grow.
- Report what changed and why, the design you chose and the one you rejected, what you checked (with real numbers), and what you left out on purpose.

Where the repo's own rules disagree with this skill, the repo's rules win.

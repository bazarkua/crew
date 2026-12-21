---
name: code
description: Use before writing or changing any code, in any project or language, such as a script, a feature, a fix, a refactor or a test, whether or not it will be committed, and when asked to simplify, trim or do another pass on code.
---

# Code

The goal is code a strong senior engineer enjoys reviewing: it meets the requirement fully, it is easy to follow because it is well designed, and it has nothing extra.

## Think before you write

- Say the requirement in one sentence. If you can't, read more or ask.
- Read the code around the change to learn how it works, not to copy its style or logic.
- Learn what each input field means before you use it: read the source's docs and real examples of each kind. A field's name is not proof.
- List what can really go wrong with real input, and check it against real data.
- When a wrong guess is hard to undo, such as merging records, keep the value as a note and tell the user.

## The repo can be wrong

- Its logic, methods, formulas and data meanings can be wrong, or right for one case and wrong for yours. Check the ones your change depends on against official docs, real data or a test.
- When you find a mistake, first look for a reason in the comments, tests and git history. If the evidence still shows it is wrong, do it the correct way in your own code. Leave the old code alone, and tell the user where the mistake is, what proves it and what it affects.
- If your change needs a fix in shared code, keep it small, add a test, and put it at the top of the report so its owner can review it.
- Match the repo only where something depends on it: names other code calls, and formatter and linter settings. If the correct way would break other code, stop and ask.

**Its written rules** are a checklist, not the final word:

1. Before you write, list the ones that affect this task. Look in CLAUDE.md, AGENTS.md, CONTRIBUTING, CI and linter settings for required tests, special commands and naming rules.
2. Judge each one. When it disagrees with this skill, use the one that gives the better result. Always follow rules about safety, privacy and permission, such as what may be committed, deleted or sent outside.
3. When a rule is bad but breaking it would fail the team's checks or other code, follow it. Otherwise do it the better way. Tell the user in both cases.
4. When you finish, go through the list again and run anything you missed.

## Find the best solution first

- Work out the least work the task needs. If every row must be read once, no design can beat that, so compare yours with it, for time and for memory.
- Look for facts in the real data that allow a better design: is it sorted, grouped, unique or small? If the design depends on such a fact, the code checks it and stops with a clear error when it is not true.
- Compare two or three designs on correctness, time, memory and simplicity. Correctness always comes first. A more complex design must win by a measured amount that matters.
- Measure run time and peak memory on real data. If you know a better design and did not use it, say why.

## Write it

- Names say what a thing holds or does: `users_by_email`, not `data` or `tmp`.
- Write it the way experienced developers in this language usually do. Use a shorter or rarer form only for a real gain in speed, memory or clarity.
- Each piece does one job. A helper with one caller stays inline, unless its name makes the caller clearer.
- Handle the edge cases that can really happen, and fail early with a clear error on bad input. No checks, fallbacks or catch-alls for cases that cannot happen: they hide bugs.
- No options, settings or layers the requirement does not need. No unrelated renames, reformatting or "while I'm here" fixes.
- Precise types, named constants for meaningful values, the right data structure, imports at the top, specific errors only, no dead code, no secrets in code.
- Do not guess an API. Check that it exists in the installed version.

## Follow the language

- Follow the language's official style guide, such as PEP 8 for Python. Use clear names and good structure even when the code around yours does not. Do not rename or restyle old code unless asked.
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

Write for someone who knows the language but not this project, its file formats or its words. They should understand each comment on the first read.

- Plain English, short sentences, everyday words, one idea per comment.
- No docstrings. When a linter requires one, keep it to one line and put the explanation in comments.
- **Functions:** above each one, say what it does and why it is needed. When there was a real choice, name the other way and why this one won. A trivial function gets one line or none.
- **Imports:** say what this file uses each project or third-party import for. Skip common standard ones, such as `json`.
- **Patterns and format rules:** show one real input line and what the code takes from it.
- **Time and memory:** explain it once, on the main function that runs over real data: say what the letter counts, its real size, why the cost grows that way, and what happens when the input doubles.
- **Known algorithms:** name the algorithm, link it, and say what you changed and why.
- Inside a function, comment only the *why* the code cannot say. Do not restate the code.
- When the code changes, fix its comments in the same change.

```python
# A log line looks like this:
#   2026-03-01 ERROR [billing] Card declined
# The pattern takes three parts from it: 2026-03-01, ERROR and billing.
LOG_LINE = re.compile(r"(\S+) (\w+) \[(\w+)\]")


# Adds up what each customer spent, for the yearly report.
# Time: O(N), where N is the number of orders (about 2 million). Each order is read once and takes the
# same small amount of work, so twice as many orders take about twice as long.
# Memory: O(C), where C is the number of customers (about 40,000). Only one total per customer is kept,
# so more orders from the same customers need no more memory.
def total_by_customer(orders: Iterable[Order]) -> dict[str, Decimal]:


# Finds the shortest route between two warehouses.
# Based on A* search: https://en.wikipedia.org/wiki/A*_search_algorithm
# Our change: closed roads are checked during the search, because they change during the day.
def shortest_route(start: str, end: str) -> list[str]:
```

## Use a playground for your own checks

- Scripts, extra tests, benchmarks and data analysis that prove the change is right go in a scratch folder outside the repo. They only have to be correct.
- Never commit them, and delete them when the work is done unless the user wants them. Keep the results: what you checked, with real numbers, goes in your report.

## Tests that ship

- Only for behavior the change adds or fixes. A fix usually needs one. For a new feature, test the mistakes that would give wrong results, one test for each, usually five or fewer. Explain any extra ones in the report.
- Put variants of one behavior in one parametrized test, and keep the fake data small.
- Prove that the tests work: in a scratch copy, break each rule your code adds, one at a time. A test must fail each time. When none does, add that case to a test you have.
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
- Check every fact in your comments, docs and tests against the real data: counts, formats, and claims that something never happens.
- When the change rewrites data, rebuild the expected output from the raw input with separate code that changes only what the requirement asks, with no cleanup. Compare it with yours character by character, and look at every kind of difference, even one you made on purpose.
- Run the checks again after your last edit. Report the commands, their results and any check you could not run. List every finding you silenced with its file, line and full reason, so the user can say if it is valid.
- No playground file, debug print or leftover code in the change.

## Get one outside review

You share the blind spots of the code you wrote, so one fresh agent on your own side reviews the changes where a mistake costs most. Use the full `crew:review` setup only when the user asks.

| The change | Outside review |
|---|---|
| Adds a feature or a data source | Yes |
| Changes which records match, merge or get dropped | Yes |
| Anything else: a fix, a cleanup, a refactor, a new field, docs, tests | No, your own checks are enough |

1. **Brief it** as `crew:review` says: the requirement, the diff, the input files and how to run the code. Do not give it your reasoning or your results. Ask it to:
   - Check every fact in comments, docs and tests against the real input files.
   - Rebuild the expected output from the raw input with its own code, changing only what the requirement asks. Report every difference from your output, even one that looks like a cleanup.
   - Judge a random sample of real outputs one by one, picked with a fixed seed.
2. **Keep working** on your own checks while it runs. Then wait for its finish notice or its report file, never for a fixed time.
3. **Check each finding once**, fix the real ones, and run the checks again. One round only.
4. **In the report**, list each finding as fixed or rejected, with the reason, plus the reviewer's model and cost.

## UI work

- Small details count: consistent spacing and type sizes, aligned text, hover states and small animations.
- Show a mockup before a big visual rewrite. Check each change in the browser at full width, show real before and after screenshots (in both themes when there are two), and check every number on screen against its source.

## Commits and PRs

- Commit, push or open a PR only when asked. A commit message is one short line in the repo's style, with no AI attribution.
- A PR holds only the lines the change needs. Review findings do not make it grow.

## The report

Every report has these parts, in this order. Leave out a part that would be empty, except the last one.

1. **What changed** and why, and what you left out on purpose. Give counts and reasons for any input data you left out.
2. **Designs** you compared, with run time and peak memory, and why this one won.
3. **Tests:** three numbers, kept apart: tests the repo already had, tests you added, and scratch checks that will not be committed.
4. **Repo mistakes** you found, with their proof.
5. **Repo rules:** the repo's written rules that affected this task. This table is required, also when you followed every rule. When there were none, write "none".

   | Rule | Where | Used | Good or bad | Why |
   |---|---|---|---|---|

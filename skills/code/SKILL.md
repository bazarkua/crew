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
- Comments are short notes on the *why* the code cannot say. No docstrings unless the repo asks for them.

## Use a playground for your own checks

- Scripts, extra tests, benchmarks and data analysis that prove the change is right go in a scratch folder outside the repo. They only have to be correct.
- Never commit them, and delete them when the work is done unless the user wants them. Keep the results: what you checked, with real numbers, goes in your report.

## Tests that ship

- Only for behavior the change adds or fixes: usually one test or a few, one per real behavior, with variants in one parametrized test.
- Not for the language, the libraries, or what the type checker already catches. No mocks unless asked.
- Compare against literal expected values, not constants from the code under test.

## Review your own work

- Read the whole change as a reviewer would. For each line: is it needed, is there a simpler way, is the name clear without context? When two versions both meet the requirement, the shorter one wins.
- Run the repo's tests, linters and type checks, and fix what they find.
- No playground file, debug print or leftover code in the change.

## UI work

- Small details count: consistent spacing and type sizes, aligned text, hover states and small animations.
- Show a mockup before a big visual rewrite. Check each change in the browser at full width, show real before and after screenshots (in both themes when there are two), and check every number on screen against its source.

## Commits and PRs

- Commit, push or open a PR only when asked. A commit message is one short line in the repo's style, with no AI attribution.
- A PR holds only the lines the change needs. Review findings do not make it grow.
- Report what changed and why, the design you chose and the one you rejected, what you checked (with real numbers), and what you left out on purpose.

Where the repo's own rules disagree with this skill, the repo's rules win.

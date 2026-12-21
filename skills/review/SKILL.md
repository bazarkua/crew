---
name: review
description: Use when the user asks for a code review, a PR review, an outside check, a second opinion, or a review by Codex or other agents, of code, a PR, a draft, an analysis or a plan.
---

# Review

Outside reviewers catch what the author missed. They work from the code and the claims, never from your conclusions, and the user judges the evidence at the end.

## Setup

| Scope | Reviewers |
|---|---|
| Small: one modest PR, one module, one draft | one Claude reviewer and one Codex reviewer |
| Big: a large PR, many modules, a release | a panel of up to six, half Claude and half Codex, each with one area or angle |

- Look up the newest models each time, never from memory, and run every reviewer at the highest effort. If one side is unavailable, all reviewers run on the other.
- Launch the reviewers yourself. Before a panel, check the usage limits, and have each reviewer write notes to a file as it goes.

## Brief

- Give the code or draft and the claims to check. Not your conclusions, severity ratings or reasoning.
- At least one reviewer on each side runs the code: the tests, and a local server when there is one.
- When the code turns input data into output, ask the reviewers to check the facts in comments against the data, and to judge a random sample of outputs picked with a fixed seed. Also ask them to rebuild the expected output from the raw input with their own code, changing only what the requirement asks, and to report every difference, even one that looks like a cleanup.
- Codex sends what it reads to OpenAI. Give it a clean copy with tracked files only (`git clone --shared`, then remove the copy's remote): no private docs, secrets or internal data, and nothing project memory says must stay out. Run it read-only in the background:

  ```
  codex exec -m <newest model> -c 'model_reasoning_effort="xhigh"' --ignore-user-config -s read-only -C <clean copy> --skip-git-repo-check -o <report.md> - < <prompt.md>
  ```

  It has no network in this mode, so save any web pages it needs into the copy.

## Findings

A finding has the file and line, a concrete failure (which input or state gives which wrong result), the evidence, how it was checked (read or ran), a confidence level, and whether the change added it or it was already there.

Check each finding once: does it make sense, is it relevant, did the reviewer miss something? Recompute headline numbers with your own code. Do not try hard to disprove it. That starts loops, and the user judges at the end.

## Two rounds, never more

- **Small:** both review alone. Then the Claude reviewer checks every finding once, its own and Codex's.
- **Panel:** each expert reviews alone. Then each finding goes to one expert on the other side, who checks it once and adds what was missed. If they still disagree, show both views and let the user decide.

## Report

Drop findings judged not relevant, merge duplicates and mark disagreements. Report which setup ran, each reviewer's model and the commit covered, then the findings, most severe first, with their evidence and reasoning. Check each finding yourself before fixing it, and after new changes say which commit each review covered.

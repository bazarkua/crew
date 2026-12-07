# crew

Core rules and four skills that make coding agents explain clearly, check their claims, and write code a senior engineer would enjoy reviewing. Built for [Claude Code](https://github.com/anthropics/claude-code).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/crew-dark.png">
  <img alt="The crew plugin: core rules load at every start, four skills load on demand, and CLAUDE.md keeps facts about you" src="assets/crew-light.png" width="760">
</picture>

## What's inside

The name spells the four skills: **c**ode, **r**eview, **e**xplain, **w**rite.

| Part | Loads | What it does |
|---|---|---|
| Core rules | at the start of every session and subagent | how to reply (plain words, build up from what the reader knows, define terms, show real artifacts), verify before claiming, check before asking, work safely |
| `crew:code` | before writing or changing any code | think before writing, descriptive names, no extra layers, a scratch playground for checks, only the tests that matter, self-review, clean commits |
| `crew:review` | when you ask for a review or a second opinion | independent Claude reviewers, plus Codex reviewers when Codex is installed, findings with a concrete failure and evidence, two rounds at most |
| `crew:explain` | for explanations, deep dives and diagrams | top-down walkthroughs on one real example, code traced with real values, hand-drawn Excalidraw diagrams |
| `crew:write` | for text other people read | one point per piece, rules for chat, GitHub, PRs and email, and a list of phrases that sound machine-written |

## Install

In Claude Code:

```
/plugin marketplace add bazarkua/crew
/plugin install crew@crew
```

Then start a new session. The core rules load when a session starts, so a session that is already open keeps its old rules.

From a terminal, the same steps are `claude plugin marketplace add bazarkua/crew` and `claude plugin install crew@crew`.

### Codex

```
codex plugin marketplace add bazarkua/crew
codex plugin add crew@crew
```

Codex plugins have no start-up hook, so the core rules need one more step. Clone this repo and add a line to `~/.codex/AGENTS.md`:

```
Before your first reply in a session, read <path to your clone>/core.md and follow it.
```

### Cursor

The repo includes a `.cursor-plugin` manifest and a `sessionStart` hook for Cursor. This path is not tested yet.

## How it works

Two hooks in `hooks/hooks.json` run `hooks/add-core`, which adds `core.md` to the agent's context:

- `SessionStart`, on startup, after `/clear` and after compaction
- `SubagentStart`, so subagents follow the same rules

The core rules stay short, about 700 words, because they load into every session. The skills hold the detail and load only when a task matches their description.

## Diagrams

`crew:explain` draws diagrams with `skills/explain/scripts/diagram.py`. The script writes an editable `.excalidraw` file and renders a PNG through Excalidraw's own exporter in headless Chrome, so the image in the chat matches what [excalidraw.com](https://excalidraw.com) shows when you open the file there.

```python
from pathlib import Path
from diagram import Diagram

diagram = Diagram()
diagram.box(0, 0, 200, 80, "blue")
diagram.text(100, 25, "Interface", 22, "blue")
diagram.arrow((210, 40), (300, 40))
diagram.save(Path("overview"))  # writes overview.excalidraw and overview.png
```

To render a file again after editing it: `python3 diagram.py overview.excalidraw --theme light`.

## Make it yours

Crew holds rules that work for anyone. Facts about you go in your own `~/.claude/CLAUDE.md`: your language, your writing voice, how you sign emails. `crew:write` uses the voice it finds there for text in your name.

To change a rule, fork the repo, edit the files, and install from your fork.

## Requirements

- Claude Code with plugin support
- bash for the hook (macOS and Linux, not tested on Windows)
- for diagrams: Python 3, Chrome or Chromium, and internet access, because the exporter loads from the jsDelivr CDN

## License

[MIT](LICENSE)

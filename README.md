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
| Core rules | at the start of every session, and a short version in every subagent | how to reply (plain words, build up from what the reader knows, define terms, show real artifacts), verify before claiming, check before asking, work safely |
| `crew:code` | before writing or changing any code | check what the data means and whether the repo is right, find the best design and measure its time and memory, clear names, the Unix rules for simple design, comments a newcomer understands instead of docstrings, a scratch playground for checks, few tests, format, lint, type and test checks for any language, a full reason for every silenced finding, and a report that judges the repo's own rules |
| `crew:review` | when you ask for a review or a second opinion | independent Claude reviewers, plus Codex reviewers when Codex is installed, findings with a concrete failure and evidence, two rounds at most |
| `crew:explain` | for explanations, deep dives and diagrams | scannable, documentation-style answers with sources linked inline, code traced with real values, clean diagrams whose shapes match what each part is |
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

Two hooks in `hooks/hooks.json` run `hooks/add-rules`, which adds a rules file to the agent's context:

- `SessionStart` adds `core.md` on startup, after `/clear` and after compaction.
- `SubagentStart` adds `subagent.md`, a short version for subagents. They report to the main agent, not to you, so it asks for terse reports and keeps the safety rules and the pointer to `crew:code`.

The core rules stay short, about 1,000 words, because they load into every session. The skills hold the detail and load only when a task matches their description.

Crew works next to other plugins. When another plugin's skill disagrees with crew, for example one that commits on its own or writes tests first, the core rules tell the agent to follow crew. For work crew does not cover, such as brainstorming a new project, the agent uses the other plugin's skill.

Your own skills come first for their kind of writing. When you have a skill of your own for Slack messages, for example, the agent uses it and not `crew:write`. `crew:write` is the default for writing that none of your skills covers.

## Diagrams

`crew:explain` draws diagrams with `skills/explain/scripts/diagram.py`. The script draws in a clean documentation style (white background, Nunito text with bold titles, thin outlines) and writes three files: an `.svg`, an `.excalidraw` file and a PNG rendered with headless Chrome.

```python
from pathlib import Path
from diagram import Diagram

diagram = Diagram()
user = diagram.person(0, 8, 54, 64, "violet")
diagram.label(user, "You")
app = diagram.box(140, 2, 200, 76, "blue")
diagram.label(app, "AI application", "e.g. Claude Code")
model = diagram.cloud(500, -10, 210, 100, "gray")
diagram.label(model, "Language model", "e.g. Claude")
store = diagram.database(155, 150, 170, 100)
diagram.label(store, "Database", "e.g. PostgreSQL")
diagram.connect(user, app, label="asks", color="violet")
diagram.connect(app, model, label="prompt / reply", both_ways=True, color="blue")
diagram.round_trip(app, store, "query", "rows")
diagram.save(Path("overview"))  # writes overview.svg, overview.excalidraw and overview.png
```

Shapes look like what they stand for: `person`, `window` (a screen), `box` (a program or a step), `stack` (many copies), `queue`, `database`, `document`, `cloud` (an outside service), `diamond` (a decision), `ellipse` (a start or an end) and `group` (parts inside one thing). Labels go inside the shape as a bold role and a lighter "e.g." line. `connect` draws a straight arrow or one rounded bend that avoids other shapes, and `round_trip` draws a request and its reply side by side. Arrows are solid for a call, dashed for a reply and dotted for something optional, and the main path takes its role color. `save` measures text in the real font and reports overlapping text, arrows through text and labels too long for their arrows. The script carries its own copy of [Nunito](https://github.com/googlefonts/nunito) in `scripts/fonts/` under the SIL Open Font License, so it needs no internet.

To change a diagram by hand, open the `.excalidraw` file on [excalidraw.com](https://excalidraw.com). Each shape and its label are one group, so they move together, and arrow labels stay on their arrows. Arrows are not attached to shapes, so after moving a shape, drag the arrow ends to it. Excalidraw has no bold text, so titles there are plain. To render an edited `.svg` again: `python3 diagram.py overview.svg`.

## Make it yours

Crew holds rules that work for anyone. Facts about you go in your own `~/.claude/CLAUDE.md`: your language, your writing voice, how you sign emails. `crew:write` uses the voice it finds there for text in your name.

To change a rule, fork the repo, edit the files, and install from your fork.

## Requirements

- Claude Code with plugin support
- bash for the hook (macOS and Linux, not tested on Windows)
- for diagrams: Python 3 and Chrome or Chromium

## License

[MIT](LICENSE)

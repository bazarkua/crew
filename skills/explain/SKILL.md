---
name: explain
description: Use when explaining code, a change or PR, a bug, a system, a data pipeline, a dataset, a file format or a design decision, when the user asks for a deep explanation ("deep explain", "dive deep", "explain deeply"), or when drawing a diagram or chart.
---

# Explain

After reading, the user can rebuild the whole picture without a follow-up question: what each piece is, where it comes from, what it looks like, what happens to it next, and why it was done this way. Show real things (rows, code, output, numbers) instead of describing them, and follow one real example through every part.

## The shape of every explanation

Write it like a good documentation page: easy to scan, complete, and not longer than the question needs.

- Open with a tl;dr: one line that answers the question, then three to five bullets with the key parts.
- Then short sections. Each heading names one part or asks the reader's question, and its first line answers it.
- Inside a section, use bullets that start with a **bold lead word**, then one or two plain sentences.
- Put each source link on the words that make the claim, not at the end of the sentence. Prefer official sources: specs, official docs, man pages. A claim checked on this machine names the command or file that showed it.
- Bold names are general roles or terms ("**AI application**"). Products and tools are examples after "e.g." in plain text ("e.g. Claude Code, Cursor"), never written as if they were the general term.
- Show one small real artifact for a mechanism (a message, a line of output), not every step of it.
- End with what is not checked, in one or two lines. Go deeper (key-term blocks, traces, every source) only when the user asks.

## Any explanation of code or a change

- Go from the top down: the system around it, what we had before, the problem and its root cause, then each decision with its reason, the alternatives and the trade-offs.
- Show the full block you talk about (before and after, for a change) with its local `path:line`, then 1 to 3 bullets. Say who calls it and what reads its output.
- Link code on this machine locally. Link issues, PRs and commits to GitHub (org and repo from `git remote -v`), and outside code and docs to their URLs.
- Trace key code on the real example: run it once and walk through a table of step, code, what it does, and the real value after that step. Work non-obvious math (offsets, hashing, grouping) by hand on small numbers, then check it against the real output. Mark values you inferred instead of printed.
- For a formula: LaTeX first, then each part with the plain question it answers, what it means, why that operation, and a small number example. End with what the result means at its extremes.
- End with an honest verdict (a real fix or a workaround), any corrections, and what is not verified, most important first.

## A deep explanation

Send it in parts, each as soon as it is ready. The first part goes out within 1 to 3 minutes and uses at most five tool calls: the issue or PR, the diff and one real record. Longer measurements run in the background and land in a later part. Each part adds one layer to the picture the last one drew.

1. **The task.** Who asked for what, with links. A before/after table on one real case. How to read any new value. The answer in 3 to 5 lines.
2. **Where the data comes from.** An overview diagram from the first source to the end user. Then one section per system, in order: decode it, show one real record, and note what matters later. Show the raw storage, the real extraction query with its completeness check, each transformation, and every ID decoded part by part.
3. **The problem.** Each root cause as one bold line with its evidence, a real failing case, how often it happens across all the data, and why the obvious fix fails.
4. **The solution.** What runs once and what runs every time, the rules it applies and why, a real run's counts, one record's whole journey, and traces of the key functions.
5. **The decisions.** One section per decision, titled as a question, with an options table (how it works, wins, losses, real numbers with their source), why this one, and when another would win.
6. **The runtime**, when it matters: processes, threads, phases with real times, memory.
7. **The close.** The verdict, corrections, what is not verified, and what deeper parts are left.

Real values go in tables with a "why", "meaning" or "check" column, at most five columns. A main term gets the key-term block from the core rules, plus who makes it, how it is made, one real record of it, and how it connects to its neighbors. Mark guesses where they stand. Put corrections in italics at the top of the next part.

## Diagrams

Draw them in a clean documentation style (white background, Nunito text with bold titles, thin outlines) with `scripts/diagram.py` in this skill's folder. It writes three files side by side: an `.svg`, an `.excalidraw` file to import on excalidraw.com and edit by hand, and a PNG rendered with headless Chrome, with no internet needed.

### 1. Choose each shape by what the thing is

Before drawing, list every thing in the diagram and what kind of thing it is. Then give each one the shape that says so, so a reader knows what it is before reading its label. Use the whole set; a diagram of only boxes hides what each part is.

| Shape | For | Examples |
|---|---|---|
| `person` | a user, a role or a team | you, a reviewer, the on-call team |
| `window` | a screen people look at | a web app, a dashboard, a chat window |
| `box` | a program, a service or a step | an API server, a CLI, "parse the file" |
| `stack` | many copies of the same thing | worker processes, a fleet of servers |
| `queue` | work waiting its turn | a job queue, a message queue |
| `database` | stored data | PostgreSQL, a cache, a key-value store |
| `document` | a file or a report | a config file, a PDF, a log |
| `cloud` | the internet or a service outside the system | a hosted API, a model provider, S3 |
| `diamond` | a decision | "valid?", "tool request?" |
| `ellipse` | where a flow starts or ends | "request arrives", "answer shown" |
| `group` | parts that live inside one thing (a dashed frame, drawn first) | the pieces of one program, one machine |

### 2. Draw it

```python
import sys
from pathlib import Path
sys.path.insert(0, "<this skill's folder>/scripts")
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
print(diagram.save(Path("<scratch folder>/overview")))  # the PNG's absolute path
```

- **Labels:** `label(shape, title, detail)` writes a bold title and one lighter detail line inside the shape; a `person` gets its label underneath. The title is a general role ("Database"), and the detail gives examples ("e.g. PostgreSQL, SQLite"). Protocol names, methods and other details go in the text, not in the shapes.
- **Arrows:** `connect(source, target, label)` draws a straight arrow when the two shapes share a row or a column, and otherwise one rounded right-angle bend that avoids other shapes. The label sits on the arrow's longest straight part. For any other route, `arrow(start, end, via=[...])` takes the shape's sides (`app.right`, `store.top`) and bend points.
- **What an arrow means:** the line says what kind of step it is: solid (the default) for a call or a step forward, `line="dashed"` for a reply or data coming back, and `line="dotted"` for something optional or indirect. The color says whose path it is: the main path (the loop, the usual path) takes the role color of the part that drives it, such as `color="blue"`, steps that involve the user take the user's color, and side trips stay gray.
- **Both directions:** when the steps are numbered or the two directions carry different things, use `round_trip(source, target, request, reply)`. It draws the request solid and the reply dashed, side by side, between straight-sided shapes in one row or column. When the diagram only shows who talks to whom, or next to a cloud, diamond or ellipse, use one `both_ways=True` arrow whose label names both directions ("prompt / reply").
- **Captions:** `caption(center_x, top, text)` names a column or a group in small gray text.
- **Order:** show what comes back: a request that waits for an answer gets its reply arrow, so the reader always sees where the flow goes next. When there is an order, number the steps (replies too), and give the place where the flow ends its own `ellipse`.
- **Layout:** keep it compact: gaps only as wide as their labels need (the check says when one is too short), and shapes only as big as their text. Draw a loop as a ring: forward along the top and down the right side, back along the bottom and up the left, so the cycle shows at a glance. Exits from the loop sit outside the ring, and a side trip (a database, a file) hangs off the part that makes it.

### 3. Check it

- `save` prints a line for every overlap it finds: a label too long for its arrow, text on text, an arrow through text, text running into another shape, or text that does not fit its shape. Fix the layout until it prints none: move shapes apart (the line says which arrow is too short), widen a shape, or shorten a label.
- Then look at the PNG yourself for what the check cannot see: arrows that point the wrong way, a flow that reads out of order, crowded corners.
- Show the PNG in the chat as a Markdown image with its absolute path, and give the `.excalidraw` and `.svg` paths. `python3 scripts/diagram.py <file>.svg` renders an edited `.svg` again. Publish a page only when the user asks for a link to share.

### Rules for every diagram

- One question per diagram, with a one-line caption under it in the text that states its point. Name systems and roles in plain words: no function names or line numbers.
- Build up: the first diagram is the core picture, and each next one is the same picture with one new layer, the old parts in the same places.
- Tie each color to one side or role across all diagrams (`text`, `gray`, `blue`, `orange`, `violet`), for its shapes and its arrows, and say what each means.
- Place everything on one grid, about 1100 pixels wide at most, and stack shapes that do not fit side by side.
- Where Chrome is missing, use a numbered list of steps, never ASCII art.
- Charts of data look like figures in a scientific paper. Real screenshots and product icons keep their own colors. Never use AI-generated pictures.

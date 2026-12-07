---
name: explain
description: Use when explaining code, a change or PR, a bug, a system, a data pipeline, a dataset, a file format or a design decision, when the user asks for a deep explanation ("deep explain", "dive deep", "explain deeply"), or when drawing a diagram or chart.
---

# Explain

After reading, the user can rebuild the whole picture without a follow-up question: what each piece is, where it comes from, what it looks like, what happens to it next, and why it was done this way. Show real things (rows, code, output, numbers) instead of describing them, and follow one real example through every part.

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

Draw them in Excalidraw's hand-drawn style with `scripts/diagram.py` in this skill's folder. It writes an editable `.excalidraw` file and renders a PNG through Excalidraw's own exporter, which needs Chrome and internet:

```python
import sys
from pathlib import Path
sys.path.insert(0, "<this skill's folder>/scripts")
from diagram import Diagram

diagram = Diagram()
user = diagram.person(0, 0, 70, 80, "violet")
diagram.label(user, "you", below=True)
agent = diagram.box(200, 0, 180, 80, "blue")
diagram.label(agent, "agent")
notes = diagram.database(510, -10, 120, 100, "orange")
diagram.label(notes, "notes")
diagram.arrow(user.right, agent.left, label="asks")
diagram.arrow(agent.right, notes.left, label="saves")
print(diagram.save(Path("<scratch folder>/overview")))  # the PNG's absolute path
```

- Show the PNG in the chat as a Markdown image with its absolute path, and give the `.excalidraw` path. Publish a page only when the user asks for a link to share. Dragging that file onto excalidraw.com keeps it editable with no upload. Make a share link only when asked, since that uploads a copy.
- `python3 scripts/diagram.py <file>.excalidraw [--theme light]` renders an edited file again.
- Draw each thing as what it is: `person` for a user or a team, `database` for stored data, `document` for a file or a report, `globe` for the web or an outside service, `diamond` for a decision, `ellipse` for a start or an end, and `box` for a program or a step. Each call returns the shape: start and end arrows at its sides (`user.right`, `agent.left`), put words in or under it with `label`, bend an arrow around other shapes with `via` points, and name an arrow with its `label`. A labeled arrow needs about 120 pixels of length.
- One question per diagram, with a one-line caption that states its point. The overview names systems and roles in plain words: no function names or line numbers.
- Build up: the first diagram is the core picture, and each next one is the same picture with one new layer, the old parts in the same places.
- Tie each color to one side or role across all diagrams (`text`, `gray`, `blue`, `orange`, `violet`), and say what each means.
- Place everything on one grid computed in code. Keep it under about 900 pixels wide so it fits the chat, and stack boxes that do not fit side by side.
- Look at the render before showing it: overlaps, cut-off text, labels touching edges, lines crossing text.
- Where Chrome or internet is missing, use a numbered list of steps, never ASCII art.
- Charts of data look like figures in a scientific paper. Real screenshots and product icons keep their own colors. Never use AI-generated pictures.

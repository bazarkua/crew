#!/usr/bin/env python3
# Draws clean, documentation-style diagrams as an .svg file, an .excalidraw file to import
# and edit on excalidraw.com, and a PNG for the chat. The PNG is a screenshot of the SVG
# taken by headless Chrome, so it needs no internet.

import argparse
import base64
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

Point = tuple[float, float]
Rect = tuple[float, float, float, float]  # left, top, right, bottom
Route = tuple[Point, list[Point], Point]  # start, bends, end
Element = dict[str, object]

# Nunito from Google Fonts (SIL Open Font License, see fonts/OFL.txt), cut down to Latin text
# and weights 400 to 800. The table gives each character's width at each weight, as a share
# of the font size, so text is measured exactly.
FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONT_FILE = FONT_DIR / "Nunito.woff2"
CHARACTER_WIDTHS = json.loads((FONT_DIR / "nunito-widths.json").read_text())
FONT = "Nunito, sans-serif"
TITLE_SIZE = 17
TITLE_WEIGHT = 800
DETAIL_SIZE = 15
DETAIL_WEIGHT = 500
LABEL_SIZE = 14
LABEL_WEIGHT = 700
SMALL_SIZE = 13
SMALL_WEIGHT = 600
LINE_GAP = 6
# Space between an arrow label's text and the edge of its white background.
LABEL_PADDING = 5
PADDING = 24
SCALE = 2
ARROW_GAP = 6
LABEL_GAP = 8
CORNER_RADIUS = 10
# Two shapes this much side by side (or stacked) get a straight arrow instead of a bend.
MIN_SHARED_SPAN = 12
STROKE = 1.5
INK = "#1f1f1f"
DETAIL_INK = "#444444"
LABEL_INK = "#333333"
LINE_INK = "#8a8a8a"
# Line patterns: solid for a call or a step, dashed for a reply or a return, dotted for
# something optional or indirect.
DASHES = {"solid": "", "dashed": "7 5", "dotted": "0.5 5"}
# Each role gets a fill and an outline. Tie one role to one side across all diagrams.
COLORS = {
    "text": ("#ffffff", INK),
    "gray": ("#f3f3f3", INK),
    "blue": ("#e3edf9", "#4a8fdc"),
    "orange": ("#fdeee3", "#e8590c"),
    "violet": ("#efeafc", "#6741d9"),
}
# Shares of a shape's size taken by its parts.
DATABASE_LID = 0.22
PERSON_HEAD = 0.36
DOCUMENT_FOLD = 0.25
QUEUE_SLOT = 0.3
# Parts measured in pixels or counted.
WINDOW_BAR = 22
STACK_OFFSET = 7
QUEUE_SLOTS = 3
# A labeled arrow keeps at least this much line on each side of its label.
LABEL_CLEARANCE = 16
# Space between the two arrows of a round trip, beyond what their labels take.
ROUND_TRIP_GAP = 14
# Shapes whose outline is not straight beside their center, so a side-shifted arrow would float.
CURVED_KINDS = {"cloud", "diamond", "ellipse", "person"}
# The .excalidraw copy: Nunito, Excalidraw's line height, and straight pieces per curve.
EXCALIDRAW_FONT = 6
EXCALIDRAW_LINE_HEIGHT = 1.25
CURVE_STEPS = 16
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
]


# Where a drawn shape sits. Its sides are the points arrows start and end at, and
# `bottom` moves down past a label written under the shape.
@dataclass(eq=False)
class Shape:
    x: float
    y: float
    width: float
    height: float
    kind: str = "box"
    label_below: float = field(default=0, init=False)
    # The Excalidraw group that holds the shape's parts and its label, so they move together.
    group: str = field(default="", init=False)

    @property
    def center(self) -> Point:
        return self.x + self.width / 2, self.y + self.height / 2

    # Where text inside the shape may go: below a database's lid or a window's title bar,
    # inside a cloud's body, on a stack's front card, left of a queue's slots.
    @property
    def text_area(self) -> Rect:
        left, top, right, bottom = self.x, self.y, self.x + self.width, self.y + self.height
        if self.kind == "database":
            return left, top + self.height * DATABASE_LID, right, bottom
        if self.kind == "window":
            return left, top + WINDOW_BAR, right, bottom
        if self.kind == "cloud":
            return left + self.width * 0.12, top + self.height * 0.25, right - self.width * 0.1, bottom
        if self.kind == "stack":
            return left, top + 2 * STACK_OFFSET, right - 2 * STACK_OFFSET, bottom
        if self.kind == "queue":
            return left, top, right - QUEUE_SLOTS * QUEUE_SLOT * self.height, bottom
        if self.kind in ("diamond", "ellipse"):
            return (left + self.width * 0.2, top + self.height * 0.2,
                    right - self.width * 0.2, bottom - self.height * 0.2)
        return left, top, right, bottom

    @property
    def text_center(self) -> Point:
        left, top, right, bottom = self.text_area
        return (left + right) / 2, (top + bottom) / 2

    @property
    def top(self) -> Point:
        return self.x + self.width / 2, self.y - ARROW_GAP

    @property
    def bottom(self) -> Point:
        return self.x + self.width / 2, self.y + self.height + self.label_below + ARROW_GAP

    @property
    def left(self) -> Point:
        return self.x - ARROW_GAP, self.y + self.height / 2

    @property
    def right(self) -> Point:
        return self.x + self.width + ARROW_GAP, self.y + self.height / 2


@dataclass
class Text:
    rect: Rect
    owner: Shape | None
    description: str


# Shapes that look like what they stand for, plus text and arrows between them.
class Diagram:
    def __init__(self) -> None:
        self.shapes: list[str] = []
        self.lines: list[str] = []
        self.texts: list[str] = []
        self.solid_shapes: list[Shape] = []
        self.placed_texts: list[Text] = []
        self.segments: list[tuple[Point, Point, Text | None]] = []
        self.problems: list[str] = []
        self.bounds = [float("inf"), float("inf"), float("-inf"), float("-inf")]
        self.scene: list[Element] = []
        self.arrow_inks: set[str] = set()

    # A program, a step or a component.
    def box(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        return self._shape(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" '
                           f'fill="{fill}" stroke="{outline}"/>', x, y, width, height,
                           parts=[scene_rect(x, y, width, height, outline, fill)])

    # Parts that belong together, such as the pieces inside one program. Draw it first.
    def group(self, x: float, y: float, width: float, height: float) -> Shape:
        shape = Shape(x, y, width, height)
        self.shapes.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="10" '
                           f'fill="none" stroke="#bbbbbb" stroke-dasharray="5 4"/>')
        self._add(scene_rect(x, y, width, height, "#bbbbbb", radius=10, strokeStyle="dashed"))
        self._grow((x, y, x + width, y + height))
        return shape

    # The start or the end of a flow.
    def ellipse(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        return self._shape(f'<ellipse cx="{x + width / 2}" cy="{y + height / 2}" rx="{width / 2}" '
                           f'ry="{height / 2}" fill="{fill}" stroke="{outline}"/>', x, y, width, height, "ellipse",
                           [scene_element("ellipse", x, y, width, height, outline, fill)])

    # A decision.
    def diamond(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        cx, cy = x + width / 2, y + height / 2
        points = f"{cx},{y} {x + width},{cy} {cx},{y + height} {x},{cy}"
        return self._shape(f'<polygon points="{points}" fill="{fill}" stroke="{outline}"/>',
                           x, y, width, height, "diamond",
                           [scene_element("diamond", x, y, width, height, outline, fill)])

    # Stored data, drawn as a cylinder.
    def database(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        rx, ry = width / 2, height * DATABASE_LID / 2
        right, bottom = x + width, y + height - ry
        body = (f"M{x},{y + ry} L{x},{bottom} A{rx},{ry} 0 0 0 {right},{bottom} "
                f"L{right},{y + ry} A{rx},{ry} 0 0 0 {x},{y + ry} Z")
        lid = f'<ellipse cx="{x + rx}" cy="{y + ry}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{outline}"/>'
        body_points = ([(x, y + ry)] + arc(x + rx, bottom, rx, ry, math.pi, 0)
                       + arc(x + rx, y + ry, rx, ry, 0, -math.pi))
        return self._shape(f'<path d="{body}" fill="{fill}" stroke="{outline}"/>{lid}', x, y, width, height,
                           "database", [scene_path(body_points, outline, fill),
                                        scene_element("ellipse", x, y, width, 2 * ry, outline, fill)])

    # A user or a team, drawn as head and shoulders.
    def person(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        head = height * PERSON_HEAD
        shoulders_top = y + head + height * 0.08
        bottom = y + height
        body = (f"M{x},{bottom} A{width / 2},{bottom - shoulders_top} 0 0 1 {x + width},{bottom} Z")
        shoulders = arc(x + width / 2, bottom, width / 2, bottom - shoulders_top, math.pi, 2 * math.pi)
        return self._shape(f'<circle cx="{x + width / 2}" cy="{y + head / 2}" r="{head / 2}" '
                           f'fill="{fill}" stroke="{outline}"/>'
                           f'<path d="{body}" fill="{fill}" stroke="{outline}"/>', x, y, width, height, "person",
                           [scene_element("ellipse", x + (width - head) / 2, y, head, head, outline, fill),
                            scene_path([*shoulders, shoulders[0]], outline, fill)])

    # A file or a report: a page with a folded corner.
    def document(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        fold = min(width, height) * DOCUMENT_FOLD
        right, bottom = x + width, y + height
        page = f"M{x},{y} L{right - fold},{y} L{right},{y + fold} L{right},{bottom} L{x},{bottom} Z"
        corner = f"M{right - fold},{y} L{right - fold},{y + fold} L{right},{y + fold}"
        page_points = [(x, y), (right - fold, y), (right, y + fold), (right, bottom), (x, bottom), (x, y)]
        corner_points = [(right - fold, y), (right - fold, y + fold), (right, y + fold)]
        return self._shape(f'<path d="{page}" fill="{fill}" stroke="{outline}"/>'
                           f'<path d="{corner}" fill="none" stroke="{outline}"/>', x, y, width, height,
                           "document", [scene_path(page_points, outline, fill),
                                        scene_path(corner_points, outline)])

    # The internet or a service outside the system, e.g. a hosted API.
    def cloud(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        # Four curves, each as two control points and an end, as shares of the width and height.
        start = (x + width * 0.22, y + height)
        curves = [[(x + width * cx, y + height * cy) for cx, cy in curve] for curve in (
            ((-0.02, 1), (-0.04, 0.52), (0.16, 0.48)),
            ((0.14, 0.12), (0.46, -0.04), (0.56, 0.2)),
            ((0.7, 0.02), (0.94, 0.16), (0.88, 0.46)),
            ((1.04, 0.52), (1.02, 1), (0.8, 1)),
        )]
        outline_path = f"M{start[0]},{start[1]} " + " ".join(
            "C" + " ".join(f"{px},{py}" for px, py in curve) for curve in curves) + " Z"
        points = [start]
        for curve in curves:
            points += bezier(points[-1], *curve)[1:]
        return self._shape(f'<path d="{outline_path}" fill="{fill}" stroke="{outline}"/>',
                           x, y, width, height, "cloud", [scene_path([*points, start], outline, fill)])

    # A screen people look at: an app window, a web page, a dashboard.
    def window(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        dots = "".join(f'<circle cx="{x + 14 + 12 * i}" cy="{y + WINDOW_BAR / 2}" r="3.5" '
                       f'fill="none" stroke="{outline}"/>' for i in range(3))
        return self._shape(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" '
                           f'fill="{fill}" stroke="{outline}"/>'
                           f'<line x1="{x}" y1="{y + WINDOW_BAR}" x2="{x + width}" y2="{y + WINDOW_BAR}" '
                           f'stroke="{outline}"/>{dots}', x, y, width, height, "window",
                           [scene_rect(x, y, width, height, outline, fill),
                            scene_path([(x, y + WINDOW_BAR), (x + width, y + WINDOW_BAR)], outline),
                            *(scene_element("ellipse", x + 10.5 + 12 * i, y + WINDOW_BAR / 2 - 3.5, 7, 7,
                                            outline) for i in range(3))])

    # Many copies of the same thing, e.g. worker processes or a fleet of servers.
    def stack(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        card_width, card_height = width - 2 * STACK_OFFSET, height - 2 * STACK_OFFSET
        cards = "".join(f'<rect x="{x + STACK_OFFSET * i}" y="{y + STACK_OFFSET * (2 - i)}" '
                        f'width="{card_width}" height="{card_height}" rx="6" fill="{fill}" '
                        f'stroke="{outline}"/>' for i in (2, 1, 0))
        return self._shape(cards, x, y, width, height, "stack",
                           [scene_rect(x + STACK_OFFSET * i, y + STACK_OFFSET * (2 - i), card_width,
                                       card_height, outline, fill) for i in (2, 1, 0)])

    # Work waiting its turn, e.g. a message queue or a job queue.
    def queue(self, x: float, y: float, width: float, height: float, color: str = "text") -> Shape:
        fill, outline = COLORS[color]
        slot = height * QUEUE_SLOT
        slots = "".join(f'<line x1="{x + width - slot * i}" y1="{y}" x2="{x + width - slot * i}" '
                        f'y2="{y + height}" stroke="{outline}"/>' for i in range(1, QUEUE_SLOTS + 1))
        return self._shape(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" '
                           f'fill="{fill}" stroke="{outline}"/>{slots}', x, y, width, height, "queue",
                           [scene_rect(x, y, width, height, outline, fill),
                            *(scene_path([(x + width - slot * i, y), (x + width - slot * i, y + height)],
                                         outline) for i in range(1, QUEUE_SLOTS + 1))])

    # A bold title (a general role) and an optional lighter detail ("e.g. Claude Code"),
    # inside the shape. Only a person, which has no room inside, gets its label underneath.
    def label(self, shape: Shape, title: str, detail: str = "") -> None:
        below = shape.kind == "person"
        lines = [(line, TITLE_SIZE, TITLE_WEIGHT) for line in title.split("\n") if line]
        lines += [(line, DETAIL_SIZE, DETAIL_WEIGHT) for line in detail.split("\n") if line]
        height = sum(size + LINE_GAP for _, size, _ in lines) - LINE_GAP
        center_x, center_y = shape.text_center
        top = shape.y + shape.height + LABEL_GAP if below else center_y - height / 2
        if below:
            shape.label_below = LABEL_GAP + height
        for line, size, weight in lines:
            self._text(center_x, top, line, size, weight, INK, shape)
            self._add(scene_text(center_x, top, line, size, INK), shape.group)
            top += size + LINE_GAP

    # A small gray caption, such as a column name under a group.
    def caption(self, center_x: float, top: float, content: str) -> None:
        self._text(center_x, top, content, SMALL_SIZE, SMALL_WEIGHT, DETAIL_INK, None)
        self._add(scene_text(center_x, top, content, SMALL_SIZE, DETAIL_INK))

    # An arrow from one shape to another: straight when they line up, otherwise one
    # rounded right-angle bend. Use `arrow` with `via` points for any other route.
    def connect(self, source: Shape, target: Shape, label: str = "", both_ways: bool = False,
                line: str = "solid", color: str = "gray") -> None:
        others = [shape_rect(shape) for shape in self.solid_shapes if shape not in (source, target)]
        routes = candidate_routes(source, target)
        start, via, end = next((r for r in routes if not blocked(r, others)), routes[0])
        self.arrow(start, end, via=via, label=label, both_ways=both_ways, line=line, color=color)

    # A request and its reply: two straight arrows side by side, the reply dashed. It needs
    # two straight-sided shapes in one row or column, wide enough for both arrows.
    def round_trip(self, source: Shape, target: Shape, request: str, reply: str,
                   color: str = "gray") -> None:
        (start_x, start_y), via, (end_x, end_y) = candidate_routes(source, target)[0]
        across = start_y == end_y
        if across:
            low, high = max(source.y, target.y), min(source.bottom[1], target.bottom[1]) - ARROW_GAP
        else:
            low, high = max(source.x, target.x), min(source.right[0], target.right[0]) - ARROW_GAP
        # Each label sits on its line, so the lines are a label's height (across) or width apart.
        apart = ROUND_TRIP_GAP + (label_height() if across else max(map(label_width, (request, reply))))
        middle = start_y if across else start_x
        first, second = middle - apart / 2, middle + apart / 2
        if via or {source.kind, target.kind} & CURVED_KINDS or first < low or second > high:
            self.problems.append(f"{request!r} and {reply!r} need two straight-sided shapes "
                                 f"in one row or column, with room for both arrows")
            return
        if across:
            self.arrow((start_x, first), (end_x, first), label=request, color=color)
            self.arrow((end_x, second), (start_x, second), label=reply, line="dashed", color=color)
        else:
            self.arrow((first, start_y), (first, end_y), label=request, color=color)
            self.arrow((second, end_y), (second, start_y), label=reply, line="dashed", color=color)

    # An arrow that bends at each `via` point. Its label sits on its longest straight part.
    # `color` takes a role color for the main path; side paths stay gray.
    def arrow(self, start: Point, end: Point, via: Sequence[Point] = (), label: str = "",
              both_ways: bool = False, line: str = "solid", color: str = "gray") -> None:
        points = [start, *via, end]
        ink = LINE_INK if color == "gray" else COLORS[color][1]
        self.arrow_inks.add(ink)
        head = f"url(#head-{ink[1:]})"
        heads = f'marker-end="{head}"' + (f' marker-start="{head}"' if both_ways else "")
        dash = f' stroke-dasharray="{DASHES[line]}" stroke-linecap="round"' if DASHES[line] else ""
        self.lines.append(f'<path d="{rounded_path(points)}" fill="none" stroke="{ink}" '
                          f'stroke-linejoin="round" {heads}{dash}/>')
        scene_points, label_text = points, None
        if label:
            middle = (len(points) - 2) / 2
            segment = max(range(len(points) - 1),
                          key=lambda i: (distance(points[i], points[i + 1]), -abs(i - middle)))
            (from_x, from_y), (to_x, to_y) = points[segment], points[segment + 1]
            mid_x, mid_y = (from_x + to_x) / 2, (from_y + to_y) / 2
            width, height = label_width(label), label_height()
            # A label sits across a vertical line, so there it needs the text's height, not its width.
            vertical = abs(from_x - to_x) < abs(from_y - to_y)
            needed = (height if vertical else width) + 2 * LABEL_CLEARANCE
            if distance(points[segment], points[segment + 1]) < needed:
                self.problems.append(f"the arrow labeled {label!r} is too short for its label")
            self.texts.append(f'<rect x="{mid_x - width / 2}" y="{mid_y - height / 2}" '
                              f'width="{width}" height="{height}" rx="4" fill="#ffffff"/>')
            label_text = self._text(mid_x, mid_y - LABEL_SIZE / 2, label, LABEL_SIZE, LABEL_WEIGHT,
                                    LABEL_INK, None)
            scene_points = excalidraw_label_points(points, segment, (mid_x, mid_y))
        scene_arrow = self._add(scene_path(scene_points, ink, kind="arrow", endArrowhead="arrow",
                                           startArrowhead="arrow" if both_ways else None,
                                           strokeStyle=line))
        if label:
            scene_label = self._add(scene_text(mid_x, mid_y - LABEL_SIZE / 2, label, LABEL_SIZE, LABEL_INK,
                                               containerId=scene_arrow["id"], verticalAlign="middle"))
            scene_arrow["boundElements"] = [{"id": scene_label["id"], "type": "text"}]
        for a, b in zip(points, points[1:]):
            self.segments.append((a, b, label_text))
            self._grow((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))

    def save(self, path: Path) -> Path:
        for problem in self.overlaps():
            print(f"overlap: {problem}", file=sys.stderr)
        left, top, right, bottom = self.bounds
        width, height = right - left + 2 * PADDING, bottom - top + 2 * PADDING
        font = base64.b64encode(FONT_FILE.read_bytes()).decode()
        heads = "".join(f'<marker id="head-{ink[1:]}" viewBox="0 0 10 10" refX="9" refY="5" '
                        f'markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
                        f'<path d="M1,1 L9,5 L1,9" fill="none" stroke="{ink}" stroke-width="1.5" '
                        f'stroke-linecap="round" stroke-linejoin="round"/></marker>'
                        for ink in sorted(self.arrow_inks))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
               f'viewBox="{left - PADDING} {top - PADDING} {width} {height}" '
               f'font-family="{FONT}" stroke-width="{STROKE}">\n'
               f'<defs><style>@font-face{{font-family:Nunito;font-weight:400 800;'
               f'src:url(data:font/woff2;base64,{font}) format("woff2")}}</style>{heads}</defs>\n'
               f'<rect x="{left - PADDING}" y="{top - PADDING}" width="{width}" height="{height}" '
               f'fill="#ffffff"/>\n' + "\n".join(self.shapes + self.lines + self.texts) + "\n</svg>\n")
        svg_path = path.with_suffix(".svg")
        svg_path.write_text(svg)
        scene = {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
                 "elements": self.scene, "appState": {"viewBackgroundColor": "#ffffff"}, "files": {}}
        path.with_suffix(".excalidraw").write_text(json.dumps(scene, indent=1))
        return render(svg_path)

    # Arrows too short for their labels, text on text, an arrow through text, text running
    # into a shape it does not belong to, and text that does not fit its shape.
    def overlaps(self) -> list[str]:
        problems = list(self.problems)
        for i, first in enumerate(self.placed_texts):
            for second in self.placed_texts[i + 1:]:
                if intersects(first.rect, second.rect):
                    problems.append(f"text {first.description!r} touches text {second.description!r}")
            for shape in self.solid_shapes:
                if shape is not first.owner and intersects(first.rect, shape_rect(shape)):
                    problems.append(f"text {first.description!r} runs into a shape at {shape.center}")
            owner = first.owner
            if owner and owner.kind != "person" and not contains(owner.text_area, first.rect):
                problems.append(f"text {first.description!r} does not fit inside its shape")
        for a, b, own_label in self.segments:
            for text in self.placed_texts:
                if text is not own_label and segment_crosses(a, b, text.rect):
                    problems.append(f"an arrow from {a} to {b} crosses text {text.description!r}")
        return problems

    def _shape(self, markup: str, x: float, y: float, width: float, height: float,
               kind: str = "box", parts: Sequence[Element] = ()) -> Shape:
        shape = Shape(x, y, width, height, kind)
        shape.group = f"shape-{len(self.solid_shapes)}"
        for part in parts:
            self._add(part, shape.group)
        self.shapes.append(markup)
        self.solid_shapes.append(shape)
        self._grow(shape_rect(shape))
        return shape

    def _add(self, element: Element, group: str = "") -> Element:
        number = len(self.scene) + 1
        element |= {"id": f"{element['type']}-{number}", "seed": number, "versionNonce": number,
                    "groupIds": [group] if group else []}
        self.scene.append(element)
        return element

    def _text(self, center_x: float, top: float, content: str, size: int, weight: int,
              color: str, owner: Shape | None) -> Text:
        self.texts.append(f'<text x="{center_x}" y="{top + size * 0.8}" font-size="{size}" '
                          f'font-weight="{weight}" fill="{color}" text-anchor="middle">{escape(content)}</text>')
        half_width = text_width(content, size, weight) / 2
        text = Text((center_x - half_width, top, center_x + half_width, top + size), owner, content)
        self.placed_texts.append(text)
        self._grow(text.rect)
        return text

    def _grow(self, rect: Rect) -> None:
        self.bounds = [min(self.bounds[0], rect[0]), min(self.bounds[1], rect[1]),
                       max(self.bounds[2], rect[2]), max(self.bounds[3], rect[3])]


# Straight across when the shapes share a row, straight down when they share a column,
# otherwise one bend: out of a side and into a top or bottom, or the other way round.
def candidate_routes(source: Shape, target: Shape) -> list[Route]:
    source_bottom, target_bottom = source.bottom[1] - ARROW_GAP, target.bottom[1] - ARROW_GAP
    row = shared_span(source.y, source.y + source.height, target.y, target.y + target.height,
                      source.center[1], target.center[1])
    if row is not None:
        if target.x > source.x:
            return [((source.right[0], row), [], (target.left[0], row))]
        return [((source.left[0], row), [], (target.right[0], row))]
    column = shared_span(source.x, source.x + source.width, target.x, target.x + target.width,
                         source.center[0], target.center[0])
    if column is not None:
        if target.y > source.y:
            return [((column, source_bottom + ARROW_GAP), [], (column, target.y - ARROW_GAP))]
        return [((column, source.y - ARROW_GAP), [], (column, target_bottom + ARROW_GAP))]
    going_right, going_down = target.x > source.x, target.y > source.y
    side_start = source.right if going_right else source.left
    target_x = target.center[0]
    top_end = (target_x, target.y - ARROW_GAP) if going_down else (target_x, target_bottom + ARROW_GAP)
    vertical_start = source.bottom if going_down else source.top
    side_end = target.left if going_right else target.right
    return [(side_start, [(target_x, side_start[1])], top_end),
            (vertical_start, [(vertical_start[0], side_end[1])], side_end)]


# An Excalidraw element. `Diagram._add` gives it an id and a group.
def scene_element(kind: str, x: float, y: float, width: float, height: float, outline: str,
                  fill: str = "transparent", **fields: object) -> Element:
    return {"type": kind, "x": x, "y": y, "width": width, "height": height, "angle": 0,
            "strokeColor": outline, "backgroundColor": fill, "fillStyle": "solid",
            "strokeWidth": STROKE, "strokeStyle": "solid", "roughness": 0, "opacity": 100,
            "frameId": None, "roundness": None, "version": 1, "isDeleted": False,
            "boundElements": [], "updated": 1, "link": None, "locked": False, **fields}


def scene_rect(x: float, y: float, width: float, height: float, outline: str,
               fill: str = "transparent", radius: float = 6, **fields: object) -> Element:
    return scene_element("rectangle", x, y, width, height, outline, fill,
                         roundness={"type": 3, "value": radius}, **fields)


# A line through the points. One that ends where it starts is a closed shape Excalidraw fills.
def scene_path(points: Sequence[Point], outline: str, fill: str = "transparent",
               kind: str = "line", **fields: object) -> Element:
    (start_x, start_y), xs, ys = points[0], [x for x, _ in points], [y for _, y in points]
    return scene_element(kind, start_x, start_y, max(xs) - min(xs), max(ys) - min(ys), outline, fill,
                         **({"points": [[x - start_x, y - start_y] for x, y in points],
                             "polygon": points[0] == points[-1], "startBinding": None, "endBinding": None,
                             "startArrowhead": None, "endArrowhead": None, "lastCommittedPoint": None}
                            | fields))


# One line of centered text. Excalidraw has no bold, so titles keep only their bigger size.
def scene_text(center_x: float, top: float, content: str, size: int, color: str,
               **fields: object) -> Element:
    width, height = text_width(content, size, 400), size * EXCALIDRAW_LINE_HEIGHT
    return scene_element("text", center_x - width / 2, top - (height - size) / 2, width, height, color,
                         **({"text": content, "originalText": content, "fontSize": size,
                             "fontFamily": EXCALIDRAW_FONT, "textAlign": "center", "verticalAlign": "top",
                             "containerId": None, "lineHeight": EXCALIDRAW_LINE_HEIGHT,
                             "autoResize": True} | fields))


# Points along an ellipse from one angle to another; angles grow clockwise, as y grows down.
def arc(center_x: float, center_y: float, radius_x: float, radius_y: float,
        start: float, end: float) -> list[Point]:
    angles = (start + (end - start) * step / CURVE_STEPS for step in range(CURVE_STEPS + 1))
    return [(center_x + radius_x * math.cos(angle), center_y + radius_y * math.sin(angle))
            for angle in angles]


# Points along a cubic Bézier curve, the kind SVG's "C" command draws.
def bezier(start: Point, control1: Point, control2: Point, end: Point) -> list[Point]:
    points = []
    for step in range(CURVE_STEPS + 1):
        t = step / CURVE_STEPS
        weights = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3)
        controls = (start, control1, control2, end)
        points.append((sum(w * p[0] for w, p in zip(weights, controls)),
                       sum(w * p[1] for w, p in zip(weights, controls))))
    return points


# Excalidraw puts an arrow's label on the arrow's middle point when it has an odd number of
# points, and on the middle line's center when it has an even number. So unless the label is
# already there, its spot joins the arrow, with extra points on its line until it is the middle.
def excalidraw_label_points(points: Sequence[Point], segment: int, spot: Point) -> list[Point]:
    if len(points) % 2 == 0 and segment == len(points) // 2 - 1:
        return list(points)
    before, after = list(points[:segment + 1]), list(points[segment + 1:])
    missing = len(before) - len(after)
    low, high = (spot, after[0]) if missing > 0 else (before[-1], spot)
    extra = [(low[0] + (high[0] - low[0]) * i / (abs(missing) + 1),
              low[1] + (high[1] - low[1]) * i / (abs(missing) + 1)) for i in range(1, abs(missing) + 1)]
    return [*before, spot, *extra, *after] if missing > 0 else [*before, *extra, spot, *after]


def text_width(content: str, size: int, weight: int) -> float:
    widths = CHARACTER_WIDTHS[str(weight)]
    return size * sum(widths.get(character, widths["M"]) for character in content)


def label_width(label: str) -> float:
    return text_width(label, LABEL_SIZE, LABEL_WEIGHT) + 2 * LABEL_PADDING


def label_height() -> float:
    return LABEL_SIZE + 2 * LABEL_PADDING


# Where two ranges overlap enough for a straight line: a center when one fits, else the middle.
def shared_span(first_low: float, first_high: float, second_low: float, second_high: float,
                first_center: float, second_center: float) -> float | None:
    low, high = max(first_low, second_low), min(first_high, second_high)
    if high - low < MIN_SHARED_SPAN:
        return None
    for center in (first_center, second_center):
        if low <= center <= high:
            return center
    return (low + high) / 2


# A path through the points with each corner rounded off.
def rounded_path(points: Sequence[Point]) -> str:
    commands = [f"M{points[0][0]},{points[0][1]}"]
    for before, corner, after in zip(points, points[1:], points[2:]):
        radius = min(CORNER_RADIUS, distance(before, corner) / 2, distance(corner, after) / 2)
        entry = toward(corner, before, radius)
        exit_ = toward(corner, after, radius)
        commands.append(f"L{entry[0]},{entry[1]} Q{corner[0]},{corner[1]} {exit_[0]},{exit_[1]}")
    commands.append(f"L{points[-1][0]},{points[-1][1]}")
    return " ".join(commands)


def distance(a: Point, b: Point) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def toward(origin: Point, target: Point, length: float) -> Point:
    span = distance(origin, target) or 1
    return (origin[0] + (target[0] - origin[0]) * length / span,
            origin[1] + (target[1] - origin[1]) * length / span)


def shape_rect(shape: Shape) -> Rect:
    return shape.x, shape.y, shape.x + shape.width, shape.y + shape.height


def intersects(first: Rect, second: Rect) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


def blocked(route: Route, obstacles: list[Rect]) -> bool:
    start, via, end = route
    points = [start, *via, end]
    return any(segment_crosses(a, b, rect) for a, b in zip(points, points[1:]) for rect in obstacles)


def contains(outer: Rect, inner: Rect) -> bool:
    return outer[0] <= inner[0] and outer[1] <= inner[1] and inner[2] <= outer[2] and inner[3] <= outer[3]


def segment_crosses(a: Point, b: Point, rect: Rect) -> bool:
    steps = max(1, int(distance(a, b) // 3))
    return any(rect[0] <= a[0] + (b[0] - a[0]) * i / steps <= rect[2]
               and rect[1] <= a[1] + (b[1] - a[1]) * i / steps <= rect[3]
               for i in range(steps + 1))


def render(svg_path: Path) -> Path:
    svg = svg_path.read_text()
    size = re.search(r'<svg[^>]*width="(\d+)"[^>]*height="(\d+)"', svg)
    if not size:
        sys.exit(f"{svg_path} has no width and height on its <svg> tag.")
    width, height = size.groups()
    png_path = svg_path.with_suffix(".png").resolve()
    with tempfile.TemporaryDirectory() as work_dir:
        page_path = Path(work_dir) / "render.html"
        page_path.write_text(f'<!doctype html><html><body style="margin:0">{svg}</body></html>')
        subprocess.run(
            [find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=2000",
             f"--force-device-scale-factor={SCALE}", f"--window-size={width},{height}",
             f"--screenshot={png_path}", page_path.as_uri()],
            capture_output=True, check=True,
        )
    return png_path


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if found := shutil.which(candidate):
            return found
    sys.exit("No Chrome or Chromium found to render the diagram.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render an edited .svg diagram to a PNG next to it.")
    parser.add_argument("svg", type=Path)
    print(render(parser.parse_args().svg))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# Draws hand-drawn diagrams as an editable .excalidraw file plus a PNG for the chat.
# The PNG comes from Excalidraw's own exporter running in headless Chrome, so it
# matches what excalidraw.com shows when the file is opened there.

import argparse
import base64
import json
import math
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from string import Template
from typing import Literal

Theme = Literal["dark", "light"]
Point = tuple[float, float]
Element = dict[str, object]

EXPORT_LIBRARY = "https://cdn.jsdelivr.net/npm/@excalidraw/utils@0.1.9/dist/prod/index.js"
EXCALIFONT = 5
LINE_HEIGHT = 1.25
# Average Excalifont glyph width as a share of the font size: close enough to
# center labels, and excalidraw.com measures text again when the file is opened.
GLYPH_WIDTH = 0.55
PADDING = 24
SCALE = 2
# Virtual time in headless Chrome, long enough for a cold download of the exporter.
RENDER_BUDGET_MS = 60_000
# Now and then the download still outlasts the budget and the page stays empty.
RENDER_ATTEMPTS = 2
# Arrows stop this far from a shape's side, as they do on excalidraw.com.
ARROW_GAP = 8
ARROW_LABEL_SIZE = 16
LABEL_GAP = 6
# Shares of a shape's size taken by its parts.
DATABASE_LID = 0.22
PERSON_HEAD = 0.42
PERSON_NECK = 0.05
DOCUMENT_FOLD = 0.25
GLOBE_MERIDIAN = 0.45
# Points on each half ellipse. Excalidraw draws a smooth curve through them.
ARC_POINTS = 9
# Light-theme values. The dark export shifts them the way excalidraw.com's dark mode does.
COLORS = {
    "text": "#1e1e1e",
    "gray": "#868e96",
    "blue": "#1971c2",
    "orange": "#e8590c",
    "violet": "#6741d9",
}
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
]
RENDER_PAGE = Template("""<!doctype html><html><body><pre id="result"></pre><script type="module">
const result = document.getElementById("result");
const fail = (reason) => { result.textContent = "error: " + reason; };
addEventListener("error", (event) => fail(event.message));
addEventListener("unhandledrejection", (event) => fail(event.reason));
const { exportScene } = await import("$library");
const png = await exportScene({ data: $scene, type: "png",
  config: { theme: "$theme", padding: $padding, scale: $scale } });
const reader = new FileReader();
reader.onload = () => { result.textContent = reader.result; };
reader.readAsDataURL(png);
</script></body></html>""")


# Where a drawn shape sits. Its sides are the points arrows start and end at.
@dataclass(frozen=True)
class Shape:
    x: float
    y: float
    width: float
    height: float

    @property
    def center(self) -> Point:
        return self.x + self.width / 2, self.y + self.height / 2

    @property
    def top(self) -> Point:
        return self.x + self.width / 2, self.y - ARROW_GAP

    @property
    def bottom(self) -> Point:
        return self.x + self.width / 2, self.y + self.height + ARROW_GAP

    @property
    def left(self) -> Point:
        return self.x - ARROW_GAP, self.y + self.height / 2

    @property
    def right(self) -> Point:
        return self.x + self.width + ARROW_GAP, self.y + self.height / 2


# Shapes that look like what they stand for, plus text and arrows between them.
class Diagram:
    def __init__(self) -> None:
        self.elements: list[Element] = []

    # A program, a step or a component.
    def box(self, x: float, y: float, width: float, height: float,
            color: str = "text", dashed: bool = False) -> Shape:
        self._add("rectangle", x, y, width, height, color, dashed)
        return Shape(x, y, width, height)

    # The start or the end of a flow.
    def ellipse(self, x: float, y: float, width: float, height: float,
                color: str = "text", dashed: bool = False) -> Shape:
        self._add("ellipse", x, y, width, height, color, dashed)
        return Shape(x, y, width, height)

    # A decision.
    def diamond(self, x: float, y: float, width: float, height: float,
                color: str = "text", dashed: bool = False) -> Shape:
        self._add("diamond", x, y, width, height, color, dashed)
        return Shape(x, y, width, height)

    # Stored data, drawn as a cylinder.
    def database(self, x: float, y: float, width: float, height: float,
                 color: str = "text") -> Shape:
        lid = height * DATABASE_LID
        group = self._new_group()
        self._add("ellipse", x, y, width, lid, color, False, groupIds=[group])
        for side in (x, x + width):
            self._path("line", [(side, y + lid / 2), (side, y + height - lid / 2)], color,
                       groupIds=[group])
        self._path("line", half_ellipse(x, y + height - lid, width, lid, lower=True), color,
                   roundness={"type": 2}, groupIds=[group])
        return Shape(x, y, width, height)

    # A user or a team, drawn as head and shoulders.
    def person(self, x: float, y: float, width: float, height: float,
               color: str = "text") -> Shape:
        head = height * PERSON_HEAD
        body_top = y + head + height * PERSON_NECK
        bottom = y + height
        group = self._new_group()
        self._add("ellipse", x + (width - head) / 2, y, head, head, color, False,
                  groupIds=[group])
        self._path("line", half_ellipse(x, body_top, width, 2 * (bottom - body_top), lower=False),
                   color, roundness={"type": 2}, groupIds=[group])
        self._path("line", [(x, bottom), (x + width, bottom)], color, groupIds=[group])
        return Shape(x, y, width, height)

    # A file or a report: a page with a folded corner.
    def document(self, x: float, y: float, width: float, height: float,
                 color: str = "text") -> Shape:
        fold = min(width, height) * DOCUMENT_FOLD
        right, bottom = x + width, y + height
        group = self._new_group()
        page = [(x, y), (right - fold, y), (right, y + fold), (right, bottom), (x, bottom), (x, y)]
        self._path("line", page, color, groupIds=[group])
        self._path("line", [(right - fold, y), (right - fold, y + fold), (right, y + fold)], color,
                   groupIds=[group])
        return Shape(x, y, width, height)

    # The web, or a service outside the system.
    def globe(self, x: float, y: float, width: float, height: float,
              color: str = "text") -> Shape:
        meridian = width * GLOBE_MERIDIAN
        group = self._new_group()
        self._add("ellipse", x, y, width, height, color, False, groupIds=[group])
        self._add("ellipse", x + (width - meridian) / 2, y, meridian, height, color, False,
                  groupIds=[group])
        self._path("line", [(x, y + height / 2), (x + width, y + height / 2)], color,
                   groupIds=[group])
        return Shape(x, y, width, height)

    def text(self, center_x: float, top: float, content: str,
             size: int = 20, color: str = "text") -> None:
        self._text(center_x, top, content, size, color)

    # Text centered in a shape, or under it for shapes with no room inside.
    def label(self, shape: Shape, content: str, size: int = 20, color: str = "text",
              below: bool = False) -> None:
        center_x, center_y = shape.center
        if below:
            top = shape.y + shape.height + LABEL_GAP
        else:
            top = center_y - text_height(content, size) / 2
        self._text(center_x, top, content, size, color)

    # An arrow that bends at each `via` point, with an optional label on its middle part.
    def arrow(self, start: Point, end: Point, color: str = "text", dashed: bool = False,
              via: Sequence[Point] = (), label: str = "") -> None:
        points = [start, *via, end]
        arrow = self._path("arrow", points, color, dashed, endArrowhead="arrow")
        if label:
            middle = (len(points) - 1) // 2
            (from_x, from_y), (to_x, to_y) = points[middle], points[middle + 1]
            label_top = (from_y + to_y) / 2 - text_height(label, ARROW_LABEL_SIZE) / 2
            self._text((from_x + to_x) / 2, label_top, label, ARROW_LABEL_SIZE, color,
                       container=arrow)

    def save(self, path: Path, theme: Theme = "dark") -> Path:
        scene_path = path.with_suffix(".excalidraw")
        scene = {
            "type": "excalidraw",
            "version": 2,
            "source": "https://excalidraw.com",
            "elements": self.elements,
            "appState": {"viewBackgroundColor": "#ffffff"},
            "files": {},
        }
        scene_path.write_text(json.dumps(scene, indent=1))
        return render(scene_path, theme)

    def _new_group(self) -> str:
        # Parts of one shape share a group, so excalidraw.com moves them together.
        return f"group-{len(self.elements)}"

    def _text(self, center_x: float, top: float, content: str, size: int, color: str,
              container: Element | None = None) -> None:
        width = max(len(line) for line in content.split("\n")) * size * GLYPH_WIDTH
        text = self._add("text", center_x - width / 2, top, width, text_height(content, size),
                         color, False, text=content, originalText=content, fontSize=size,
                         fontFamily=EXCALIFONT, textAlign="center",
                         verticalAlign="top" if container is None else "middle",
                         containerId=None if container is None else container["id"],
                         lineHeight=LINE_HEIGHT, autoResize=True)
        if container is not None:
            container["boundElements"] = [{"id": text["id"], "type": "text"}]

    def _path(self, kind: str, points: Sequence[Point], color: str, dashed: bool = False,
              **fields: object) -> Element:
        start_x, start_y = points[0]
        xs = [point_x for point_x, _ in points]
        ys = [point_y for _, point_y in points]
        line_fields: Element = {
            "points": [[point_x - start_x, point_y - start_y] for point_x, point_y in points],
            "startBinding": None, "endBinding": None, "startArrowhead": None,
            "endArrowhead": None, "lastCommittedPoint": None,
        }
        return self._add(kind, start_x, start_y, max(xs) - min(xs), max(ys) - min(ys), color,
                         dashed, **(line_fields | fields))

    def _add(self, kind: str, x: float, y: float, width: float, height: float,
             color: str, dashed: bool, **fields: object) -> Element:
        element: Element = {
            "id": f"{kind}-{len(self.elements)}", "type": kind,
            "x": x, "y": y, "width": width, "height": height, "angle": 0,
            "strokeColor": COLORS[color], "backgroundColor": "transparent",
            "fillStyle": "solid", "strokeWidth": 1.5,
            "strokeStyle": "dashed" if dashed else "solid",
            "roughness": 1, "opacity": 100, "groupIds": [], "frameId": None,
            "roundness": None, "seed": random.randint(1, 2**31), "version": 1,
            "versionNonce": random.randint(1, 2**31), "isDeleted": False,
            "boundElements": [], "updated": 1, "link": None, "locked": False,
            **fields,
        }
        self.elements.append(element)
        return element


# Points from left to right along the lower or upper half of the ellipse in this box.
def half_ellipse(x: float, y: float, width: float, height: float, lower: bool) -> list[Point]:
    center_x, center_y = x + width / 2, y + height / 2
    direction = 1 if lower else -1
    angles = [math.pi * step / (ARC_POINTS - 1) for step in range(ARC_POINTS)]
    return [(center_x - width / 2 * math.cos(angle),
             center_y + direction * height / 2 * math.sin(angle)) for angle in angles]


def text_height(content: str, size: int) -> float:
    return len(content.split("\n")) * size * LINE_HEIGHT


def render(scene_path: Path, theme: Theme) -> Path:
    page = RENDER_PAGE.substitute(library=EXPORT_LIBRARY, scene=scene_path.read_text(),
                                  theme=theme, padding=PADDING, scale=SCALE)
    for _ in range(RENDER_ATTEMPTS):
        dom = run_in_chrome(page)
        if png := re.search(r"data:image/png;base64,([A-Za-z0-9+/=]+)", dom):
            png_path = scene_path.with_suffix(".png").resolve()
            png_path.write_bytes(base64.b64decode(png.group(1)))
            return png_path
        if page_error := re.search(r'<pre id="result">(.+?)</pre>', dom, re.DOTALL):
            sys.exit(f"Excalidraw did not render {scene_path}: {page_error.group(1)}")
    sys.exit(f"Excalidraw did not render {scene_path}: no output from {EXPORT_LIBRARY}")


# Opens the page in headless Chrome and returns its DOM once the scripts are done.
def run_in_chrome(page: str) -> str:
    with tempfile.TemporaryDirectory() as work_dir:
        page_path = Path(work_dir) / "render.html"
        page_path.write_text(page)
        return subprocess.run(
            [find_chrome(), "--headless=new", "--disable-gpu",
             f"--virtual-time-budget={RENDER_BUDGET_MS}", "--dump-dom", page_path.as_uri()],
            capture_output=True, text=True, check=True,
        ).stdout


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if found := shutil.which(candidate):
            return found
    sys.exit("No Chrome or Chromium found to render the diagram.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render an .excalidraw file to a PNG next to it.")
    parser.add_argument("scene", type=Path)
    parser.add_argument("--theme", choices=["dark", "light"], default="dark")
    arguments = parser.parse_args()
    print(render(arguments.scene, arguments.theme))


if __name__ == "__main__":
    main()

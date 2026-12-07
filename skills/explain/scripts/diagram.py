#!/usr/bin/env python3
# Draws hand-drawn diagrams as an editable .excalidraw file plus a PNG for the chat.
# The PNG comes from Excalidraw's own exporter running in headless Chrome, so it
# matches what excalidraw.com shows when the file is opened there.

import argparse
import base64
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from string import Template
from typing import Literal

Theme = Literal["dark", "light"]
Point = tuple[float, float]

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


class Diagram:
    def __init__(self) -> None:
        self.elements: list[dict[str, object]] = []

    def box(self, x: float, y: float, width: float, height: float,
            color: str = "text", dashed: bool = False) -> None:
        self._add("rectangle", x, y, width, height, color, dashed)

    def text(self, center_x: float, top: float, content: str,
             size: int = 20, color: str = "text") -> None:
        lines = content.split("\n")
        width = max(len(line) for line in lines) * size * GLYPH_WIDTH
        height = len(lines) * size * LINE_HEIGHT
        self._add("text", center_x - width / 2, top, width, height, color, dashed=False,
                  text=content, originalText=content, fontSize=size, fontFamily=EXCALIFONT,
                  textAlign="center", verticalAlign="top", containerId=None,
                  lineHeight=LINE_HEIGHT, autoResize=True)

    def arrow(self, start: Point, end: Point, color: str = "text", dashed: bool = False) -> None:
        (start_x, start_y), (end_x, end_y) = start, end
        delta_x, delta_y = end_x - start_x, end_y - start_y
        self._add("arrow", start_x, start_y, abs(delta_x), abs(delta_y), color, dashed,
                  points=[[0, 0], [delta_x, delta_y]], startBinding=None, endBinding=None,
                  startArrowhead=None, endArrowhead="arrow", lastCommittedPoint=None)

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

    def _add(self, kind: str, x: float, y: float, width: float, height: float,
             color: str, dashed: bool, **fields: object) -> None:
        self.elements.append({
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
        })


def render(scene_path: Path, theme: Theme) -> Path:
    page = RENDER_PAGE.substitute(library=EXPORT_LIBRARY, scene=scene_path.read_text(),
                                  theme=theme, padding=PADDING, scale=SCALE)
    with tempfile.TemporaryDirectory() as work_dir:
        page_path = Path(work_dir) / "render.html"
        page_path.write_text(page)
        dom = subprocess.run(
            [find_chrome(), "--headless=new", "--disable-gpu",
             f"--virtual-time-budget={RENDER_BUDGET_MS}", "--dump-dom", page_path.as_uri()],
            capture_output=True, text=True, check=True,
        ).stdout
    png = re.search(r"data:image/png;base64,([A-Za-z0-9+/=]+)", dom)
    if png is None:
        page_result = re.search(r'<pre id="result">(.+?)</pre>', dom, re.DOTALL)
        detail = page_result.group(1) if page_result else f"no output from {EXPORT_LIBRARY}"
        sys.exit(f"Excalidraw did not render {scene_path}: {detail}")
    png_path = scene_path.with_suffix(".png").resolve()
    png_path.write_bytes(base64.b64decode(png.group(1)))
    return png_path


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

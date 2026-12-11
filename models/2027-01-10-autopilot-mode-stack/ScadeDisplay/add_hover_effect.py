"""Hover feedback for every button in AutopilotPanel.sgfx.

For each rectangleArea (button hit zone) a dashed outline rectangle is added
to the same container, 4 px outside the hit zone, visible while the pointer
is over the button (bound to the area's `inside_btn_*` local).

  line stipple 1 = dashed 12/12 (line_stipple_table.sst)
  line width   1 = LW1 (2 px)
  colour      46 = YELLOW1, no fill

Idempotent: buttons that already have a `<name>_hover` element are skipped.
"""
import re
import sys
import uuid
from pathlib import Path

SGFX = Path(__file__).with_name("AutopilotPanel.sgfx")
STIPPLE_DASHED, LINE_WIDTH, YELLOW, MARGIN = 1, 1, 46, 4.0

AREA_RE = re.compile(
    r'(?P<ind>[ \t]*)<rectangleArea oid="[^"]*">\s*'
    r'<pathFromRoot value="(?P<path>[^"]*)"/>\s*'
    r'<properties name="(?P<name>[^"]*)">(?P<body>.*?)</rectangleArea>\n', re.S)


def oid() -> str:
    return str(uuid.uuid4())


def hover_rect(ind: str, path: str, name: str, x1, y1, x2, y2, local: str) -> str:
    i = ind
    def num(tag, v):
        return f'{i}        <{tag}>\n{i}            <init>{v}</init>\n{i}        </{tag}>\n'
    def pt(tag, x, y):
        return (f'{i}        <{tag}>\n'
                f'{i}            <x>\n{i}                <init>{x}</init>\n{i}            </x>\n'
                f'{i}            <y>\n{i}                <init>{y}</init>\n{i}            </y>\n'
                f'{i}        </{tag}>\n')
    return (
        f'{i}<rectangle oid="{oid()}">\n'
        f'{i}    <pathFromRoot value="{path}"/>\n'
        f'{i}    <properties name="{name}">\n'
        f'{i}        <visible>\n{i}            <init>false</init>\n'
        f'{i}            <expr>{local}</expr>\n{i}        </visible>\n'
        + pt("firstPoint", x1, y1) + pt("thirdPoint", x2, y2)
        + num("lineWidth", LINE_WIDTH) + num("lineStipple", STIPPLE_DASHED)
        + num("lineCap", "round") + num("haloing", "false") + num("haloColor", -1)
        + num("outlineColor", YELLOW) + num("outlineOpacity", 255)
        + num("fillColor", -1) + num("fillOpacity", 255)
        + num("polygonSmooth", "false") + num("textureControl", "false")
        + f'{i}        <texture horizAlign="center" horizPattern="1.0" vertAlign="middle" vertPattern="1.0">\n'
          f'{i}            <textureId>\n{i}                <init>-1</init>\n{i}            </textureId>\n'
          f'{i}        </texture>\n'
        + num("gradient", -1) + num("modulate", "false") + num("tessellate", "false")
        + f'{i}    </properties>\n'
        f'{i}</rectangle>\n'
    )


def main() -> int:
    t = SGFX.read_text(encoding="utf-8")
    added = []
    pos = 0
    while True:
        m = AREA_RE.search(t, pos)
        if not m:
            break
        body = m.group("body")
        local = re.search(r"<inside>\s*<expr>([^<]*)</expr>", body).group(1).strip()
        hover_name = local.replace("inside_btn_", "btn_") + "_hover"
        if f'name="{hover_name}"' in t:
            pos = m.end()
            continue
        (fx, fy), (tx, ty) = [
            (float(x), float(y)) for _, x, y in re.findall(
                r"<(firstPoint|thirdPoint)>\s*<x>\s*<init>([-\d.]+)</init>\s*</x>\s*"
                r"<y>\s*<init>([-\d.]+)</init>", body)]
        x1, x2 = min(fx, tx) - MARGIN, max(fx, tx) + MARGIN
        y1, y2 = max(fy, ty) + MARGIN, min(fy, ty) - MARGIN

        # next free child index in the parent container
        parent = m.group("path").split(",", 1)[1]
        cont_start = t.rfind("<children>", 0, m.start())
        cont_end = t.index("</children>", m.end())
        idxs = [int(k) for k in re.findall(
            rf'<pathFromRoot value="(\d+),{re.escape(parent)}"/>', t[cont_start:cont_end])]
        path = f"{max(idxs) + 1},{parent}"

        # insert as last child of the container (drawn on top)
        line_start = t.rfind("\n", 0, cont_end) + 1
        rect = hover_rect(m.group("ind"), path, hover_name, x1, y1, x2, y2, local)
        t = t[:line_start] + rect + t[line_start:]
        added.append(hover_name)
        pos = line_start + len(rect)

    SGFX.write_text(t, encoding="utf-8")
    print(f"Hover outlines added: {', '.join(added) if added else 'none (already present)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

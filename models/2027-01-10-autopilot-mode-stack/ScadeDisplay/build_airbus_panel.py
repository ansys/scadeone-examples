"""Airbus-style Autopilot Mode Reversion panel - generator for AutopilotPanel.sgfx.

Single source of truth for the panel layout. Regenerate with:
    py -3 build_airbus_panel.py
    py -3 jobs/codegen/generate_code.py       (re-exports the SCADE One cosim panel)

Airbus conventions used (simplified, not a certified replica):
  * FMA strip on top (5 columns). Lateral column: active mode in GREEN,
    WHITE box around it for ~10 s after each mode change (fma_box input).
    AP column: "AP1" in WHITE when the autopilot is engaged.
  * Dark cockpit: nothing lit when normal. INOP modes and the reversion memo
    appear in AMBER only when relevant.
  * Lateral modes (A320 family, simplified): HDG, TRK, NAV, LOC, APP NAV;
    AP OFF = no AP. 8-level mode stack shown as "logic view".
  * FCU lateral part: HDG/TRK window (selected value, or "- - -" + managed dot
    in NAV / APP NAV), knob TURN (-10/-1/+1/+10), PULL (selected HDG/TRK) /
    PUSH (managed NAV), HDG-V/S / TRK-FPA reference switch, LOC, AP1, APPR
    pushbuttons with green 3-bar light when active.
  * Overhead-style sensor pushbuttons IRS ATT, IRS HDG, FMS, GPS, ILS:
    amber FAULT when the source is invalid.
  * Hover feedback: CYAN frame (A350/A380 KCCU cursor style).
  * Single sans-serif font family, white titles.

Colour indices (color_table.sct): 1 BLACK, 3 GREY, 11 GREEN1, 16 CYAN1,
20 DARKGREY, 24 GREY4, 31 AMBER1, 41 WHITE1, 51 GREY6.
Fonts (font_table.sft): 0 Sans18, 1 Sans26, 2 SansBold18, 3 SansBold26.
"""
import uuid
from pathlib import Path

OUT = Path(__file__).with_name("AutopilotPanel.sgfx")

BLACK, GREY, GREEN, CYAN, DARK, GREY4, AMBER, WHITE, FRAME = 1, 3, 11, 16, 20, 24, 31, 41, 51
SANS18, SANS26, SANSB18, SANSB26 = 0, 1, 2, 3

# --------------------------------------------------------------------------- interface
SENSOR_KEYS = [  # (key, label, validity input, button output)
    ("irs_att", "IRS ATT", "irs_att_valid", "irs_att_pressed"),
    ("irs_hdg", "IRS HDG", "irs_hdg_valid", "irs_hdg_pressed"),
    ("fms", "FMS", "fms_valid", "fms_pressed"),
    ("gps", "GPS", "gps_valid", "gps_pressed"),
    ("ils", "ILS", "ils_valid", "ils_pressed"),
]
MODE_KEYS = [("hdg", "HDG"), ("trk", "TRK"), ("nav", "NAV"), ("loc", "LOC"), ("app_nav", "APP NAV")]
STACK_LEVELS = 8

INPUTS = (
    [("active_mode", "int^255", "AP OFF"), ("stack_depth", "int^255", "1")]
    + [(f"stack_level_{k}", "int^255", "---") for k in range(1, STACK_LEVELS + 1)]
    + [("mode_failed", "bool", "false")]
    + [(valid, "bool", "true") for _, _, valid, _ in SENSOR_KEYS]
    + [(f"{k}_available", "bool", "true") for k, _ in MODE_KEYS]
    + [(f"{k}_active", "bool", "false") for k, _ in MODE_KEYS]
    + [("ap_engaged", "bool", "false"), ("fma_box", "bool", "false"), ("trk_ref", "bool", "false"),
       ("sel_value", "int^255", "000")]
)
OUTPUTS = (["ap1_pressed", "pull_pressed", "push_pressed", "loc_pressed", "appr_pressed", "ref_pressed",
            "dec10_pressed", "dec1_pressed", "inc1_pressed", "inc10_pressed"]
           + [out for *_, out in SENSOR_KEYS])


def oid():
    return str(uuid.uuid4())


def codes(s):
    return ", ".join(str(ord(c)) for c in s) + (", 0" if s else "0")


def init_value(typ, v):
    return f"[{codes(v).replace(' ', '')}]" if typ.startswith("int^") else v


# --------------------------------------------------------------------------- XML emitters
class Layer:
    def __init__(self, path_suffix=""):
        self.items = []
        self.path_suffix = path_suffix   # "" for the panel layer, ",0" inside an object group

    def _path(self):
        return f"{len(self.items)}{self.path_suffix}"

    @staticmethod
    def _p(tag, v, expr=None, ind="                        "):
        e = f"\n{ind}    <expr>{expr}</expr>" if expr else ""
        return f"{ind}<{tag}>\n{ind}    <init>{v}</init>{e}\n{ind}</{tag}>\n"

    @staticmethod
    def _xy(tag, x, y, ind="                        "):
        return (f"{ind}<{tag}>\n{ind}    <x>\n{ind}        <init>{float(x)}</init>\n{ind}    </x>\n"
                f"{ind}    <y>\n{ind}        <init>{float(y)}</init>\n{ind}    </y>\n{ind}</{tag}>\n")

    def _vis(self, vis):
        if vis is None:
            return self._p("visible", "true")
        init, expr = vis
        return self._p("visible", init, expr)

    def rect(self, name, x1, y1, x2, y2, fill=-1, outline=-1, lw=0, stipple=0, vis=None):
        p = self._p
        self.items.append(
            f'                <rectangle oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            f'                    <properties name="{name}">\n'
            + self._vis(vis) + self._xy("firstPoint", x1, y1) + self._xy("thirdPoint", x2, y2)
            + p("lineWidth", lw) + p("lineStipple", stipple) + p("lineCap", "round")
            + p("haloing", "false") + p("haloColor", -1) + p("outlineColor", outline)
            + p("outlineOpacity", 255) + p("fillColor", fill) + p("fillOpacity", 255)
            + p("polygonSmooth", "false") + p("textureControl", "false")
            + '                        <texture horizAlign="center" horizPattern="1.0" vertAlign="middle" vertPattern="1.0">\n'
              '                            <textureId>\n                                <init>-1</init>\n'
              '                            </textureId>\n                        </texture>\n'
            + p("gradient", -1) + p("modulate", "false") + p("tessellate", "false")
            + '                    </properties>\n                </rectangle>\n')

    def circle(self, name, cx, cy, r, fill=-1, outline=-1, lw=0, vis=None):
        p = self._p
        self.items.append(
            f'                <circle oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            f'                    <properties name="{name}">\n'
            + self._vis(vis) + self._xy("center", cx, cy) + p("radius", float(r))
            + p("lineWidth", lw) + p("lineStipple", 0) + p("lineCap", "round")
            + p("haloing", "false") + p("haloColor", -1) + p("outlineColor", outline)
            + p("outlineOpacity", 255) + p("fillColor", fill) + p("fillOpacity", 255)
            + p("polygonSmooth", "false")
            + '                        <texture horizAlign="center" horizPattern="1.0" vertAlign="middle" vertPattern="1.0">\n'
              '                            <textureId>\n                                <init>-1</init>\n'
              '                            </textureId>\n                        </texture>\n'
            + p("gradient", -1) + p("modulate", "false")
            + '                    </properties>\n                </circle>\n')

    def text(self, name, s, x, y, color=WHITE, font=SANSB18, align="center", valign="middle",
             vis=None, expr=None):
        p = self._p
        ttype = "int" if expr else "char"
        tv = (f'                        <textValue type="{ttype}">\n'
              f'                            <init>[{codes(s)}]</init>\n'
              + (f'                            <expr>{expr}</expr>\n' if expr else "")
              + '                        </textValue>\n')
        self.items.append(
            f'                <text oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            f'                    <properties name="{name}">\n'
            + self._vis(vis) + self._xy("position", x, y) + p("maxLength", 255) + tv
            + p("haloing", "false") + p("haloColor", -1) + p("outlineColor", color)
            + p("lineWidth", 0) + p("font", font) + p("horizAlign", align) + p("vertAlign", valign)
            + '                    </properties>\n                </text>\n')

    def area(self, name, x1, y1, x2, y2, local):
        self.items.append(
            f'                <rectangleArea oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            f'                    <properties name="{name}">\n'
            + self._p("enable", "true") + self._p("pointerId", -1)
            + self._xy("firstPoint", x1, y1) + self._xy("thirdPoint", x2, y2)
            + '                        <output>\n                            <inside>\n'
              f'                                <expr>{local}</expr>\n'
              '                            </inside>\n                        </output>\n'
              '                    </properties>\n                </rectangleArea>\n')

    def assign(self, name, expr, out):
        self.items.append(
            f'                <assignment oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            f'                    <properties name="{name}">\n'
            + self._p("enable", "true")
            + '                        <input>\n                            <init>false</init>\n'
              f'                            <expr>{expr}</expr>\n                        </input>\n'
              f'                        <output>\n                            <expr>{out}</expr>\n'
              '                        </output>\n                    </properties>\n'
              '                </assignment>\n')

    def pointer_listener(self):
        self.items.append(
            f'                <pointerEventListener oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            '                    <properties name="pointer event listener">\n'
            + self._p("enable", "true") + self._p("eventId", 0) + self._p("relative", "false")
            + '                        <output>\n                            <pressed>\n'
              '                                <expr>mouse_pressed</expr>\n'
              '                            </pressed>\n                            <pointerPosition/>\n'
              '                        </output>\n                    </properties>\n'
              '                </pointerEventListener>\n')

    # composite: clickable pushbutton with cyan hover frame
    def button(self, key, out, x1, y1, x2, y2):
        local = f"inside_btn_{key}"
        self.area(f"area_{key}", x1, y1, x2, y2, local)
        self.assign(f"assign_{key}", f"{local} and mouse_pressed", out)
        self.rect(f"btn_{key}_hover", x1 - 4, y1 + 4, x2 + 4, y2 - 4,
                  outline=CYAN, lw=1, vis=("false", local))

    # instance of a reference object (.ogfx)
    def ref(self, name, obj, x, y, inputs=None, outputs=None):
        """inputs: {param: (init, expr|None)}, outputs: {param: plug}"""
        inputs, outputs = inputs or {}, outputs or {}
        ip = ""
        for pname, ptype, pinit in obj.inputs:
            init, expr = inputs.get(pname, (pinit, None))
            iv = init_value(ptype, init)
            e = f"\n                            <expr>{expr}</expr>" if expr else ""
            ip += (f'                        <parameter control="false" name="{pname}" '
                   f'oid="{obj.oids[pname]}" type="{ptype}">{e}\n'
                   f'                            <init>{iv}</init>\n'
                   f'                        </parameter>\n')
        op = ""
        for pname in obj.outputs:
            plug = outputs.get(pname)
            if plug:
                op += (f'                        <parameter name="{pname}" oid="{obj.oids[pname]}" type="bool">\n'
                       f'                            <expr>{plug}</expr>\n'
                       f'                        </parameter>\n')
            else:
                op += f'                        <parameter name="{pname}" oid="{obj.oids[pname]}" type="bool"/>\n'
        self.items.append(
            f'                <referenceContainer oid="{oid()}">\n'
            f'                    <pathFromRoot value="{self._path()}"/>\n'
            f'                    <properties modular="false" name="{name}">\n'
            + self._p("visible", "true") + self._xy("origin", x, y)
            + self._xy("scale", 1.0, 1.0)
            + '                        <rotate>\n                            <angle>\n'
              '                                <init>0.0</init>\n                            </angle>\n'
              '                        </rotate>\n                        <orientation clockwise="false"/>\n'
            + f'                        <file name="{obj.name}.ogfx" path="objects"/>\n'
            + f'                        <inputParameters>\n{ip}                        </inputParameters>\n'
            + f'                        <outputParameters>\n{op}                        </outputParameters>\n'
            + '                    </properties>\n                    <children/>\n'
              '                </referenceContainer>\n')


# --------------------------------------------------------------------------- reference objects
OBJ_DIR = OUT.parent / "objects"


class Obj:
    """A reusable SCADE Display reference object (.ogfx).

    inputs : [(name, type, init)]   outputs: [name] (bool)   locals: [name] (bool)
    Primitives are drawn around (0, 0); instances are placed via their origin.
    """

    def __init__(self, name, width, height, inputs, outputs=(), locals_=(), comment=""):
        self.name, self.width, self.height, self.comment = name, width, height, comment
        self.inputs, self.outputs, self.locals = list(inputs), list(outputs), list(locals_)
        self.oids = {n: oid() for n in [i[0] for i in self.inputs] + self.outputs + self.locals}
        self.g = Layer(path_suffix=",0")

    def write(self):
        ins = "".join(
            f'            <input name="{n}" oid="{self.oids[n]}" type="{t}">\n'
            f'                <init>{init_value(t, v)}</init>\n            </input>\n'
            for n, t, v in self.inputs)
        outs = "".join(
            f'            <output memory="true" name="{n}" oid="{self.oids[n]}" type="bool">\n'
            f'                <init>false</init>\n            </output>\n' for n in self.outputs)
        locs = "".join(
            f'            <local memory="true" name="{n}" oid="{self.oids[n]}" type="bool">\n'
            f'                <init>false</init>\n            </local>\n' for n in self.locals)
        decl = (f"        <inputs>\n{ins}        </inputs>\n"
                + (f"        <outputs>\n{outs}        </outputs>\n" if outs else "")
                + (f"        <locals>\n{locs}        </locals>\n" if locs else ""))
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n\n<?dom version="19.0" ?>\n\n<object>\n'
            '    <IDE>\n        <ratio horizontal="1" vertical="1"/>\n'
            '        <project path="../AutopilotModeReversion.etp"/>\n    </IDE>\n'
            f'    <symbology>\n        <dimension height="{self.height}" width="{self.width}"/>\n    </symbology>\n'
            f'    <declaration>\n{decl}    </declaration>\n'
            '    <children>\n'
            f'        <container oid="{oid()}">\n            <pathFromRoot value="0"/>\n'
            '            <properties name="group">\n'
            f'                <comment>{self.comment} (generated by build_airbus_panel.py)</comment>\n'
            '                <visible>\n                    <init>true</init>\n                </visible>\n'
            '                <origin>\n                    <x>\n                        <init>0.0</init>\n'
            '                    </x>\n                    <y>\n                        <init>0.0</init>\n'
            '                    </y>\n                </origin>\n'
            '                <priority>\n                    <init>-1</init>\n                </priority>\n'
            '                <scale>\n                    <x>\n                        <init>1.0</init>\n'
            '                    </x>\n                    <y>\n                        <init>1.0</init>\n'
            '                    </y>\n                </scale>\n'
            '                <rotate>\n                    <angle>\n                        <init>0.0</init>\n'
            '                    </angle>\n                </rotate>\n'
            '                <orientation clockwise="false"/>\n'
            '                <static editorLinked="true" generateStaticSequence="true" maxX="0.0" maxY="0.0" minX="0.0" minY="0.0">\n'
            '                    <init>false</init>\n                </static>\n'
            '            </properties>\n            <children>\n'
            + "".join(self.g.items)
            + '            </children>\n        </container>\n    </children>\n</object>\n\n<!-- crc32 : 0 -->\n')
        OBJ_DIR.mkdir(exist_ok=True)
        (OBJ_DIR / f"{self.name}.ogfx").write_text(xml, encoding="utf-8")


def _clickable(o, x1, y1, x2, y2):
    """click area + press output + cyan hover frame inside an object"""
    g = o.g
    g.area("area", x1, y1, x2, y2, "inside")
    g.assign("assign_pressed", "inside and mouse_pressed", "pressed")
    g.rect("hover", x1 - 4, y1 + 4, x2 + 4, y2 - 4, outline=CYAN, lw=1, vis=("false", "inside"))
    g.pointer_listener()


def make_objects():
    objs = {}

    # FCU pushbutton: black face, white legend, optional green 3-bar light
    for name, w, h, bars in (("FcuButton", 50, 40, True), ("FcuButtonWide", 55, 40, False),
                             ("FcuButtonSmall", 40, 30, False)):
        o = Obj(name, 2 * w + 10, 2 * h + 10,
                [("label", "int^255", "PB")] + ([("active", "bool", "false")] if bars else []),
                ["pressed"], ["inside", "mouse_pressed"],
                "FCU pushbutton: legend 'label', green bars while 'active', output 'pressed'")
        o.g.rect("face", -w, h, w, -h, fill=BLACK, outline=GREY4, lw=1)
        o.g.text("legend", "PB", 0, 15, color=WHITE, font=SANSB18, expr="label")
        if bars:
            for k, dx in enumerate((-25, 0, 25)):
                o.g.rect(f"bar{k}", dx - 10, -15, dx + 10, -21, fill=GREEN, vis=("false", "active"))
        _clickable(o, -w, h, w, -h)
        objs[name] = o

    # Knob turn button (small, legend centred)
    o = Obj("KnobButton", 44, 36, [("label", "int^255", ">")], ["pressed"], ["inside", "mouse_pressed"],
            "FCU knob turn button: legend 'label', output 'pressed'")
    o.g.rect("face", -17, 13, 17, -13, fill=BLACK, outline=GREY4, lw=1)
    o.g.text("legend", ">", 0, 0, color=WHITE, font=SANSB18, expr="label")
    _clickable(o, -17, 13, 17, -13)
    objs["KnobButton"] = o

    # Overhead sensor pushbutton: name above, amber FAULT when not valid
    o = Obj("SensorButton", 90, 110, [("label", "int^255", "SENS"), ("valid", "bool", "true")],
            ["pressed"], ["inside", "mouse_pressed"],
            "Overhead sensor pushbutton: name 'label', amber FAULT while not 'valid', output 'pressed'")
    o.g.text("name", "SENS", 0, 25, color=WHITE, font=SANSB18, expr="label")
    o.g.rect("pb", -40, 8, 40, -62, fill=DARK, outline=GREY4, lw=0)
    o.g.text("fault", "FAULT", 0, -12, color=AMBER, font=SANSB18, vis=("false", "not valid"))
    o.g.rect("pb_sep", -32, -31, 32, -33, fill=GREY)
    _clickable(o, -40, 8, 40, -62)
    objs["SensorButton"] = o

    # Mode stack line: frame, level number, mode text
    o = Obj("StackLine", 170, 32, [("level", "int^255", "1"), ("text", "int^255", "---")],
            comment="Mode stack line: level number 'level', mode name 'text'")
    o.g.rect("box", -80, 14, 80, -14, outline=GREY4, lw=0)
    o.g.text("lbl", "1", -67, 0, color=GREY4, font=SANS18, align="left", expr="level")
    o.g.text("val", "---", 10, 0, color=WHITE, font=SANSB18, expr="text")
    objs["StackLine"] = o

    # Memo line: amber text, shown only when 'show'
    o = Obj("MemoLine", 180, 30, [("text", "int^255", "MEMO"), ("show", "bool", "false")],
            comment="ECAM-style memo line: amber 'text', visible while 'show'")
    o.g.text("msg", "MEMO", 0, 0, color=AMBER, font=SANSB18, align="left", expr="text",
             vis=("false", "show"))
    objs["MemoLine"] = o

    for o in objs.values():
        o.write()
    return objs


# --------------------------------------------------------------------------- layout
def build():
    O = make_objects()
    L = Layer()
    L.rect("background", -384, 384, 384, -384, fill=BLACK)

    # ---- FMA strip ------------------------------------------------------------
    L.rect("fma_bg", -374, 374, 374, 314, fill=BLACK, outline=GREY4, lw=0)
    for i, x in enumerate([-224, -74, 76, 226]):
        L.rect(f"fma_sep_{i}", x - 1, 370, x + 1, 318, fill=GREY4)
    L.text("fma_lat_mode", "", 0, 344, color=GREEN, font=SANSB26, expr="active_mode",
           vis=("false", "ap_engaged"))
    L.rect("fma_lat_box", -72, 362, 72, 326, outline=WHITE, lw=1,
           vis=("false", "fma_box and ap_engaged"))
    L.text("fma_ap1", "AP1", 300, 344, color=WHITE, font=SANSB18, vis=("false", "ap_engaged"))
    L.text("fma_caption", "FMA  -  LATERAL", 0, 300, color=GREY4, font=SANS18)

    # ---- Mode stack (logic insight), 8 levels, level 1 at the bottom ------------
    L.text("stack_title", "MODE STACK", -275, 265, color=WHITE, font=SANSB18)
    L.rect("stack_title_ul", -335, 253, -215, 251, fill=WHITE)
    L.text("stack_note", "(LOGIC VIEW)", -275, 238, color=GREY4, font=SANS18)
    top = 205
    for n in range(STACK_LEVELS, 0, -1):
        y = top - (STACK_LEVELS - n) * 32
        L.ref(f"stack_line_{n}", O["StackLine"], -275, y,
              inputs={"level": (str(n), None), "text": ("---", f"stack_level_{n}")})
    L.text("depth_lbl", "DEPTH", -342, -55, color=GREY4, font=SANS18, align="left")
    L.text("depth_val", "1", -240, -55, color=WHITE, font=SANSB18, expr="stack_depth")

    # ---- Sensor pushbuttons (overhead style), 3 + 2 ---------------------------
    L.text("sens_title", "SENSORS", 0, 265, color=WHITE, font=SANSB18)
    L.rect("sens_title_ul", -50, 253, 50, 251, fill=WHITE)
    places = [(-110, 200), (0, 200), (110, 200), (-55, 75), (55, 75)]
    for (key, label, plug, out), (x, y) in zip(SENSOR_KEYS, places):
        L.ref(f"sensor_{key}", O["SensorButton"], x, y,
              inputs={"label": (label, None), "valid": ("true", plug)}, outputs={"pressed": out})

    # ---- Memo (dark cockpit: only abnormal items) -------------------------------
    L.text("memo_title", "MEMO", 275, 265, color=WHITE, font=SANSB18)
    L.rect("memo_title_ul", 245, 253, 305, 251, fill=WHITE)
    L.rect("memo_bg", 185, 240, 369, -40, outline=GREY4, lw=0)
    L.ref("memo_rev", O["MemoLine"], 197, 215,
          inputs={"text": ("LAT REVERSION", None), "show": ("false", "mode_failed")})
    for i, (key, label) in enumerate(MODE_KEYS):
        L.ref(f"memo_{key}", O["MemoLine"], 197, 175 - i * 35,
              inputs={"text": (f"{label} INOP", None), "show": ("false", f"not {key}_available")})

    # ---- FCU (lateral part) ----------------------------------------------------
    L.rect("fcu_bg", -374, -80, 374, -374, fill=DARK, outline=GREY4, lw=0)
    L.text("fcu_title", "FCU  -  LATERAL", 0, -102, color=WHITE, font=SANSB18)

    def pb(key, label, out, x, y, active=None, obj="FcuButton"):
        ins = {"label": (label, None)}
        if active:
            ins["active"] = ("false", active)
        L.ref(f"btn_{key}", O[obj], x, y, inputs=ins, outputs={"pressed": out})

    # HDG/TRK window + knob (PULL = selected, PUSH = managed NAV)
    L.text("win_lbl_hdg", "HDG", -305, -135, color=WHITE, font=SANSB18, vis=("true", "not trk_ref"))
    L.text("win_lbl_trk", "TRK", -305, -135, color=WHITE, font=SANSB18, vis=("false", "trk_ref"))
    L.rect("win_bg", -350, -150, -200, -195, fill=BLACK, outline=GREY4, lw=0)
    managed = "nav_active or app_nav_active"
    L.text("win_val", "000", -275, -172, color=AMBER, font=SANSB26, expr="sel_value",
           vis=("true", f"not ({managed})"))
    L.text("win_dashes", "- - -", -285, -172, color=AMBER, font=SANSB26, vis=("false", managed))
    L.circle("win_dot", -225, -172, 7, fill=AMBER, vis=("false", managed))
    pb("pull", "PULL", "pull_pressed", -310, -250, obj="FcuButtonSmall")
    pb("push", "PUSH", "push_pressed", -225, -250, obj="FcuButtonSmall")
    for key, label, x in (("dec10", "<<", -335), ("dec1", "<", -295), ("inc1", ">", -255), ("inc10", ">>", -215)):
        L.ref(f"btn_{key}", O["KnobButton"], x, -310,
              inputs={"label": (label, None)}, outputs={"pressed": f"{key}_pressed"})
    L.text("knob_hint", "KNOB TURN", -275, -343, color=GREY4, font=SANS18)

    # Reference switch HDG-V/S / TRK-FPA
    pb("ref", "HDG V/S", "ref_pressed", -95, -190, obj="FcuButtonWide")
    L.text("ref_alt", "TRK FPA", -95, -255, color=WHITE, font=SANSB18)
    L.text("ref_state_hdg", "HDG", -95, -290, color=CYAN, font=SANSB18, vis=("true", "not trk_ref"))
    L.text("ref_state_trk", "TRK", -95, -290, color=CYAN, font=SANSB18, vis=("false", "trk_ref"))

    # LOC / AP1 / APPR
    pb("loc", "LOC", "loc_pressed", 35, -190, "loc_active")
    pb("ap1", "AP1", "ap1_pressed", 165, -190, "ap_engaged")
    pb("appr", "APPR", "appr_pressed", 295, -190, "app_nav_active")
    L.text("fcu_hint", "AP1: ENGAGE (HDG/TRK) / AP OFF", 165, -270, color=GREY4, font=SANS18)
    L.text("fcu_hint2", "APPR: RNAV APPROACH (APP NAV)", 165, -300, color=GREY4, font=SANS18)
    return L, O


def declaration(L):
    ins = "".join(
        f'                    <input name="{n}" oid="{oid()}" type="{t}">\n'
        f'                        <init>{init_value(t, v)}</init>\n'
        f'                    </input>\n' for n, t, v in INPUTS)
    outs = "".join(
        f'                    <output memory="true" name="{n}" oid="{oid()}" type="bool">\n'
        f'                        <init>false</init>\n                    </output>\n' for n in OUTPUTS)
    locals_ = sorted({line.split("<expr>")[1].split("</expr>")[0]
                      for item in L.items for line in item.splitlines()
                      if "<expr>inside_btn_" in line and " and " not in line})
    if any("<pointerEventListener" in it for it in L.items):
        locals_.append("mouse_pressed")
    locs = "".join(
        f'                    <local memory="true" name="{n}" oid="{oid()}" type="bool">\n'
        f'                        <init>false</init>\n                    </local>\n'
        for n in locals_)
    return (f"                <inputs>\n{ins}                </inputs>\n"
            f"                <outputs>\n{outs}                </outputs>\n"
            + (f"                <locals>\n{locs}                </locals>\n" if locs else ""))


ETP = OUT.parent / "AutopilotModeReversion.etp"


def register_objects(objs):
    """Add objects/<Name>.ogfx FileRefs to the 'Model Files' folder of the .etp (idempotent)."""
    import re
    etp = ETP.read_text(encoding="utf-8")
    m = re.search(r'(<Folder id="\d+" extensions="[^"]*ogfx[^"]*" name="Model Files">\s*<elements>)', etp)
    if not m:
        raise SystemExit("Model Files folder not found in .etp")
    next_id = max(int(i) for i in re.findall(r'\bid="(\d+)"', etp)) + 1
    add = ""
    for o in objs.values():
        ref = f"objects\\{o.name}.ogfx"
        if f'persistAs="{ref}"' not in etp:
            add += f'\n\t\t\t\t<FileRef id="{next_id}" persistAs="{ref}"/>'
            next_id += 1
    if add:
        etp = etp[:m.end()] + add + etp[m.end():]
        ETP.write_text(etp, encoding="utf-8")
    return bool(add)


def main():
    L, O = build()
    registered = register_objects(O)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n\n<?dom version="19.0" ?>\n\n<specification>\n'
        '    <IDE>\n        <project path="AutopilotModeReversion.etp"/>\n'
        '        <ratio horizontal="1" vertical="1"/>\n    </IDE>\n'
        '    <symbology>\n        <dimension height="768" width="768"/>\n    </symbology>\n'
        '    <children>\n'
        f'        <layer oid="{oid()}">\n            <pathFromRoot value=""/>\n'
        '            <declaration>\n' + declaration(L) + '            </declaration>\n'
        '            <properties name="autopilot_layer">\n'
        '                <comment>Autopilot Mode Reversion Panel - Airbus style (generated by build_airbus_panel.py)</comment>\n'
        '                <visible>\n                    <init>true</init>\n                </visible>\n'
        '                <origin>\n                    <x>\n                        <init>0.0</init>\n'
        '                    </x>\n                    <y>\n                        <init>0.0</init>\n'
        '                    </y>\n                </origin>\n'
        '                <id>\n                    <init>1</init>\n                </id>\n'
        '                <ratio horizontal="1" vertical="1"/>\n            </properties>\n'
        '            <children>\n' + "".join(L.items) + '            </children>\n'
        '        </layer>\n    </children>\n</specification>\n')
    OUT.write_text(xml, encoding="utf-8")
    print(f"Wrote {OUT.name}: {len(L.items)} elements, "
          f"{sum('<referenceContainer' in i for i in L.items)} object instances; "
          f"objects/: {', '.join(o + '.ogfx' for o in O)}"
          + ("; registered in .etp" if registered else ""))


if __name__ == "__main__":
    main()

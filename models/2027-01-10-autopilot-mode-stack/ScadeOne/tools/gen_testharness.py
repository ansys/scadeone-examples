"""Generate ScadeOne/assets/TestHarness.swan (pure diagram syntax).

Run:  py -3 gen_testharness.py <path-to-TestHarness.swan>
"""
import sys

OUT = sys.argv[1]
SENSORS = [  # (panel button output, panel validity input, SensorStatus field)
    ("irs_att_pressed", "irs_att_valid", "ir_att_valid"),
    ("irs_hdg_pressed", "irs_hdg_valid", "ir_hdg_valid"),
    ("fms_pressed", "fms_valid", "fms_valid"),
    ("gps_pressed", "gps_valid", "gps_valid"),
    ("ils_pressed", "ils_valid", "ils_valid"),
]
MODES = [("hdg", "HDG"), ("trk", "TRK"), ("nav", "NAV"), ("loc", "LOC"), ("app_nav", "APP_NAV")]


class D:
    """Tiny diagram writer: allocates LUIDs and positions."""

    def __init__(self):
        self.n = 0
        self.objs = []
        self.wires = []
        self.vars = []

    def luid(self):
        self.n += 1
        return self.n

    def _pos(self, x, y, w=None):
        wh = f',"wh":"{w};3200"' if w else ""
        return f'#pragma diagram {{"xy":"H{x};V{y}"{wh}}} #end'

    def expr(self, text, x, y, w=20000):
        i = self.luid()
        self.objs.append(f"    (#{i} expr {text}\n    {self._pos(x, y, w)})")
        return i

    def defn(self, name, x, y, typ=None, local=True):
        i = self.luid()
        self.objs.append(f"    (#{i} def {name}\n    {self._pos(x, y, max(10000, len(name) * 1000))})")
        if local:
            self.vars.append(f"{name}: {typ};" if typ else f"{name};")
        return i

    def block(self, op, x, y, w=30000, h=10000):
        i = self.luid()
        self.objs.append(f'    (#{i} block {op}\n    #pragma diagram {{"xy":"H{x};V{y}","wh":"{w};{h}"}} #end)')
        return i

    def wire(self, src, dst):
        self.wires.append(f"    (#{self.luid()} wire {src} => {dst})")

    def eq(self, name, text, x, y, typ=None, w=None):
        """def name = text  (expr wired to def)"""
        e = self.expr(text, x, y, w or max(20000, len(text) * 900))
        d = self.defn(name, x + (w or max(20000, len(text) * 900)) // 2 + 15000, y, typ)
        self.wire(f"#{e}", f"#{d}")
        return d

    def body(self):
        out = "\n".join(self.objs) + "\n    \n" + "\n".join(self.wires)
        if self.vars:
            out += "\n    \n    (var\n" + "\n".join(f"        {v}" for v in self.vars[:-1]) \
                   + f"\n        {self.vars[-1][:-1]};)"
        return out

    # ---- graphical selection blocks (only group inputs, all sources wired) ----
    def case_block(self, sel_src, branches, default_src, x, y):
        """case #sel of | pat: #g ... | default: #g  -- branches: [(pattern, src_luid)]"""
        i = self.luid()
        gsel = self.luid()
        arms, groups = [], [gsel]
        for pat, src in branches:
            g = self.luid()
            arms.append(f"| {pat}: #{g}")
            groups.append(g)
            self.wire(f"#{src}", f"#{g}")
        gdef = self.luid()
        arms.append(f"| default: #{gdef}")
        groups.append(gdef)
        self.wire(f"#{default_src}", f"#{gdef}")
        self.wire(f"#{sel_src}", f"#{gsel}")
        where = "\n".join(f"        (#{g} group)" for g in groups)
        arm_lines = "\n".join(f"        {a.replace(': #', ' : #')}" for a in arms)
        # graphical case block (format as written by the IDE, see NewConcepts VARIANT.swan):
        # no parentheses, one branch per line
        self.objs.append(f"    (#{i} expr\n      case #{gsel} of\n{arm_lines}\n      where\n{where}\n"
                         f'    #pragma diagram {{"xy":"H{x};V{y}","wh":"16000;{4000 + 4000 * len(groups)}"}} #end)')
        return i

    def if_block(self, cond_src, then_src, else_src, x, y):
        i = self.luid()
        gc, gt, ge = self.luid(), self.luid(), self.luid()
        self.objs.append(f"    (#{i} expr if #{gc} then #{gt} else #{ge}\n      where\n"
                         f"        (#{gc} group)\n        (#{gt} group)\n        (#{ge} group)\n"
                         f'    #pragma diagram {{"xy":"H{x};V{y}"}} #end)')
        self.wire(f"#{cond_src}", f"#{gc}")
        self.wire(f"#{then_src}", f"#{gt}")
        self.wire(f"#{else_src}", f"#{ge}")
        return i

    def lookup(self, sel_text, table, default_text, x=-60000, y=0):
        """case block with one expr source per branch, stacked vertically left of the block."""
        sel = self.expr(sel_text, x - 60000, y - 8000 * (len(table) // 2 + 1), max(14000, len(sel_text) * 900))
        srcs = []
        for k, (pat, val) in enumerate(table):
            srcs.append((pat, self.expr(val, x - 60000, y + 8000 * (k - len(table) // 2),
                                        max(14000, len(val) * 900))))
        dsrc = self.expr(default_text, x - 60000, y + 8000 * (len(table) - len(table) // 2),
                         max(14000, len(default_text) * 900))
        return self.case_block(sel, srcs, dsrc, x, y)


def simple(name, sig, d):
    return f"{sig}\n{{\n  diagram\n{d.body()}\n}}\n"


parts = ["-- version swan: 2027.0 graph: 2.2\nuse APMR;\n\nuse APMR::ModeValue;\n\n"
         "use STACK::ModeStack;\n\nuse AutopilotPanel;\n"]

# ---- mode_to_text ------------------------------------------------------------
d = D()
o = d.defn("text", 0, 0, local=False)
c = d.lookup("mode", [("ModeValue::HDG", "TEXT_HDG"), ("ModeValue::TRK", "TEXT_TRK"),
                      ("ModeValue::NAV", "TEXT_NAV"), ("ModeValue::LOC", "TEXT_LOC"),
                      ("ModeValue::APP_NAV", "TEXT_APP_NAV")], "TEXT_MANUAL")
d.wire(f"#{c}", f"#{o}")
parts.append(simple("mode_to_text", "function mode_to_text (mode: APMR::LateralMode;)\n"
                    "  returns (text: TextArray;)", d))

# ---- depth_to_text -----------------------------------------------------------
d = D()
o = d.defn("text", 0, 0, local=False)
c = d.lookup("depth", [(f"{k}_ui8", f"TEXT_{k}") for k in range(8)], "TEXT_8")
d.wire(f"#{c}", f"#{o}")
parts.append(simple("depth_to_text", "function depth_to_text (depth: uint8;)\n"
                    "  returns (text: TextArray;)", d))

# ---- level_to_text -----------------------------------------------------------
d = D()
o = d.defn("text", 0, 0, local=False)
g = d.block("APMR::get_stack_mode", -90000, 0, 26000, 8000)
s = d.expr("stack", -125000, -2000, 10000)
ix = d.expr("index", -125000, 2000, 10000)
m = d.block("mode_to_text", -50000, 0, 22000, 6000)
cond = d.expr("(index :> uint32) < stack.sz", -50000, -10000, 30000)
other = d.expr("TEXT_OTHER", -50000, 8000, 14000)
# graphical if-then-else block: only group inputs, no textual operands
f = d.luid()
gc, gt, ge = d.luid(), d.luid(), d.luid()
d.objs.append(f"    (#{f} expr if #{gc} then #{gt} else #{ge}\n"
              f"      where\n        (#{gc} group)\n        (#{gt} group)\n        (#{ge} group)\n"
              f'    #pragma diagram {{"xy":"H-20000;V0"}} #end)')
d.wire(f"#{s}", f"#{g} .(stack)")
d.wire(f"#{ix}", f"#{g} .(index)")
d.wire(f"#{g} .(mode)", f"#{m} .(mode)")
d.wire(f"#{cond}", f"#{gc}")
d.wire(f"#{m} .(text)", f"#{gt}")
d.wire(f"#{other}", f"#{ge}")
d.wire(f"#{f}", f"#{o}")
parts.append(simple("level_to_text", "function level_to_text (stack: ModeStack::t;\n"
                    "                        index: uint8;)\n  returns (text: TextArray;)", d))

# ---- HoldFor -----------------------------------------------------------------
d = D()
o = d.defn("hold", 0, 0, local=False)
d.eq("count_prev", "0_i32 -> pre count", -160000, 20000, "int32")
# inner: if count_prev > 0 then count_prev - 1 else 0
c1 = d.expr("count_prev > 0_i32", -120000, 4000, 20000)
t1 = d.expr("count_prev - 1_i32", -120000, 10000, 20000)
z1 = d.expr("0_i32", -120000, 16000, 8000)
inner = d.if_block(c1, t1, z1, -90000, 10000)
# outer: if trigger then FMA_BOX_CYCLES else inner
c2 = d.expr("trigger", -90000, -6000, 10000)
t2 = d.expr("FMA_BOX_CYCLES", -90000, 0, 18000)
outer = d.if_block(c2, t2, inner, -60000, 0)
cnt = d.defn("count", -40000, 0, "int32")
d.wire(f"#{outer}", f"#{cnt}")
e = d.expr("count > 0_i32", -20000, 0, 16000)
d.wire(f"#{e}", f"#{o}")
parts.append(simple("HoldFor", "node HoldFor (trigger: bool;)\n  returns (hold: bool;)", d))

# ---- Edge --------------------------------------------------------------------
d = D()
o = d.defn("rise", 0, 0, local=False)
e = d.expr("pressed and not (false -> pre pressed)", -50000, 0, 42000)
d.wire(f"#{e}", f"#{o}")
parts.append(simple("Edge", "node Edge (pressed: bool;)\n  returns (rise: bool;)", d))

# ---- SelValue ----------------------------------------------------------------
d = D()
o = d.defn("value", 0, 0, local=False)
for k, (btn, step) in enumerate((("dec10", -10), ("dec1", -1), ("inc1", 1), ("inc10", 10))):
    yy = -30000 + k * 14000
    src = d.expr(btn, -220000, yy, 10000)
    eb = d.block("Edge", -195000, yy, 16000, 6000)
    d.wire(f"#{src}", f"#{eb} .(pressed)")
    rz = d.defn(f"{btn}_rise", -170000, yy, "bool")
    d.wire(f"#{eb} .(rise)", f"#{rz}")
    c = d.expr(f"{btn}_rise", -140000, yy - 4000, 14000)
    t = d.expr(f"{step}_i32", -140000, yy, 10000)
    z = d.expr("0_i32", -140000, yy + 4000, 8000)
    ib = d.if_block(c, t, z, -110000, yy)
    sd = d.defn(f"step_{btn}", -85000, yy, "int32")
    d.wire(f"#{ib}", f"#{sd}")
d.eq("value_prev", "SEL_INIT -> pre value", -100000, 40000, "int32", 30000)
e = d.expr("(value_prev + step_dec10 + step_dec1 + step_inc1 + step_inc10 + 360_i32) mod 360_i32",
           -40000, 0, 80000)
d.wire(f"#{e}", f"#{o}")
parts.append(simple("SelValue", "node SelValue (dec10: bool;\n               dec1: bool;\n"
                    "               inc1: bool;\n               inc10: bool;)\n  returns (value: int32;)", d))

# ---- value_to_text -----------------------------------------------------------
d = D()
o = d.defn("text", 0, 0, local=False)
e = d.expr("[48_i32 + (value / 100_i32) mod 10_i32, 48_i32 + (value / 10_i32) mod 10_i32, "
           "48_i32 + value mod 10_i32] @ (0_i32 ^ 252)", -70000, 0, 120000)
d.wire(f"#{e}", f"#{o}")
parts.append(simple("value_to_text", "function value_to_text (value: int32;)\n"
                    "  returns (text: TextArray;)", d))

# ---- Toggle ------------------------------------------------------------------
d = D()
o = d.defn("on", 0, 0, local=False)
d.eq("on_prev", "init -> pre on", -100000, 8000, "bool")
d.eq("rise", "pressed and not (false -> pre pressed)", -100000, -8000, "bool", 42000)
c = d.expr("rise", -60000, -6000, 10000)
t = d.expr("not on_prev", -60000, 0, 16000)
f = d.expr("on_prev", -60000, 6000, 12000)
e = d.if_block(c, t, f, -30000, 0)
d.wire(f"#{e}", f"#{o}")
parts.append(simple("Toggle", "node Toggle (pressed: bool;\n             init: bool;)\n"
                    "  returns (on: bool;)", d))

# ---- FcuToCommand ------------------------------------------------------------
d = D()
o = d.defn("command", 0, 0, local=False)
y = -30000
for btn in ("ap1", "pull", "push", "loc", "appr", "ref"):
    b = d.block("Edge", -120000, y, 16000, 6000)
    src = d.expr(f"{btn}_btn", -150000, y, 14000)
    dd = d.defn(f"{btn}_rise", -95000, y, "bool")
    d.wire(f"#{src}", f"#{b} .(pressed)")
    d.wire(f"#{b} .(rise)", f"#{dd}")
    y += 10000
d.eq("ap_on", "active_mode <> ModeValue::MANUAL", -100000, y, "bool", 40000)
d.eq("basic_active", "active_mode = ModeValue::HDG or active_mode = ModeValue::TRK", -100000, y + 16000,
     "bool", 70000)
# basic = if trk_ref then CMD_ENGAGE_TRK else CMD_ENGAGE_HDG
bc = d.expr("trk_ref", -160000, y + 30000, 10000)
bt = d.expr("APMR::CMD_ENGAGE_TRK", -160000, y + 36000, 24000)
bh = d.expr("APMR::CMD_ENGAGE_HDG", -160000, y + 42000, 24000)
bi = d.if_block(bc, bt, bh, -130000, y + 36000)
bd = d.defn("basic", -105000, y + 36000, "APMR::ModeCommand")
d.wire(f"#{bi}", f"#{bd}")
# AP1 branch: if ap_on then CMD_AP_OFF else basic
ac = d.expr("ap_on", -100000, -60000, 10000)
at = d.expr("APMR::CMD_AP_OFF", -100000, -54000, 20000)
ab = d.expr("basic", -100000, -48000, 10000)
ap1_cmd = d.if_block(ac, at, ab, -70000, -54000)
# REF branch: if basic_active then basic else CMD_NONE
rc = d.expr("basic_active", -100000, 60000, 16000)
rb = d.expr("basic", -100000, 66000, 10000)
rn = d.expr("APMR::CMD_NONE", -100000, 72000, 18000)
ref_cmd = d.if_block(rc, rb, rn, -70000, 66000)
# one-hot selector from the button edges (one click per cycle -> single bit)
# each bit: graphical if block  rise -> weight / 0
zero = None
for k, btn in enumerate(("ap1", "pull", "push", "loc", "appr", "ref")):
    yy = -120000 + k * 14000
    bc_ = d.expr(f"{btn}_rise", -200000, yy - 4000, 14000)
    bw_ = d.expr(f"{1 << k}_i32", -200000, yy, 10000)
    bz_ = d.expr("0_i32", -200000, yy + 4000, 8000)
    bi_ = d.if_block(bc_, bw_, bz_, -170000, yy)
    bv_ = d.defn(f"bit_{btn}", -145000, yy, "int32")
    d.wire(f"#{bi_}", f"#{bv_}")
sel = d.expr("bit_ap1 + bit_pull + bit_push + bit_loc + bit_appr + bit_ref", -90000, -20000, 70000)
pull_cmd = d.expr("basic", -60000, 20000, 10000)
push_cmd = d.expr("APMR::CMD_ENGAGE_NAV", -60000, 28000, 24000)
loc_cmd = d.expr("APMR::CMD_ENGAGE_LOC", -60000, 36000, 24000)
appr_cmd = d.expr("APMR::CMD_ENGAGE_APP_NAV", -60000, 44000, 28000)
none_cmd = d.expr("APMR::CMD_NONE", -60000, 52000, 18000)
e = d.case_block(sel, [("1_i32", ap1_cmd), ("2_i32", pull_cmd), ("4_i32", push_cmd),
                       ("8_i32", loc_cmd), ("16_i32", appr_cmd), ("32_i32", ref_cmd)],
                 none_cmd, -25000, 0)
d.wire(f"#{e}", f"#{o}")
parts.append(simple("FcuToCommand",
                    "node FcuToCommand (ap1_btn: bool;\n                   pull_btn: bool;\n"
                    "                   push_btn: bool;\n                   loc_btn: bool;\n"
                    "                   appr_btn: bool;\n                   ref_btn: bool;\n"
                    "                   trk_ref: bool;\n                   active_mode: APMR::LateralMode;)\n"
                    "  returns (command: APMR::ModeCommand;)", d))

# ---- TestHarness -------------------------------------------------------------
d = D()
o = d.defn("status", 260000, 0, local=False)
panel = d.block("AutopilotPanel::AutopilotPanel", 0, 0, 50000, 90000)
fcu = d.block("FcuToCommand", 80000, -20000, 40000, 40000)
mgr = d.block("APMR::AutopilotModeManager", 170000, 0, 50000, 12000)

# FCU buttons -> command
for port, btn in (("ap1_pressed", "ap1_btn"), ("pull_pressed", "pull_btn"), ("push_pressed", "push_btn"),
                  ("loc_pressed", "loc_btn"), ("appr_pressed", "appr_btn"), ("ref_pressed", "ref_btn")):
    d.wire(f"#{panel} .({port})", f"#{fcu} .({btn})")
d.wire(f"#{fcu} .(command)", f"#{mgr} .(command)")

# HDG/TRK reference toggle (default HDG)
tr = d.block("Toggle", 80000, -70000, 18000, 8000)
fl = d.expr("false", 50000, -68000, 8000)
trd = d.defn("trk_ref", 110000, -70000, "bool")
d.wire(f"#{panel} .(ref_pressed)", f"#{tr} .(pressed)")
d.wire(f"#{fl}", f"#{tr} .(init)")
d.wire(f"#{tr} .(on)", f"#{trd}")
t1 = d.expr("trk_ref", 60000, -40000, 12000)
d.wire(f"#{t1}", f"#{fcu} .(trk_ref)")
am = d.expr("prev_status.active_mode", 50000, -2000, 28000)
d.wire(f"#{am}", f"#{fcu} .(active_mode)")

# Sensor toggles (default valid) -> SensorStatus
y = -130000
for btn, _, field in SENSORS:
    t = d.block("Toggle", 80000, y, 18000, 8000)
    tv = d.expr("true", 50000, y + 2000, 8000)
    dd = d.defn(field, 110000, y, "bool")
    d.wire(f"#{panel} .({btn})", f"#{t} .(pressed)")
    d.wire(f"#{tv}", f"#{t} .(init)")
    d.wire(f"#{t} .(on)", f"#{dd}")
    y += 12000
sens = d.expr("{" + ", ".join(f"{f}: {f}" for _, _, f in SENSORS) + "}: APMR::SensorStatus",
              140000, 12000, 120000)
d.wire(f"#{sens}", f"#{mgr} .(sensors)")
rs = d.expr("false", 140000, 6000, 8000)
d.wire(f"#{rs}", f"#{mgr} .(reset)")

# status output and one-cycle delayed copy for the panel (breaks the loop)
st = d.defn("cur_status", 230000, 0, "APMR::ModeStatus")
d.wire(f"#{mgr} .(status)", f"#{st}")
so = d.expr("cur_status", 250000, 6000, 14000)
d.wire(f"#{so}", f"#{o}")
d.eq("prev_status", "APMR::INIT_STATUS -> pre cur_status", -150000, -160000, "APMR::ModeStatus", 50000)

# panel inputs ---------------------------------------------------------------
y = -110000
def to_panel(port, text, w=None):
    global y
    e = d.expr(text, -80000, y, w or max(20000, len(text) * 900))
    d.wire(f"#{e}", f"#{panel} .({port})")
    y += 5000

# active mode text
mt = d.block("mode_to_text", -60000, -140000, 22000, 6000)
mi = d.expr("prev_status.active_mode", -100000, -140000, 26000)
d.wire(f"#{mi}", f"#{mt} .(mode)")
d.wire(f"#{mt} .(text)", f"#{panel} .(active_mode)")
# depth
dt = d.block("depth_to_text", -60000, -130000, 22000, 6000)
di = d.expr("(prev_status.stack.sz :> uint8)", -100000, -130000, 30000)
d.wire(f"#{di}", f"#{dt} .(depth)")
d.wire(f"#{dt} .(text)", f"#{panel} .(stack_depth)")
# 8 stack levels
for k in range(8):
    lt = d.block("level_to_text", -60000, -120000 + k * 10000 + 30000, 22000, 8000)
    si = d.expr("prev_status.stack", -100000, -120000 + k * 10000 + 28000, 18000)
    ii = d.expr(f"{k}_ui8", -100000, -120000 + k * 10000 + 32000, 8000)
    d.wire(f"#{si}", f"#{lt} .(stack)")
    d.wire(f"#{ii}", f"#{lt} .(index)")
    d.wire(f"#{lt} .(text)", f"#{panel} .(stack_level_{k + 1})")

y = 0
# reversion memo (held), FMA box (held after mode change), AP engaged
hf = d.block("HoldFor", -60000, 30000, 18000, 6000)
hfi = d.expr("prev_status.mode_failed", -100000, 30000, 26000)
d.wire(f"#{hfi}", f"#{hf} .(trigger)")
d.wire(f"#{hf} .(hold)", f"#{panel} .(mode_failed)")
hb = d.block("HoldFor", -60000, 40000, 18000, 6000)
hbi = d.expr("prev_status.active_mode <> (ModeValue::MANUAL -> pre prev_status.active_mode)",
             -130000, 40000, 70000)
d.wire(f"#{hbi}", f"#{hb} .(trigger)")
d.wire(f"#{hb} .(hold)", f"#{panel} .(fma_box)")
y = 50000
to_panel("ap_engaged", "prev_status.active_mode <> ModeValue::MANUAL")
# sensor validity (delayed toggle states)
for _, port, field in SENSORS:
    to_panel(port, f"true -> pre {field}")
# availability and active flags
for key, enum in MODES:
    to_panel(f"{key}_available", f"prev_status.available.{key}")
    to_panel(f"{key}_active", f"prev_status.active_mode = ModeValue::{enum}")
to_panel("trk_ref", "false -> pre trk_ref")

# FCU knob: selected heading/track value -> window (one cycle delayed for the panel loop)
sv = d.block("SelValue", 80000, -95000, 20000, 12000)
for port, inp in (("dec10_pressed", "dec10"), ("dec1_pressed", "dec1"),
                  ("inc1_pressed", "inc1"), ("inc10_pressed", "inc10")):
    d.wire(f"#{panel} .({port})", f"#{sv} .({inp})")
svd = d.defn("sel_value", 110000, -95000, "int32")
d.wire(f"#{sv} .(value)", f"#{svd}")
vt = d.block("value_to_text", -60000, 110000, 22000, 6000)
vi = d.expr("SEL_INIT -> pre sel_value", -100000, 110000, 28000)
d.wire(f"#{vi}", f"#{vt} .(value)")
d.wire(f"#{vt} .(text)", f"#{panel} .(sel_value)")

parts.append("node TestHarness ()\n  returns (status: APMR::ModeStatus;)\n{\n  diagram\n" + d.body() + "\n}\n")

with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(parts))
print("written", OUT)

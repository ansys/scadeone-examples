"""Generate ScadeOne/assets/APMR-Test.swant for the Airbus-style mode set.

Each harness drives AutopilotModeManager with a command per cycle (graphical
case block on _current_cycle) and a sensor set (graphical if block: all valid,
or one sensor failed from a given cycle on), and asserts the active mode and
stack depth at a given cycle.
No textual if-then-else and no group references mixed with other text.
Run:  py -3 gen_tests.py <path-to-APMR-Test.swant>
"""
import sys

OUT = sys.argv[1]
ALL = "APMR::ALL_SENSORS_VALID"

# name, {cycle: command}, sensor fault (field, from_cycle) or None, checks [(cycle, mode, depth)]
TESTS = [
    ("InitialState", {}, None, [(1, "MANUAL", 1)]),
    ("EngageHdg", {1: "CMD_ENGAGE_HDG"}, None, [(2, "HDG", 2)]),
    ("HdgTrkSwapKeepsDepth", {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_TRK"}, None, [(3, "TRK", 2)]),
    ("StackGrowsToApproach",
     {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_NAV", 3: "CMD_ENGAGE_APP_NAV"}, None, [(4, "APP_NAV", 4)]),
    ("GpsLossRevertsAppNavToNav",
     {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_NAV", 3: "CMD_ENGAGE_APP_NAV"}, ("gps_valid", 5),
     [(5, "NAV", 3)]),
    ("FmsLossRevertsToHdg",   # APP NAV and NAV both invalid -> two pops, one per cycle
     {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_NAV", 3: "CMD_ENGAGE_APP_NAV"}, ("fms_valid", 5),
     [(6, "HDG", 2)]),
    ("IlsLossRevertsLocToNav",
     {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_NAV", 3: "CMD_ENGAGE_LOC"}, ("ils_valid", 5),
     [(5, "NAV", 3)]),
    ("AttitudeLossDisconnectsAp",
     {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_NAV", 3: "CMD_ENGAGE_LOC"}, ("ir_att_valid", 5),
     [(8, "MANUAL", 1)]),
    ("UnavailableModeRejected", {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_LOC"}, ("ils_valid", 1),
     [(3, "HDG", 2)]),
    ("ApOffClearsStack",
     {1: "CMD_ENGAGE_HDG", 2: "CMD_ENGAGE_NAV", 3: "CMD_ENGAGE_LOC", 4: "CMD_AP_OFF"}, None,
     [(5, "MANUAL", 1)]),
]


def pos(x, y, w=None):
    wh = f',"wh":"{w};3200"' if w else ""
    return f'#pragma diagram {{"xy":"H{x};V{y}"{wh}}} #end'


def harness(name, cmds, fault, checks):
    stop = max(c for c, *_ in checks)
    L = [f"_harness {name}", "{", "  diagram",
         f"    (#1 def _stop_condition\n    {pos(0, -50000, 20000)})",
         f"    (#2 expr _current_cycle > {stop}\n    {pos(-40000, -50000, 24000)})",
         "    (#10 block APMR::AutopilotModeManager\n    #pragma swt under_test #end\n"
         '    #pragma diagram {"xy":"H0;V0","wh":"30000;20000"} #end)',
         f"    (#22 expr false\n    {pos(-50000, 12000, 10000)})",
         f"    (#23 def st\n    {pos(40000, 0, 10000)})"]
    W = ["    (#40 wire #2 => #1)", "    (#43 wire #22 => #10 .(reset))",
         "    (#44 wire #10 .(status) => #23)"]

    # ---- command: case block on _current_cycle ---------------------------------
    n = 200
    if cmds:
        case, sel = n, n + 1
        L.append(f"    (#{n + 2} expr _current_cycle\n    {pos(-130000, -30000, 18000)})")
        W.append(f"    (#{n + 3} wire #{n + 2} => #{sel})")
        groups, arms, k = [sel], [], n + 10
        for i, (c, v) in enumerate(sorted(cmds.items())):
            g, src = k, k + 1
            L.append(f"    (#{src} expr APMR::{v}\n    {pos(-130000, -24000 + i * 6000, 26000)})")
            W.append(f"    (#{k + 2} wire #{src} => #{g})")
            arms.append(f"| {c}: #{g}")
            groups.append(g)
            k += 3
        gdef, dsrc = k, k + 1
        L.append(f"    (#{dsrc} expr APMR::CMD_NONE\n    {pos(-130000, -24000 + len(cmds) * 6000, 20000)})")
        W.append(f"    (#{k + 2} wire #{dsrc} => #{gdef})")
        arms.append(f"| default: #{gdef}")
        groups.append(gdef)
        where = "\n".join(f"        (#{g} group)" for g in groups)
        arm_lines = "\n".join(f"        {a.replace(': #', ' : #')}" for a in arms)
        L.append(f"    (#{case} expr\n      case #{sel} of\n{arm_lines}\n      where\n{where}\n"
                 f'    #pragma diagram {{"xy":"H-60000;V-10000","wh":"16000;{4000 + 4000 * len(groups)}"}} #end)')
        W.append(f"    (#41 wire #{case} => #10 .(command))")
    else:
        L.append(f"    (#20 expr APMR::CMD_NONE\n    {pos(-60000, -10000, 20000)})")
        W.append("    (#41 wire #20 => #10 .(command))")

    # ---- sensors: all valid, or graphical if block for a fault ---------------
    if fault is None:
        L.append(f"    (#21 expr {ALL}\n    {pos(-60000, 0, 28000)})")
        W.append("    (#42 wire #21 => #10 .(sensors))")
    else:
        field, from_cycle = fault
        L += [f"    (#300 expr _current_cycle >= {from_cycle}\n    {pos(-130000, -4000, 26000)})",
              f"    (#301 expr {ALL} with .{field} = false\n    {pos(-130000, 2000, 60000)})",
              f"    (#302 expr {ALL}\n    {pos(-130000, 8000, 28000)})",
              "    (#303 expr if #304 then #305 else #306\n      where\n        (#304 group)\n"
              f"        (#305 group)\n        (#306 group)\n    {pos(-60000, 2000)})"]
        W += ["    (#307 wire #300 => #304)", "    (#308 wire #301 => #305)",
              "    (#309 wire #302 => #306)", "    (#42 wire #303 => #10 .(sensors))"]

    # ---- checks -------------------------------------------------------------
    n = 100
    for k, (cyc, mode, depth) in enumerate(checks):
        cond = f"st.active_mode = ModeValue::{mode}"
        if depth is not None:
            cond += f" and st.stack.sz = {depth}_ui32"
        L.append(f"    (#{n} expr _current_cycle <> {cyc} or ({cond})\n    {pos(80000, k * 8000, 90000)})")
        L.append(f"    (assert $Check{k + 1}: #{n + 1} ;\n      where\n        (#{n + 1} group)\n"
                 f'    #pragma diagram {{"xy":"H190000;V{k * 8000}"}} #end)')
        W.append(f"    (#{n + 2} wire #{n} => #{n + 1})")
        n += 10
    return "\n".join(L + ["    "] + W + ["    ", "    (var\n        st;)", "}", ""])


with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("-- version swan: 2027.0 graph: 2.2 swant: 1.1\nuse APMR;\n\nuse APMR::ModeValue;\n\n")
    fh.write("\n".join(harness(*t) for t in TESTS))
print("written", OUT, len(TESTS), "harnesses")

# Autopilot Mode Reversion Panel – User Manual

This manual describes the co-simulation panel (SCADE Display `AutopilotPanel`)
driving the SCADE One model `TestHarness::TestHarness` /
`APMR::AutopilotModeManager`.

The panel is **Airbus-inspired (A320 family lateral modes), not a replica**.
Simplifications are marked with *(simplified)*.

---

## 1. Panel overview

```
+--------------------------------------------------------------+
| FMA strip:   [   ] [   ] [ lateral mode ] [   ] [ AP1 ]      |
+------------------+------------------+------------------------+
| MODE STACK       | SENSORS          | MEMO                   |
| (logic view)     | IRS ATT IRS HDG  | amber messages         |
| levels 8 ... 1   | FMS              | (only when abnormal)   |
| DEPTH            | GPS  ILS         |                        |
+------------------+------------------+------------------------+
| FCU - LATERAL                                                |
| HDG/TRK window   HDG V/S   LOC    AP1    APPR                |
| PULL  PUSH       TRK FPA                                     |
| <<  <  >  >>                                                 |
+--------------------------------------------------------------+
```

**Start-up state:** AP off (stack = `AP OFF`, depth 1), all sensors valid,
reference = HDG, selected value = `000`, MEMO empty.

**Hover:** a cyan frame appears around any button while the mouse is over it.

**Click behaviour:** every button reacts **once per click** (rising edge);
holding a button down does not repeat the action.

---

## 2. Lateral modes

| Mode | Meaning | Needs (sensors) |
|------|---------|-----------------|
| AP OFF | No autopilot (stack bottom, always valid) | – |
| HDG | Fly the selected heading | IRS ATT + IRS HDG |
| TRK | Fly the selected track | IRS ATT + IRS HDG |
| NAV | Follow the FMS flight plan (managed) | IRS ATT + IRS HDG + FMS |
| LOC | Track the ILS localizer | IRS ATT + IRS HDG + ILS |
| APP NAV | RNAV (GPS) non-precision approach (managed) | IRS ATT + IRS HDG + FMS + GPS |

---

## 3. FCU buttons – what happens when I press …

### AP1
| Situation | Result |
|-----------|--------|
| AP off | Engages the **basic mode**: HDG if the reference is HDG, TRK if the reference is TRK. Pushed on the stack. |
| AP on (any mode) | **AP OFF:** the whole stack is cleared to `AP OFF` (depth 1). |

The three green bars on AP1 are lit while any AP mode is active.

### PULL (HDG/TRK knob pulled = *selected* guidance)
Engages **HDG** (reference HDG) or **TRK** (reference TRK).
- If HDG/TRK is not on top of the stack, it is **pushed** (stack grows by 1).
- If the other one of HDG/TRK is active, it is **replaced** (stack depth unchanged).
- If the same mode is already active: nothing happens.
- Works with AP off as well (engages the AP). *(simplified: no separate
  flight-director logic)*

### PUSH (HDG/TRK knob pushed = *managed* guidance)
Engages **NAV**, pushed on the stack.
Rejected (nothing happens) if NAV is not available (FMS or IRS invalid).

### LOC
Engages **LOC**, pushed on the stack. Green bars on LOC while active.
Rejected if ILS or IRS is invalid.
*(simplified: no "armed" phase – LOC engages immediately, no capture)*

### APPR
Engages **APP NAV**, pushed on the stack. Green bars on APPR while active.
Rejected if FMS, GPS or IRS is invalid.
*(simplified: no "armed" phase, no ILS approach/G/S modes)*

### HDG V/S – TRK FPA (reference switch)
Toggles the lateral reference between **HDG** and **TRK**.
- The cyan text below the button shows the current reference.
- The label above the FCU window changes to HDG or TRK.
- If HDG or TRK is currently active, the active mode is **swapped** in place
  (HDG ↔ TRK, stack depth unchanged).
- Otherwise only the reference changes; it is used by the next PULL or AP1.

### Knob turn: `<<`  `<`  `>`  `>>`
Change the selected heading/track value by **−10 / −1 / +1 / +10 degrees**.
- Range 000…359, wraps around (`000` −1 → `359`, `355` +10 → `005`).
- Display only: the value is shown in the window but does not influence the
  mode logic. *(simplified: no aircraft is flown)*

### HDG/TRK window
| Active mode | Window shows |
|-------------|--------------|
| NAV or APP NAV (managed) | `- - -` and the amber **managed dot** |
| AP OFF, HDG, TRK, LOC | the selected value, e.g. `270` |

*(simplified: on the real aircraft PULL from NAV synchronises to the current
heading, and turning the knob in NAV shows the value only for a few seconds)*

---

## 4. Sensor buttons (overhead style)

Each click toggles the sensor **valid ↔ failed**. A failed sensor shows an
amber **FAULT** in its pushbutton. All sensors are valid at start.

| Button off | Modes that become unavailable (MEMO "… INOP") |
|------------|-----------------------------------------------|
| IRS ATT | all (HDG, TRK, NAV, LOC, APP NAV) |
| IRS HDG | all (HDG, TRK, NAV, LOC, APP NAV) |
| FMS | NAV, APP NAV |
| GPS | APP NAV |
| ILS | LOC |

IRS ATT and IRS HDG have the same effect in this model (both feed every AP
mode). *(simplified: a real A320 has three IRs and loses nothing when one
fails)*

Switching a sensor back on makes the modes available again, but does **not**
re-engage a mode that was lost – the pilot has to select it again.

---

## 5. Mode reversion (what happens when a sensor fails)

If the **active** mode becomes invalid, the model removes it from the stack
and falls back to the mode below it – **one level per cycle**, until a valid
mode is on top (at the latest `AP OFF`).

Examples with stack `AP OFF > HDG > NAV > APP NAV`:

| Action | Result |
|--------|--------|
| GPS off | APP NAV removed → **NAV** active (depth 3) |
| FMS off | APP NAV, then NAV removed → **HDG** active (depth 2) |
| ILS off | nothing (LOC is not in the stack) |
| IRS ATT off | everything removed → **AP OFF** (depth 1) |

Example with stack `AP OFF > HDG > NAV > LOC`:

| Action | Result |
|--------|--------|
| ILS off | LOC removed → **NAV** active |

Modes **below** the active one are only checked when they become the top
again; an invalid mode lower in the stack stays there until it is reached.

On every reversion:
- MEMO shows amber **LAT REVERSION** for about 10 s.
- The FMA shows the new mode in green with a **white box** for about 10 s.

---

## 6. Displays

### FMA strip (top)
- **Centre column:** active lateral mode in green (empty when AP off).
- **White box** around the mode for ~10 s after every mode change
  (engagement or reversion).
- **Right column:** `AP1` in white while the AP is engaged.

### MODE STACK (logic view, left)
- Levels **1 (bottom) … 8 (top)**; the top filled level is the active mode.
- Empty levels show `---`; **DEPTH** shows the number of filled levels.
- This view exists to explain the reversion logic – a real cockpit does not
  show a mode stack.

### MEMO (right) – dark cockpit
Empty in normal operation. Amber lines appear only when relevant:
- `LAT REVERSION` – for ~10 s after an automatic reversion.
- `HDG INOP`, `TRK INOP`, `NAV INOP`, `LOC INOP`, `APP NAV INOP` – while the
  mode is unavailable because of a failed sensor.

---

## 7. Stack rules and limits

| Rule | Effect |
|------|--------|
| Engage a mode | pushed on top (stack +1) |
| HDG ↔ TRK | top replaced (stack unchanged) |
| Engage the mode that is already active | nothing |
| Engage an unavailable mode | rejected, nothing |
| Active mode becomes invalid | popped, one level per cycle |
| AP1 while AP on | stack cleared to `AP OFF` |
| **Stack full (8 levels)** | further engagements are **silently ignored** – use AP1 (AP OFF) to clear |

There is no button to remove a single level manually (as on the real
aircraft: the pilot selects another mode instead). Re-selecting a mode that
is already lower in the stack pushes it again (duplicates are possible).

---

## 8. Timing notes

- The panel shows the model state with a delay of **one cycle** (needed to
  break the panel ↔ model feedback loop).
- The "~10 s" for the white FMA box and the LAT REVERSION memo is
  `FMA_BOX_CYCLES = 100` cycles in `TestHarness.swani`, assuming a 100 ms
  co-simulation cycle. Adjust the constant for a different cycle time.

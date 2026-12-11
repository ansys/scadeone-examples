# Autopilot Mode Reversion System

## System Specification for SCADE One + SCADE Display Implementation

**Document Version:** 1.0  
**Date:** November 2026  
**Author:** Generated for Blog Article  

---

## 1. Overview

This document specifies an **Autopilot Lateral Mode Reversion System** that demonstrates the use of a generic stack library in a safety-critical aerospace application. The system consists of:

1. **SCADE One Model** - Functional logic using the existing `STACK` library
2. **SCADE Display Panel** - HMI for mode control and stack visualization
3. **Test Harness** - Integration connecting both for simulation

### 1.1 Real-World Context

Modern autopilot systems operate in multiple automation modes forming a degradation hierarchy. When a higher-automation mode fails (e.g., GPS loss invalidates LNAV), the system must automatically **revert to the previous mode**. This LIFO behavior maps directly to a stack data structure.

```
┌─────────────────────────────────────────────────────────────────┐
│              LATERAL AUTOPILOT MODE HIERARCHY                   │
├─────────────────────────────────────────────────────────────────┤
│  Level 4: LNAV      - Lateral Navigation (follows flight plan) │
│  Level 3: HDG_SEL   - Heading Select (follows selected heading)│
│  Level 2: ROLL_HOLD - Roll Hold (maintains bank angle)         │
│  Level 1: MANUAL    - Direct pilot control (always available)  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Existing Stack Library Reference

The implementation uses the existing generic stack library located at:
```
D:\Projekte\S-One\Projects\tp_so_lib_stack\
```

### 2.1 Library Interface Summary

**Package:** `STACK::StackName`

| Element | Type | Description |
|---------|------|-------------|
| `N` | `const uint32` | Maximum stack depth |
| `value` | `type` | Element type (from `Value` interface) |
| `t` | `type` | Stack type: `{sz: uint32, v: value^N}` |
| `empty` | `const t` | Initial empty stack |
| `push_status` | `type` | `StackFull {} \| Pushed {}` |
| `poppeek_status` | `type` | `Value {value} \| StackEmpty {}` |

**Functions:**

| Function | Signature | Description |
|----------|-----------|-------------|
| `is_empty` | `(s: t) → (e: bool)` | Returns true if stack is empty |
| `clear` | `(s_in*: t) → (s_out at s_in: t)` | Clears the stack |
| `push` | `(s_in*: t, v: value) → (s_out at s_in: t, status: push_status)` | Push value onto stack |
| `pop` | `(s_in*: t) → (s_out at s_in: t, status: poppeek_status)` | Pop and return top value |
| `peek` | `(s_in: t) → (status: poppeek_status)` | Return top value without removing |

### 2.2 Value Interface Requirements

The stack library requires a `Value` interface providing:
- `t` - The value type
- `d` - Default value
- `M` - Size parameter (for array types)

---

## 3. SCADE One Model Specification

### 3.1 Project Structure

```
AutopilotModeReversion/
├── AutopilotModeReversion.sproj
├── assets/
│   ├── APMR.swani                    -- Package interface
│   ├── APMR.swan                     -- Package implementation
│   ├── APMR-ModeValue.swani          -- Value interface for stack instantiation
│   ├── APMR-Test.swant               -- Test scenarios
│   └── ... (additional test files)
└── lib/
    └── tp_so_lib_stack/              -- Link to existing stack library
```

### 3.2 Type Definitions

#### 3.2.1 Lateral Mode Enumeration

```swan
-- APMR-ModeValue.swani
-- version swan: 2027.0 graph: 2.1

-- Lateral autopilot modes in degradation order
type t = enum { MANUAL, ROLL_HOLD, HDG_SEL, LNAV };

-- Default mode (lowest automation level)
const d: t = MANUAL;

-- Size parameter (1 for enum, treated as single element)
const M: uint16 = 1;
```

#### 3.2.2 Package Interface

```swan
-- APMR.swani
-- version swan: 2027.0 graph: 2.1

-- Import stack library instantiated with our mode type
use STACK::StackName (
    Value = APMR::ModeValue,
    N = 4
) as ModeStack;

-- Re-export types for external use
type LateralMode = APMR::ModeValue::t;
type ModeStackType = ModeStack::t;

-- Command type for mode changes
type ModeCommand = enum { 
    CMD_NONE,           -- No command
    CMD_ENGAGE_LNAV,    -- Engage LNAV mode
    CMD_ENGAGE_HDG,     -- Engage HDG_SEL mode
    CMD_ENGAGE_ROLL,    -- Engage ROLL_HOLD mode
    CMD_DISENGAGE,      -- Disengage current mode (pop)
    CMD_RESET           -- Reset to MANUAL only
};

-- Failure flags from sensors/systems
type SensorStatus = {
    gps_valid: bool,        -- GPS available for LNAV
    heading_valid: bool,    -- Heading reference valid for HDG_SEL
    attitude_valid: bool    -- Attitude reference valid for ROLL_HOLD
};

-- Output status for display
type ModeStatus = {
    active_mode: LateralMode,       -- Currently active mode
    mode_armed: LateralMode,        -- Next mode to engage (if any)
    stack_depth: uint32,            -- Current stack depth
    stack_modes: LateralMode^4,     -- All modes in stack (for display)
    mode_failed: bool,              -- Mode just reverted due to failure
    at_manual: bool,                -- At lowest automation level
    lnav_available: bool,           -- LNAV can be engaged
    hdg_available: bool,            -- HDG_SEL can be engaged
    roll_available: bool            -- ROLL_HOLD can be engaged
};

-- Main autopilot mode manager node
node AutopilotModeManager (
    command: ModeCommand;           -- Pilot command input
    sensors: SensorStatus;          -- Sensor validity
    reset: bool;                    -- System reset
)
returns (
    status: ModeStatus;             -- Mode status output
);
```

### 3.3 Node Implementation

#### 3.3.1 Main Mode Manager Node

```swan
-- APMR.swan
-- version swan: 2027.0 graph: 2.1

use APMR as Self;
use STACK::StackName (
    Value = APMR::ModeValue,
    N = 4
) as ModeStack;

node AutopilotModeManager (
    command: ModeCommand;
    sensors: SensorStatus;
    reset: bool;
)
returns (
    status: ModeStatus;
)
{
    -- Stack state variable with initialization
    var mode_stack: ModeStack::t;
    
    -- Initialize with MANUAL on stack
    let init_stack: ModeStack::t = 
        (ModeStack::push(ModeStack::empty, MANUAL)).0;
    
    -- Previous cycle stack (for state machine)
    let prev_stack: ModeStack::t = init_stack -> pre mode_stack;
    
    -- Determine mode availability based on sensors
    let lnav_ok: bool = sensors.gps_valid and sensors.heading_valid and sensors.attitude_valid;
    let hdg_ok: bool = sensors.heading_valid and sensors.attitude_valid;
    let roll_ok: bool = sensors.attitude_valid;
    
    -- Get current active mode
    let current_mode: LateralMode = match ModeStack::peek(prev_stack) with
        | ModeStack::Value { v } => v
        | ModeStack::StackEmpty {} => MANUAL
    ;
    
    -- Check if current mode is still valid
    let mode_valid: bool = match current_mode with
        | LNAV => lnav_ok
        | HDG_SEL => hdg_ok
        | ROLL_HOLD => roll_ok
        | MANUAL => true  -- MANUAL is always valid
    ;
    
    -- Compute next stack state based on commands and validity
    var next_stack: ModeStack::t;
    var failed: bool = false;
    
    activate
        -- Reset command: clear and push MANUAL
        if reset or command = CMD_RESET then {
            let cleared: ModeStack::t = ModeStack::clear(prev_stack);
            (next_stack, _) = ModeStack::push(cleared, MANUAL);
        }
        -- Mode failure: pop to previous mode
        elsif not mode_valid then {
            (next_stack, _) = ModeStack::pop(prev_stack);
            failed = true;
        }
        -- Engage LNAV (if valid and not already active)
        elsif command = CMD_ENGAGE_LNAV and lnav_ok and current_mode <> LNAV then {
            (next_stack, _) = ModeStack::push(prev_stack, LNAV);
        }
        -- Engage HDG_SEL
        elsif command = CMD_ENGAGE_HDG and hdg_ok and current_mode <> HDG_SEL then {
            (next_stack, _) = ModeStack::push(prev_stack, HDG_SEL);
        }
        -- Engage ROLL_HOLD
        elsif command = CMD_ENGAGE_ROLL and roll_ok and current_mode <> ROLL_HOLD then {
            (next_stack, _) = ModeStack::push(prev_stack, ROLL_HOLD);
        }
        -- Disengage current mode (pop)
        elsif command = CMD_DISENGAGE and not ModeStack::is_empty(prev_stack) then {
            -- Don't pop if only MANUAL remains
            activate
                if prev_stack.sz > 1 then {
                    (next_stack, _) = ModeStack::pop(prev_stack);
                }
                else {
                    next_stack = prev_stack;
                }
        }
        -- No change
        else {
            next_stack = prev_stack;
        }
    
    -- Update stack state
    mode_stack = next_stack;
    
    -- Build output status
    let new_active: LateralMode = match ModeStack::peek(mode_stack) with
        | ModeStack::Value { v } => v
        | ModeStack::StackEmpty {} => MANUAL
    ;
    
    -- Extract stack contents for display (pad with MANUAL)
    let stack_arr: LateralMode^4 = [
        mode_stack.v[0] default MANUAL,
        mode_stack.v[1] default MANUAL,
        mode_stack.v[2] default MANUAL,
        mode_stack.v[3] default MANUAL
    ];
    
    status = {
        active_mode = new_active,
        mode_armed = MANUAL,  -- Could be extended for armed mode logic
        stack_depth = mode_stack.sz,
        stack_modes = stack_arr,
        mode_failed = failed,
        at_manual = ModeStack::is_empty(mode_stack) or new_active = MANUAL,
        lnav_available = lnav_ok,
        hdg_available = hdg_ok,
        roll_available = roll_ok
    };
}
```

### 3.4 Helper Functions

```swan
-- Additional utility functions in APMR.swan

-- Convert mode enum to display index (0-3)
function mode_to_index (m: LateralMode;)
returns (idx: uint8;)
{
    idx = match m with
        | MANUAL => 0
        | ROLL_HOLD => 1
        | HDG_SEL => 2
        | LNAV => 3
    ;
}

-- Check if a mode is higher automation than another
function is_higher_mode (a: LateralMode; b: LateralMode;)
returns (higher: bool;)
{
    higher = mode_to_index(a) > mode_to_index(b);
}
```

---

## 4. SCADE Display Panel Specification

### 4.1 Panel Layout

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     AUTOPILOT MODE CONTROL PANEL                        │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      ACTIVE MODE                                 │   │
│  │                                                                  │   │
│  │                    ┌─────────────┐                               │   │
│  │                    │    LNAV     │  ← Large active mode display  │   │
│  │                    │             │    (green when active,        │   │
│  │                    └─────────────┘     amber when failed)        │   │
│  │                                                                  │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ┌─────────────────────────┐    ┌─────────────────────────────────┐   │
│  │     MODE BUTTONS        │    │        MODE STACK               │   │
│  │                         │    │                                  │   │
│  │  ┌───────┐ ┌───────┐   │    │   Level 4: [        ]           │   │
│  │  │ LNAV  │ │ DISENG│   │    │   Level 3: [  LNAV  ] ◄─ TOP    │   │
│  │  └───────┘ └───────┘   │    │   Level 2: [ HDG_SEL]           │   │
│  │  ┌───────┐ ┌───────┐   │    │   Level 1: [ MANUAL ] ◄─ BASE   │   │
│  │  │HDG SEL│ │ RESET │   │    │                                  │   │
│  │  └───────┘ └───────┘   │    │   Depth: 3 / 4                   │   │
│  │  ┌───────┐             │    │                                  │   │
│  │  │ ROLL  │             │    └─────────────────────────────────┘   │
│  │  └───────┘             │                                         │
│  │                         │    ┌─────────────────────────────────┐   │
│  └─────────────────────────┘    │      SENSOR STATUS              │   │
│                                  │                                  │   │
│  ┌─────────────────────────┐    │  GPS:      [●] VALID            │   │
│  │      ANNUNCIATIONS      │    │  HEADING:  [●] VALID            │   │
│  │                         │    │  ATTITUDE: [●] VALID            │   │
│  │  [ MODE FAIL ]  (amber) │    │                                  │   │
│  │  [ AT MANUAL ]  (red)   │    │  (Click to toggle for testing)  │   │
│  │                         │    └─────────────────────────────────┘   │
│  └─────────────────────────┘                                         │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Display Elements

#### 4.2.1 Color Scheme

| Color | RGB | Usage |
|-------|-----|-------|
| Background | #1A1A2E | Panel background |
| Active Green | #00FF00 | Active mode, valid sensors |
| Armed White | #FFFFFF | Armed/available modes |
| Inactive Gray | #4A4A4A | Unavailable modes |
| Warning Amber | #FFB000 | Mode failure, caution |
| Alert Red | #FF0000 | At manual warning |
| Button Blue | #0066CC | Button background |
| Button Pressed | #004499 | Pressed button state |

#### 4.2.2 Panel Dimensions

- **Total Panel Size:** 800 x 600 pixels
- **Active Mode Display:** 300 x 100 pixels (centered top)
- **Mode Buttons:** 80 x 40 pixels each
- **Stack Display:** 250 x 200 pixels
- **Sensor Status:** 200 x 120 pixels

### 4.3 SCADE Display Data Interface

#### 4.3.1 Inputs (from SCADE One)

```
-- Display inputs from model
input active_mode_idx: int8;        -- 0=MANUAL, 1=ROLL, 2=HDG, 3=LNAV
input stack_depth: int8;            -- Current stack depth (1-4)
input stack_level_1: int8;          -- Mode at level 1 (bottom)
input stack_level_2: int8;          -- Mode at level 2
input stack_level_3: int8;          -- Mode at level 3
input stack_level_4: int8;          -- Mode at level 4 (top)
input mode_failed: bool;            -- Mode failure annunciation
input at_manual: bool;              -- At manual warning
input lnav_available: bool;         -- LNAV button enabled
input hdg_available: bool;          -- HDG button enabled
input roll_available: bool;         -- ROLL button enabled
input gps_valid: bool;              -- GPS sensor status
input heading_valid: bool;          -- Heading sensor status
input attitude_valid: bool;         -- Attitude sensor status
```

#### 4.3.2 Outputs (to SCADE One)

```
-- Display outputs to model (button presses)
output btn_lnav: bool;              -- LNAV button pressed
output btn_hdg: bool;               -- HDG button pressed
output btn_roll: bool;              -- ROLL button pressed
output btn_disengage: bool;         -- Disengage button pressed
output btn_reset: bool;             -- Reset button pressed
output toggle_gps: bool;            -- Toggle GPS valid (test)
output toggle_heading: bool;        -- Toggle heading valid (test)
output toggle_attitude: bool;       -- Toggle attitude valid (test)
```

### 4.4 SCADE Display Project Structure

```
AutopilotModeReversion_Display/
├── AutopilotModeReversion_Display.etp
├── resources/
│   ├── Colors.sgfx_colors
│   ├── Fonts.sgfx_fonts
│   ├── LineWidths.sgfx_linewidths
│   └── LineStipples.sgfx_linestipples
├── specifications/
│   ├── MainPanel.sgfx              -- Main panel specification
│   ├── ModeButton.ogfx             -- Reusable button component
│   ├── ModeIndicator.ogfx          -- Mode text indicator
│   ├── StackLevel.ogfx             -- Stack level display element
│   ├── SensorIndicator.ogfx        -- Sensor status indicator
│   └── Annunciator.ogfx            -- Warning annunciator
└── code/
    └── (generated)
```

### 4.5 Key Display Components

#### 4.5.1 Active Mode Display

- Large centered rectangle showing current mode text
- Background color changes:
  - **Green (#00FF00)**: Mode active and valid
  - **Amber (#FFB000)**: Mode just failed (flash 3x then settle)
- Mode text: "MANUAL", "ROLL HOLD", "HDG SEL", "LNAV"
- Font: Bold, 36pt

#### 4.5.2 Mode Buttons

Each button is a `ModeButton.ogfx` instance with:
- Plugged `label` text
- Plugged `enabled` boolean (grays out if false)
- Plugged `active` boolean (shows green border if current mode)
- Plugged `pressed` output

Button states:
- **Normal**: Blue background, white text
- **Disabled**: Gray background, dark gray text
- **Pressed**: Darker blue background
- **Active**: Green border highlight

#### 4.5.3 Stack Visualization

Vertical stack of 4 `StackLevel.ogfx` instances:
- Each level shows mode name or empty
- Current stack depth indicated by filled levels
- Top of stack (active mode) highlighted with arrow indicator
- Displays "Depth: X / 4" text below

#### 4.5.4 Sensor Status Panel

Three `SensorIndicator.ogfx` instances:
- **GPS**: Green circle if valid, red X if invalid
- **Heading**: Green circle if valid, red X if invalid  
- **Attitude**: Green circle if valid, red X if invalid
- Clicking toggles validity (for testing)

#### 4.5.5 Annunciators

Two `Annunciator.ogfx` instances:
- **MODE FAIL**: Amber, visible when `mode_failed` = true
- **AT MANUAL**: Red, visible when `at_manual` = true

---

## 5. Test Harness Specification

### 5.1 Architecture Overview

```
┌────────────────────────────────────────────────────────────────────┐
│                        TEST HARNESS                                 │
│                                                                     │
│  ┌─────────────────┐         ┌─────────────────────────────────┐  │
│  │                 │         │                                  │  │
│  │  SCADE Display  │◄───────►│  Interface Adapter               │  │
│  │  MainPanel.sgfx │  I/O    │  (Signal routing & conversion)   │  │
│  │                 │         │                                  │  │
│  └─────────────────┘         └──────────────┬───────────────────┘  │
│                                              │                      │
│                                              ▼                      │
│                              ┌─────────────────────────────────┐  │
│                              │                                  │  │
│                              │  SCADE One Model                 │  │
│                              │  AutopilotModeManager            │  │
│                              │                                  │  │
│                              └─────────────────────────────────┘  │
│                                                                     │
└────────────────────────────────────────────────────────────────────┘
```

### 5.2 Harness Node Interface

```swan
-- TestHarness.swan
-- version swan: 2027.0 graph: 2.1

use APMR;

-- Test harness connecting Display to Model
node TestHarness (
    -- From SCADE Display (button outputs)
    btn_lnav: bool;
    btn_hdg: bool;
    btn_roll: bool;
    btn_disengage: bool;
    btn_reset: bool;
    toggle_gps: bool;
    toggle_heading: bool;
    toggle_attitude: bool;
)
returns (
    -- To SCADE Display (status inputs)
    active_mode_idx: int8;
    stack_depth: int8;
    stack_level_1: int8;
    stack_level_2: int8;
    stack_level_3: int8;
    stack_level_4: int8;
    mode_failed: bool;
    at_manual: bool;
    lnav_available: bool;
    hdg_available: bool;
    roll_available: bool;
    gps_valid: bool;
    heading_valid: bool;
    attitude_valid: bool;
)
{
    -- Sensor validity state (toggled by display buttons)
    var gps_state: bool = true -> if toggle_gps then not (pre gps_state) else pre gps_state;
    var hdg_state: bool = true -> if toggle_heading then not (pre hdg_state) else pre hdg_state;
    var att_state: bool = true -> if toggle_attitude then not (pre att_state) else pre att_state;
    
    -- Convert button presses to command enum
    let command: APMR::ModeCommand = 
        if btn_lnav then APMR::CMD_ENGAGE_LNAV
        elsif btn_hdg then APMR::CMD_ENGAGE_HDG
        elsif btn_roll then APMR::CMD_ENGAGE_ROLL
        elsif btn_disengage then APMR::CMD_DISENGAGE
        elsif btn_reset then APMR::CMD_RESET
        else APMR::CMD_NONE;
    
    -- Build sensor status
    let sensors: APMR::SensorStatus = {
        gps_valid = gps_state,
        heading_valid = hdg_state,
        attitude_valid = att_state
    };
    
    -- Call the model
    let model_status: APMR::ModeStatus = 
        APMR::AutopilotModeManager(command, sensors, btn_reset);
    
    -- Convert outputs for display
    active_mode_idx = APMR::mode_to_index(model_status.active_mode) as int8;
    stack_depth = model_status.stack_depth as int8;
    stack_level_1 = APMR::mode_to_index(model_status.stack_modes[0]) as int8;
    stack_level_2 = APMR::mode_to_index(model_status.stack_modes[1]) as int8;
    stack_level_3 = APMR::mode_to_index(model_status.stack_modes[2]) as int8;
    stack_level_4 = APMR::mode_to_index(model_status.stack_modes[3]) as int8;
    mode_failed = model_status.mode_failed;
    at_manual = model_status.at_manual;
    lnav_available = model_status.lnav_available;
    hdg_available = model_status.hdg_available;
    roll_available = model_status.roll_available;
    gps_valid = gps_state;
    heading_valid = hdg_state;
    attitude_valid = att_state;
}
```

### 5.3 Test Scenarios

#### 5.3.1 Scenario: Normal Mode Engagement

```
Test: Normal ascending mode engagement
Steps:
  1. Initial state: Stack = [MANUAL], Active = MANUAL
  2. Press ROLL → Stack = [MANUAL, ROLL_HOLD], Active = ROLL_HOLD
  3. Press HDG  → Stack = [MANUAL, ROLL_HOLD, HDG_SEL], Active = HDG_SEL
  4. Press LNAV → Stack = [MANUAL, ROLL_HOLD, HDG_SEL, LNAV], Active = LNAV
Expected:
  - Each mode becomes active
  - Stack depth increases 1→2→3→4
  - No warnings
```

#### 5.3.2 Scenario: Mode Failure Reversion

```
Test: GPS failure causes LNAV reversion
Precondition: Stack = [MANUAL, HDG_SEL, LNAV], Active = LNAV
Steps:
  1. Toggle GPS invalid
Expected:
  2. Active mode changes to HDG_SEL
  3. Stack = [MANUAL, HDG_SEL]
  4. MODE FAIL annunciation shows (amber)
  5. LNAV button becomes unavailable (grayed)
```

#### 5.3.3 Scenario: Cascading Failure

```
Test: Multiple sensor failures cause cascade to MANUAL
Precondition: Stack = [MANUAL, ROLL_HOLD, HDG_SEL, LNAV]
Steps:
  1. Toggle GPS invalid → Reverts to HDG_SEL
  2. Toggle Heading invalid → Reverts to ROLL_HOLD  
  3. Toggle Attitude invalid → Reverts to MANUAL
Expected:
  - Stack progressively empties
  - AT MANUAL warning shows when only MANUAL remains
  - All mode buttons unavailable except current
```

#### 5.3.4 Scenario: Manual Disengage

```
Test: Pilot manually disengages modes
Precondition: Stack = [MANUAL, ROLL_HOLD, HDG_SEL]
Steps:
  1. Press DISENGAGE → Active = ROLL_HOLD
  2. Press DISENGAGE → Active = MANUAL
  3. Press DISENGAGE → No change (can't pop MANUAL)
Expected:
  - Stack pops correctly
  - MANUAL is never removed
  - AT MANUAL shows when at base level
```

#### 5.3.5 Scenario: Reset

```
Test: Reset clears stack to initial state
Precondition: Stack = [MANUAL, ROLL_HOLD, HDG_SEL, LNAV]
Steps:
  1. Press RESET
Expected:
  - Stack = [MANUAL]
  - Active = MANUAL
  - AT MANUAL warning shows
  - All sensors remain as they were
```

### 5.4 Test File (.swant)

```swan
-- APMR-Test.swant
-- version swan: 2027.0 graph: 2.1

use APMR;

-- Test: Normal engagement sequence
test normal_engagement
  for APMR::AutopilotModeManager
{
    -- All sensors valid
    let sensors: APMR::SensorStatus = {
        gps_valid = true,
        heading_valid = true, 
        attitude_valid = true
    };
    
    -- Cycle 1: Initial state
    emit command = APMR::CMD_NONE;
    emit sensors = sensors;
    emit reset = false;
    step;
    check status.active_mode = APMR::MANUAL;
    check status.stack_depth = 1;
    
    -- Cycle 2: Engage ROLL_HOLD
    emit command = APMR::CMD_ENGAGE_ROLL;
    step;
    check status.active_mode = APMR::ROLL_HOLD;
    check status.stack_depth = 2;
    
    -- Cycle 3: Engage HDG_SEL
    emit command = APMR::CMD_ENGAGE_HDG;
    step;
    check status.active_mode = APMR::HDG_SEL;
    check status.stack_depth = 3;
    
    -- Cycle 4: Engage LNAV
    emit command = APMR::CMD_ENGAGE_LNAV;
    step;
    check status.active_mode = APMR::LNAV;
    check status.stack_depth = 4;
}

-- Test: GPS failure causes reversion
test gps_failure_reversion
  for APMR::AutopilotModeManager
{
    -- Setup: Engage up to LNAV
    let sensors_ok: APMR::SensorStatus = {
        gps_valid = true,
        heading_valid = true,
        attitude_valid = true
    };
    
    emit command = APMR::CMD_ENGAGE_ROLL; emit sensors = sensors_ok; emit reset = false; step;
    emit command = APMR::CMD_ENGAGE_HDG; step;
    emit command = APMR::CMD_ENGAGE_LNAV; step;
    check status.active_mode = APMR::LNAV;
    
    -- Now fail GPS
    let sensors_no_gps: APMR::SensorStatus = {
        gps_valid = false,
        heading_valid = true,
        attitude_valid = true
    };
    
    emit command = APMR::CMD_NONE;
    emit sensors = sensors_no_gps;
    step;
    
    -- Should revert to HDG_SEL
    check status.active_mode = APMR::HDG_SEL;
    check status.mode_failed = true;
    check status.lnav_available = false;
}

-- Test: Cascade to MANUAL
test cascade_failure
  for APMR::AutopilotModeManager
{
    -- Setup at LNAV
    let all_ok: APMR::SensorStatus = { gps_valid=true, heading_valid=true, attitude_valid=true };
    emit command = APMR::CMD_ENGAGE_ROLL; emit sensors = all_ok; emit reset = false; step;
    emit command = APMR::CMD_ENGAGE_HDG; step;
    emit command = APMR::CMD_ENGAGE_LNAV; step;
    
    -- Fail GPS
    emit command = APMR::CMD_NONE;
    emit sensors = { gps_valid=false, heading_valid=true, attitude_valid=true };
    step;
    check status.active_mode = APMR::HDG_SEL;
    
    -- Fail heading
    emit sensors = { gps_valid=false, heading_valid=false, attitude_valid=true };
    step;
    check status.active_mode = APMR::ROLL_HOLD;
    
    -- Fail attitude
    emit sensors = { gps_valid=false, heading_valid=false, attitude_valid=false };
    step;
    check status.active_mode = APMR::MANUAL;
    check status.at_manual = true;
}
```

---

## 6. Implementation Checklist

### 6.1 SCADE One Model

- [ ] Create project `AutopilotModeReversion.sproj`
- [ ] Link existing stack library as dependency
- [ ] Create `APMR-ModeValue.swani` (Value interface)
- [ ] Create `APMR.swani` (package interface)
- [ ] Implement `APMR.swan` (node logic)
- [ ] Create test file `APMR-Test.swant`
- [ ] Run tests and verify all pass

### 6.2 SCADE Display Panel

- [ ] Create project `AutopilotModeReversion_Display.etp`
- [ ] Define color palette
- [ ] Define font resources
- [ ] Create `ModeButton.ogfx` component
- [ ] Create `StackLevel.ogfx` component
- [ ] Create `SensorIndicator.ogfx` component
- [ ] Create `Annunciator.ogfx` component
- [ ] Create `MainPanel.sgfx` assembling all components
- [ ] Add data plugs for all I/O
- [ ] Test rendering with static values

### 6.3 Test Harness Integration

- [ ] Create `TestHarness.swan` node
- [ ] Configure SCADE One code generation
- [ ] Configure SCADE Display code generation
- [ ] Create integration wrapper (C or Simulator)
- [ ] Run interactive simulation
- [ ] Execute all test scenarios
- [ ] Document results

---

## 7. Extensions and Future Work

### 7.1 Vertical Mode Stack

The same pattern applies to vertical autopilot modes:
- **VNAV** (Vertical Navigation)
- **FLCH** (Flight Level Change)
- **VS** (Vertical Speed)
- **ALT HOLD** (Altitude Hold)
- **MANUAL PITCH**

A second stack instance would manage vertical modes independently.

### 7.2 Armed Mode Logic

Real autopilot systems have "armed" modes that engage automatically when conditions are met. This could be added as:
- Armed mode variable alongside the stack
- Automatic push when arm conditions satisfied
- Annunciation of armed mode on display

### 7.3 Mode Interlocks

Some modes cannot coexist. For example, engaging LNAV might require disengaging a conflicting LOC (Localizer) mode. Interlock logic would:
- Pop conflicting modes before pushing new mode
- Prevent engagement if incompatible mode active

### 7.4 Flight Phase Awareness

Mode availability often depends on flight phase:
- Takeoff: Limited modes available
- Cruise: All modes available
- Approach: Special approach modes
- Go-around: Automatic mode changes

---

## 8. References

- **DO-178C**: Software Considerations in Airborne Systems and Equipment Certification
- **DO-331**: Model-Based Development and Verification Supplement to DO-178C
- **ARP4754A**: Guidelines for Development of Civil Aircraft and Systems
- **Boeing 787 FCS Architecture**: Mode management and reversion patterns
- **Airbus A350 FMGS**: Flight management and guidance system design

---

*End of Specification Document*

## A Model-Centric Flight Management System Architecture

This model is a companion to the *Swan in practice* article series, starting with
[A Model-Centric Flight Management System Architecture](https://innovation.ansys.com/public/articles/topic/a-model-centric-flight-management-system-architecture-expu/).

It implements a simplified Flight Management System (FMS) User Application in Swan:

- an ARINC 424-like navigation database decoder,
- an airport and runway database,
- an ARINC 661 runtime protocol encoder and decoder,
- the User Application logic driving an ARINC 661 Cockpit Display System,
- UDP and file I/O through imported C operators, with typed error reporting.

> [!WARNING]
> This is an educational example. It is not a certified FMS, and the navigation data
> must not be used for real-world navigation.

## Requirements

- Ansys Scade One 2027 R1
- Ansys SCADE Solutions for ARINC 661 (any recent release), to build the Definition File
  and run the ARINC 661 server
- Windows (the transport library relies on WinSock2)

## Content

The Swan model is organized as small, single-responsibility projects under
`scade-one/`:

| Folder | Content |
|---|---|
| `scade-one/FMS_App` | Top-level application: wires the database loader, the User Application, the ARINC 661 codec and the transport; exposes an overall `status` output. Simulation root; test harnesses `TestApp::test_app` and the `Test_DB` database tests. |
| `scade-one/UA` | User Application logic (ICAO entry, airport name search, runway selection, display commands) and display helpers (`ID`, `Color`, `ToString`). |
| `scade-one/Codec` | `CdsChannel`: framing/deframing between the application Link and the raw channel. |
| `scade-one/A661` | ARINC 661 runtime protocol: encoding and decoding, with tests. |
| `scade-one/A661Interface` | ARINC 661 parameter/event types shared by the protocol and the application. |
| `scade-one/FMS` | Airport and runway database (dictionaries with an O(1) runway counter) and incremental airport name search (`AirportSearch`). |
| `scade-one/A424` | ARINC 424-like record decoder. |
| `scade-one/File` | File reading as a state machine (open/seek/read), imported C operators. |
| `scade-one/Transport` | UDP sockets (imported operators, WinSock2), with a loopback test. |
| `scade-one/Itfs` | Shared contract types (`Channel`, `Link`, `IP`, `FileIf`). |
| `scade-one/Strings` | Fixed-size string library. |
| `scade-one/start_scade_one.bat` | Starts Scade One with `FMS_DATA_DIR` set to the `data` folder. |
| `scade-a661` | ARINC 661 User Application Definition File sources and scripts. |
| `data` | Navigation database `f-424` (and the small `f-212` test fixture) and the script that generates `f-424`. |

Project dependencies:

```
FMS_App ──> UA ───────> A661 ──> A661Interface ──> Strings
        ──> Codec ────> A661
        ──> FMS ──────> A424 ──> Strings
        ──> Transport ─> Itfs ──> A661Interface
        ──> File ─────> Itfs
        ──> Itfs
```

(`Itfs` holds the shared `Channel` / `Link` / `IP` / `FileIf` contract types; most
projects depend on it.)

## How it fits together

The top-level `App` operator takes the navigation-database file id and the local/
remote UDP endpoints as inputs, and returns an `app_status`:

```
node App (file_id; client; server) returns (status)
```

- `File` reads the database in `BUFFER_SZ` chunks; `FMS`/`A424` accumulate it into the
  airport/runway dictionaries.
- `UA` drives the ARINC 661 display; `Codec` frames its commands; `Transport` sends
  them over UDP to the ARINC 661 server and receives crew events back.
- Errors are reported, not swallowed: a failed file open/seek or a failed socket bind
  is surfaced as `FileError{...}` / `LinkError{...}` on `App.status` (otherwise
  `Running`), so a dead channel is distinguishable from an idle one.

## Instructions

1. Build the ARINC 661 Definition File (DF).
   - Run `.\scade-a661\build_df.bat [ANSYS_INSTALL_DIR]`
     (default: `%ProgramFiles%\ANSYS Inc\v261`).
   - This generates `.\scade-a661\DF\UA_1.bin`.

2. Start the ARINC 661 server.
   - Run `.\scade-a661\start_a661_server.bat [ANSYS_INSTALL_DIR]`.
   - The server window opens and listens for the User Application on UDP port 1231.

3. Start Scade One with `FMS_DATA_DIR` set.
   - The model reads the navigation database `data\f-424` from the folder given by the
     environment variable `FMS_DATA_DIR`. It must be an absolute path, and it must be
     defined **before** Scade One starts: the simulator runs from a temporary folder,
     and inherits its environment from Scade One.
   - Easiest: run `.\scade-one\start_scade_one.bat [SCADE_ONE_INSTALL_DIR]`
     (default: `%ProgramFiles%\ANSYS Inc\v271\Scade One`). It sets `FMS_DATA_DIR` to
     this example's `data` folder and opens `FMS_App.sproj` in Scade One.
   - Alternatively, define the variable permanently, then close and restart Scade One:

     ```bat
     setx FMS_DATA_DIR "C:\path\to\2026-07-02-model-centric-fms\data"
     ```

     Note that `set FMS_DATA_DIR=...` only applies to the current console: it has no
     effect on a Scade One instance started from the Start menu.

4. In **Scade One**, open project `.\scade-one\FMS_App\FMS_App.sproj` (already open if
   you used `start_scade_one.bat`).
   - Run job `RunWithServer`.
   - **Expect about 1-2 minutes before anything happens on the display.** Scade One
     first generates the code and compiles the simulator; during that time the User
     Application is not running yet, and the server display stays static.
     You can follow the progress in the job output in Scade One.
   - The model then connects to the ARINC 661 server and loads the navigation
     database. The status bar at the bottom of the display shows:
     - a **progress bar** behind the `APs` / `RWs` counts, filling up while the
       database is read (red and full if the database could not be loaded);
     - a **spinner** on the left, which turns as long as the User Application is
       alive. It does one turn per request of the User Application, which renews the
       request each time the server reports the end of a turn; if the application
       stops, the spinner freezes within a second.
     Enter an ICAO airport code (for example `LFBO`) in the display, and select a runway.
   - Or search an airport by name: type part of its name (for example `TOUL`) in the
     **Name search** field at the bottom. The number of matching airports and a list
     of the first four (ICAO code and name) update as you type. Press **Enter** to
     leave the field (the server blocks the rest of the display while a field is
     being edited), then click a line of the list: its ICAO code is entered as if
     you had typed it.

### Troubleshooting

- The display stays empty after the simulator has started, or no airport is found:
  the navigation database was probably not loaded. Check that `FMS_DATA_DIR` was set
  before Scade One was started (see step 3). The simulator reports a file error on
  `App.status` (and the file reader returns a `Failed{...}` status) instead of a
  silently empty database.

- Nothing is received from the server / the display never updates even though the
  server is running: another process may be holding the local UDP port. A failed
  socket bind is surfaced as a `LinkError{BindError}` on `App.status`.

### Tests

Each project ships its own test job (Swan test harnesses):

- `A661` — `AutoTests-Protocol`: ARINC 661 encoding/decoding tests.
- `FMS_App` — `AutoTests-DB`: database loading, including a multi-chunk `f-424` load
  that seeks near end-of-file and resyncs on a record boundary.
- `Transport` — `AutoTests-Transport`: a UDP loopback round-trip.
- `FMS` — `AutoTests-FMS`: airport dictionary and airport name search (functional,
  incremental and timing scenarios).
- `A424`, `File`, `Strings`, `UA`, `Codec` each have an `AutoTests-*` job.

The database tests read `data/f-212` (a tiny fixture) and `data/f-424`, so set
`FMS_DATA_DIR` (see step 3) before running them.

## Navigation data

`data/f-424` is generated by `data/generate_f424.py` from the
[OurAirports](https://ourairports.com/data/) open data, which is released into the
public domain. The committed file is kept so that results are reproducible; run the
script to regenerate it from the latest data:

```bat
cd data
python generate_f424.py
```

The output is a simplified, ARINC 424-like fixed-width text file, not a certified
ARINC 424 database. `data/f-212` is a small hand-sized subset used by the database
tests.

#!/usr/bin/env python3
"""
SCADE Display Code Generation for SCADE One Co-simulation

Generates C code from the SCADE Display project that integrates with
the SCADE One Swan model (AutopilotModeManager).

Usage:
    python generate_code.py                    # "Scade One Co-simulation" -> ../../AutopilotPanel_ScadeOneCosimulation
    python generate_code.py --config Code     # Uses "Code" config
    python generate_code.py --outdir DIR      # Override output directory
    python generate_code.py --list            # List available configurations

Runs:  ScadeDisplayConsole.exe batch generate <project.etp> -conf <conf> -source AutopilotPanel [-outdir <dir>]
    
Available configurations:
    - "Scade One Co-simulation" (default) - For integration with SCADE One
    - "Code"                              - Standalone C code
    - "Windows"                           - Windows executable
    - "Simulation"                        - Simulation build
"""

import os
import sys
import subprocess
import json
from pathlib import Path

# SCADE Display installation
SCADE_DISPLAY_HOME = Path(r"C:\Program Files\ANSYS Inc\v271\SCADE Display\SCADE Display")
CONSOLE_EXE = SCADE_DISPLAY_HOME / "bin" / "ScadeDisplayConsole.exe"

# Project paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
PROJECT_FILE = PROJECT_DIR / "AutopilotModeReversion.etp"
SOURCE_MODEL = "AutopilotPanel.sgfx"
OUTPUT_DIR = SCRIPT_DIR / "out"
CONFIG_FILE = SCRIPT_DIR / "config.json"

# SCADE One integration paths
SCADE_ONE_DIR = PROJECT_DIR.parent / "ScadeOne"
SCADE_ONE_CODE = SCADE_ONE_DIR / "jobs" / "codegen_test" / "out" / "code"

# Available configurations
CONFIGURATIONS = [
    "Scade One Co-simulation",  # Default - for SCADE One integration
    "Code",                      # Standalone C code
    "Windows",                   # Windows executable
    "Simulation",                # Simulation build
    "Co-simulation",             # Legacy SCADE Suite co-simulation
]

DEFAULT_CONFIG = "Scade One Co-simulation"


def load_config():
    """Load the configuration file."""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {}


def list_configurations():
    """List available build configurations."""
    print("Available build configurations:")
    print("=" * 50)
    for cfg in CONFIGURATIONS:
        marker = " (default)" if cfg == DEFAULT_CONFIG else ""
        print(f"  - {cfg}{marker}")
    print()
    print("Usage: python generate_code.py --config \"<configuration>\"")


def generate_code(configuration: str = DEFAULT_CONFIG, outdir=None):
    """
    Generate C code from the SCADE Display project.
    
    Args:
        configuration: The build configuration to use
        outdir: Optional output directory (default: configuration setting)
    """
    print("=" * 60)
    print("SCADE Display Code Generation")
    print("=" * 60)
    print(f"Project:       {PROJECT_FILE}")
    print(f"Configuration: {configuration}")
    print(f"Source:        {SOURCE_MODEL}")
    print(f"Output:        {outdir or '(configuration default)'}")
    print("=" * 60)
    
    # Verify paths
    if not CONSOLE_EXE.exists():
        print(f"ERROR: ScadeDisplayConsole not found at {CONSOLE_EXE}")
        sys.exit(1)
    
    if not PROJECT_FILE.exists():
        print(f"ERROR: Project file not found at {PROJECT_FILE}")
        sys.exit(1)
    
    if outdir is not None:
        Path(outdir).mkdir(parents=True, exist_ok=True)
    
    # Build command (documented syntax):
    #   ScadeDisplayConsole.exe batch generate <project.etp> [-conf <conf>]
    #       [-source <model>] [-outdir <dir>] [-prefix <prefix>]
    # -outdir is omitted when None so the configuration's own output
    # pattern is used (for co-simulation: <project>/AutopilotPanel_ScadeOneCosimulation).
    cmd = [
        str(CONSOLE_EXE),
        "batch", "generate", str(PROJECT_FILE),
        "-conf", configuration,
        "-source", SOURCE_MODEL,
    ]
    if outdir is not None:
        cmd += ["-outdir", str(outdir)]
    
    print(f"\nRunning: {' '.join(cmd)}\n")
    
    # Set environment
    env = os.environ.copy()
    env["SCADEDISPLAY_HOME"] = str(SCADE_DISPLAY_HOME)
    
    # Run code generation
    try:
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.stdout:
            print("STDOUT:")
            print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        if result.returncode == 0:
            print("\n" + "=" * 60)
            print("SUCCESS: Code generation completed!")
            print("=" * 60)
            print(f"Output files: {outdir or '(configuration default output directory)'}")
            
            if configuration == "Scade One Co-simulation":
                print()
                print("SCADE One Integration:")
                print(f"  Swan project:    {SCADE_ONE_DIR / 'AutopilotModeReversion.sproj'}")
                print(f"  Root operator:   TestHarness::TestHarness")
            
            print("=" * 60)
        else:
            print(f"\nERROR: Code generation failed with return code: {result.returncode}")
            sys.exit(result.returncode)
            
    except subprocess.TimeoutExpired:
        print("ERROR: Code generation timed out after 5 minutes")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


def main():
    """Main entry point."""
    import argparse
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", nargs="?", default=None,
                        help="Configuration name (positional form)")
    parser.add_argument("--config", dest="config_opt", default=None,
                        help=f"Configuration name (default: {DEFAULT_CONFIG})")
    parser.add_argument("--outdir", default=None,
                        help="Output directory (default: configuration setting)")
    parser.add_argument("--list", action="store_true",
                        help="List available configurations")
    args = parser.parse_args()

    if args.list:
        list_configurations()
        sys.exit(0)

    config = args.config_opt or args.config or DEFAULT_CONFIG
    generate_code(config, args.outdir)


if __name__ == "__main__":
    main()

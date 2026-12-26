"""Install this user's LaunchAgent after a successful interactive test on macOS."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import plistlib
import subprocess
import sys

from .service import atomic

LABEL = "local.livingart.reservoir"


def definition(home):
    return {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, "-m", "frame", "tick", "--home", str(home)],
        "WorkingDirectory": str(Path(__file__).resolve().parent.parent),
        "RunAtLoad": True,
        "StartInterval": 300,
        "ProcessType": "Background",
        "Nice": 10,
        "EnvironmentVariables": {"PATH": "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                                 "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "2"},
        "StandardOutPath": "/dev/null", "StandardErrorPath": "/dev/null",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["install", "remove"])
    parser.add_argument("--home", type=Path, default=Path.home()/".local/share/living-art")
    args = parser.parse_args()
    home = args.home.expanduser().resolve()
    directory = Path.home()/"Library/LaunchAgents"
    file = directory / (LABEL + ".plist")
    domain = "gui/" + str(os.getuid())
    target = domain + "/" + LABEL
    if sys.platform != "darwin":
        parser.error("launchd requires macOS")
    if file.exists() and plistlib.loads(file.read_bytes()) != definition(home):
        parser.error("A different instance owns that service name")
    loaded = subprocess.run(["launchctl", "print", target], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL).returncode == 0
    if loaded and not file.exists():
        parser.error("Unknown launch job already loaded")
    if args.command == "remove":
        if loaded:
            subprocess.run(["launchctl", "bootout", target], check=True)
        file.unlink(missing_ok=True)
        return
    if not (home/"config.json").is_file() or not (home/"print.json").is_file():
        parser.error("First run an interactive tick with the TV in Art Mode")
    directory.mkdir(parents=True, exist_ok=True)
    if not loaded:
        atomic(file, plistlib.dumps(definition(home)))
        subprocess.run(["launchctl", "bootstrap", domain, str(file)], check=True)
    print("Installed", LABEL)


if __name__ == "__main__":
    main()

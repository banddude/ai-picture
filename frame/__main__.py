"""Command line entry point, also used by launchd."""
from argparse import ArgumentParser
import os
from pathlib import Path
import sys

from .service import execute

os.umask(0o077)
parser = ArgumentParser()
parser.add_argument("command", choices=["tick", "refresh", "status", "resume", "pause", "restore",
                                        "camera-on", "camera-off"])
parser.add_argument("--home", type=Path, default=Path.home()/".local/share/living-art")
options = parser.parse_args()
location = options.home.expanduser().resolve()
if not (location/"config.json").is_file():
    parser.error("Missing private config.json at --home")
result = execute(location, options.command)
print(result)
sys.exit(int("error:" in result))

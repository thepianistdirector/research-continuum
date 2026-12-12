"""Run a finite, local investigation or verify a finished one."""
import argparse
import json
import sqlite3
import sys

from . import experiment_plan, inspect, resume, start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "start", "resume", "inspect"):
        cmd = commands.add_parser(name)
        if name != "plan":
            cmd.add_argument("directory")
        if name in ("plan", "start"):
            cmd.add_argument("--fixture", choices=("rosenbrock", "sphere"), default="rosenbrock")
        if name == "start":
            cmd.add_argument("--allow", type=int, required=True, help="Ceiling for search evaluations including retries")
            cmd.add_argument("--pause", action="store_true", help="Stop after two trials")
    options = vars(parser.parse_args())
    action = options.pop("command")
    try:
        result = {"plan": experiment_plan, "start": start, "resume": resume, "inspect": inspect}[action](**options)
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        return 0
    except (ValueError, OSError, RuntimeError, sqlite3.Error) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

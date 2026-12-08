"""EchoPath command line: `uv run echopath <command>`."""

import argparse
import json
from pathlib import Path


def _openapi(output: Path) -> None:
    from echopath.main import app

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
    print(f"OpenAPI schema written to {output}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="echopath")
    commands = parser.add_subparsers(dest="command", required=True)

    openapi = commands.add_parser("openapi", help="Write the OpenAPI schema to a file")
    openapi.add_argument("--output", type=Path, default=Path("openapi.json"))

    args = parser.parse_args()
    if args.command == "openapi":
        _openapi(args.output)


if __name__ == "__main__":
    main()

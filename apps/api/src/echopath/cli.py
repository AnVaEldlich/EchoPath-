"""EchoPath command line: `uv run echopath <command>`."""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from echopath.modules.curriculum.content_schema import Curriculum


def _openapi(output: Path) -> None:
    from echopath.main import app

    output.parent.mkdir(parents=True, exist_ok=True)
    # Always LF, so the file generated on Windows matches the one CI generates on Linux.
    output.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"OpenAPI schema written to {output}")


def _load(content_dir: Path | None) -> "Curriculum":
    from echopath.core.config import get_settings
    from echopath.modules.curriculum.loader import ContentError, load_curriculum

    root = content_dir or get_settings().content_dir
    try:
        return load_curriculum(root)
    except ContentError as exc:
        print(f"Content in {root} has {len(exc.problems)} problem(s):", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        sys.exit(1)


async def _sync(content_dir: Path | None) -> None:
    from echopath.core.db import SessionFactory, engine
    from echopath.modules.curriculum.service import CurriculumService

    curriculum = _load(content_dir)
    try:
        async with SessionFactory() as session:
            report = await CurriculumService(session).sync(curriculum)
    finally:
        await engine.dispose()
    print(report.render())


def _content(action: str, content_dir: Path | None) -> None:
    from echopath.modules.curriculum.stats import content_stats, render_stats

    if action == "validate":
        curriculum = _load(content_dir)
        print(
            f"Content OK: {len(curriculum.stages)} stages, {len(curriculum.lessons())} lessons, "
            f"{len(curriculum.placements)} placement test(s)."
        )
    elif action == "stats":
        print(render_stats(content_stats(_load(content_dir))))
    elif action == "difficulty":
        from echopath.modules.curriculum.difficulty import difficulty_report, render_difficulty

        rows = difficulty_report(_load(content_dir))
        print(render_difficulty(rows))
        if any(row.warnings for row in rows):
            sys.exit(1)
    else:
        asyncio.run(_sync(content_dir))


async def _set_role(email: str, role: str) -> None:
    from echopath.core.db import SessionFactory, engine
    from echopath.modules.identity.models import UserRole
    from echopath.modules.identity.service import set_user_role

    try:
        async with SessionFactory() as session:
            found = await set_user_role(session, email, UserRole(role))
    finally:
        await engine.dispose()
    if not found:
        print(f"No account uses {email}.", file=sys.stderr)
        sys.exit(1)
    print(f"{email} is now {role}. It applies on the next request.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="echopath")
    commands = parser.add_subparsers(dest="command", required=True)

    openapi = commands.add_parser("openapi", help="Write the OpenAPI schema to a file")
    openapi.add_argument("--output", type=Path, default=Path("openapi.json"))

    content = commands.add_parser("content", help="Validate, load or measure content/")
    content.add_argument(
        "action",
        choices=["validate", "sync", "stats", "difficulty"],
        help="validate: check the YAML; sync: load it into the database; stats: compare it "
        "with the plan in docs/sizing.md; difficulty: check that difficulty grows by stage "
        "(exit 1 on warnings)",
    )
    content.add_argument("--dir", type=Path, default=None, help="Defaults to CONTENT_DIR")

    users = commands.add_parser("users", help="Manage accounts")
    user_commands = users.add_subparsers(dest="action", required=True)
    set_role = user_commands.add_parser(
        "set-role", help="admin: every stage and lesson open (ADR 0015); learner: the normal path"
    )
    set_role.add_argument("email")
    set_role.add_argument("role", choices=["admin", "learner"])

    args = parser.parse_args()
    if args.command == "openapi":
        _openapi(args.output)
    elif args.command == "users":
        asyncio.run(_set_role(args.email, args.role))
    else:
        _content(args.action, args.dir)


if __name__ == "__main__":
    main()

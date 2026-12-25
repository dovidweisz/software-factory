"""Stage a reviewed copy of the factory in a target Git checkout."""

import argparse
from pathlib import Path
import subprocess
import sys


SOURCE = Path(__file__).resolve().parents[1]
FACTORY_FILES = (
    "factory/constitution.md",
    "factory/owner.md",
    "factory/catalog.md",
    "factory/workflow.md",
    "factory/onboarding.md",
    "factory/templates/project.md",
    "factory/templates/decision.md",
    "factory/templates/exception.md",
    "scripts/verify.py",
)
STARTER = (
    "# Repository guidance\n\n"
    "For factory tasks, read `factory/constitution.md`, `factory/owner.md`, "
    "`factory/workflow.md`, and `.factory/project.md`. Use `factory/catalog.md` "
    "to select relevant roles and skills.\n"
)


def check_path(root, path):
    """Reject symlinks in the scope of the operation, including dangling ones."""
    current = root
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"Symbolic link in bootstrap path: {current}")


def git_root(path):
    result = subprocess.run(
        ["git", "-C", path, "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if result.returncode or Path(result.stdout.strip()).resolve() != path:
        raise ValueError("Use the root of a target Git checkout.")


def bootstrap(target, apply):
    target = target.resolve(strict=True)
    if target.is_relative_to(SOURCE) or SOURCE.is_relative_to(target):
        raise ValueError("Use a separate target checkout.")
    git_root(target)

    source_paths = [Path(path) for path in FACTORY_FILES]
    for glob in (".codex/agents/*.toml", ".agents/skills/factory-*/SKILL.md"):
        matches = sorted(path.relative_to(SOURCE) for path in SOURCE.glob(glob))
        if not matches:
            raise ValueError(f"Factory checkout has no files matching {glob}")
        source_paths.extend(matches)

    files = {}
    for path in source_paths:
        check_path(SOURCE, path)
        files[path] = (SOURCE / path).read_bytes()
    project = Path(".factory/project.md")
    guidance = Path("AGENTS.md")
    files[project] = files[Path("factory/templates/project.md")]
    files[guidance] = STARTER.encode()

    planned = {}
    for path, content in files.items():
        check_path(target, path)
        destination = target / path
        for parent in destination.parents:
            if parent == target:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"Bootstrap parent is not a directory: {parent}")
        if destination.exists():
            if not destination.is_file():
                raise ValueError(f"Bootstrap destination is not a file: {path}")
            if path in (guidance, project):
                print(f"Preserve {path}")
            elif destination.read_bytes() != content:
                raise ValueError(f"Different file exists: {path}. Review and reconcile it first.")
        else:
            planned[path] = content

    for path, content in planned.items():
        if apply:
            destination = target / path
            check_path(target, path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as output:
                output.write(content)
        print(f"{'Created' if apply else 'Would create'} {path}")

    if (target / guidance).exists():
        print(f"Review the factory handoff in {guidance}: {STARTER.splitlines()[-1]}")
    if not planned:
        print("No files to create.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Root of a separate, authorized Git checkout")
    parser.add_argument("--apply", action="store_true", help="Create files after conflict checks")
    args = parser.parse_args()
    try:
        bootstrap(args.target, args.apply)
    except (OSError, ValueError) as error:
        print(f"Bootstrap blocked: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

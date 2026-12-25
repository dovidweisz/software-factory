#!/usr/bin/env python3
"""Coordinate tasks across sessions and linked worktrees of a Git repository."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import time


STALE_SECONDS = 24 * 60 * 60
AREA = re.compile(r"[a-z0-9][a-z0-9_-]*(?:/[a-z0-9][a-z0-9_-]*)+")
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*")


def git(repo, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(repo), *args],
        text=True, stderr=subprocess.PIPE,
    ).strip()


def ancestor(repo, first, second):
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repo), "merge-base", "--is-ancestor", first, second],
        capture_output=True, text=True, check=False,
    )
    if result.returncode not in (0, 1):
        result.check_returncode()
    return result.returncode == 0


def integration_base(repo, ref, branch):
    if not ref or not ref.startswith(("refs/heads/", "refs/remotes/")) or ref == branch:
        raise ValueError("refactor requires a dedicated branch and a distinct fully qualified --base ref")
    git(repo, "check-ref-format", ref)
    try:
        git(repo, "symbolic-ref", "--quiet", ref)
    except subprocess.CalledProcessError as error:
        if error.returncode != 1:
            raise
    else:
        raise ValueError("use the exact integration ref, without a symbolic alias")
    return git(repo, "show-ref", "--verify", "--hash", ref)


def overlap(left, right):
    return any(
        a == b or a.startswith(b + "/") or b.startswith(a + "/")
        for a in left for b in right
    )


def active(tasks, task_id, owner=None):
    task = tasks.get(task_id)
    if not task or task["status"] != "active":
        raise ValueError(f"task is not active: {task_id}")
    if owner is not None and task["owner"] != owner:
        raise ValueError(f"task belongs to another session: {task_id}")
    return task


def add_dependency(tasks, task, dependency):
    if dependency not in tasks:
        raise ValueError(f"unknown dependency: {dependency}")
    if tasks[dependency]["status"] == "abandoned":
        raise ValueError(f"dependency is abandoned: {dependency}")
    pending = [dependency]
    seen = set()
    while pending:
        candidate = pending.pop()
        if candidate == task["id"]:
            raise ValueError("dependency would create a cycle")
        if candidate not in seen:
            seen.add(candidate)
            pending.extend(tasks[candidate]["dependencies"])
    if dependency not in task["dependencies"]:
        task["dependencies"].append(dependency)


def register(args, repo, tasks):
    if not IDENTIFIER.fullmatch(args.id) or args.id in tasks:
        raise ValueError("use an unused task identifier containing letters, digits, dots, hyphens or underscores")
    if any(not AREA.fullmatch(area) for area in args.area):
        raise ValueError("use lowercase hierarchical areas such as module/payments or interface/billing")
    branch = git(repo, "symbolic-ref", "--quiet", "HEAD")
    if any(task["branch"] == branch and task["status"] == "active" for task in tasks.values()):
        raise ValueError("branch already has an active task")
    head = git(repo, "rev-parse", "HEAD")
    task = dict(id=args.id, type=args.type, owner=args.owner, branch=branch, worktree=str(repo),
                areas=sorted(set(args.area)), dependencies=[], status="active", updated_at=time.time())
    for dependency in args.depends_on:
        add_dependency(tasks, task, dependency)
    for record in tasks.values():
        if (
            record["status"] == "merged"
            and overlap(record["areas"], task["areas"])
            and not ancestor(repo, record["integrated_revision"], head)
        ):
            add_dependency(tasks, task, record["id"])
    overlapping = [
        record for record in tasks.values()
        if record["status"] == "active" and overlap(record["areas"], task["areas"])
    ]
    conflicts = [record["id"] for record in overlapping if record["type"] == "refactor"]
    if args.type == "refactor":
        if conflicts:
            raise ValueError(f"exclusive refactor claim already held by {', '.join(conflicts)}; register a dependency")
        if not args.baseline_evidence:
            raise ValueError("record passing baseline commands and results with --baseline-evidence")
        if git(repo, "status", "--porcelain", "--untracked-files=all"):
            raise ValueError("refactor registration requires a clean baseline checkout")
        base = integration_base(repo, args.base, branch)
        if head != base:
            raise ValueError("start the refactor branch at the current integration base")
        overlap_ids = {record["id"] for record in overlapping}
        if set(args.for_task) != overlap_ids:
            raise ValueError(
                "agree to pause the overlapping tasks and list all with --for-task: "
                + ", ".join(sorted(overlap_ids))
            )
        task.update(base=args.base, baseline=head, baseline_evidence=args.baseline_evidence)
        tasks[args.id] = task
        for feature_id in args.for_task:
            add_dependency(tasks, tasks[feature_id], args.id)
    else:
        if args.base or args.baseline_evidence or args.for_task:
            raise ValueError("--base, --baseline-evidence and --for-task apply only to refactors")
        missing = sorted(set(conflicts) - set(task["dependencies"]))
        if missing:
            raise ValueError(f"add --depends-on for active refactors: {', '.join(missing)}")
        tasks[args.id] = task
    return task


def readiness(repo, tasks, task):
    if git(repo, "symbolic-ref", "--quiet", "HEAD") != task["branch"]:
        raise ValueError("run ready from the task's registered branch")
    head = git(repo, "rev-parse", "HEAD")
    for dependency in task["dependencies"]:
        record = tasks[dependency]
        if record["status"] == "merged":
            if not ancestor(repo, record["integrated_revision"], head):
                raise ValueError(f"integrate the updated base for {dependency} and rerun relevant checks")
        elif record["status"] != "completed":
            raise ValueError(f"dependency {dependency} is {record['status']}")
    return task


def complete(args, repo, tasks, task):
    readiness(repo, tasks, task)
    if task["type"] == "refactor":
        tip = git(repo, "rev-parse", "--verify", f"{task['branch']}^{{commit}}")
        base = integration_base(repo, task["base"], task["branch"])
        if tip == task["baseline"] or not ancestor(repo, task["baseline"], tip):
            raise ValueError("refactor tip must descend from and advance the recorded baseline")
        if not ancestor(repo, tip, base):
            raise ValueError("refactor tip is not reachable from the recorded integration base")
        task.update(status="merged", refactor_tip=tip, integrated_revision=base)
    else:
        task["status"] = "completed"
    task["completion_evidence"] = args.evidence


def dispatch(args, repo, tasks):
    if args.command == "list":
        return [dict(task, claim_active=task["type"] == "refactor" and task["status"] == "active")
                for task in tasks.values()]
    if args.command == "register":
        return register(args, repo, tasks)
    task = active(tasks, args.id, getattr(args, "owner", None))
    if args.command == "ready":
        return readiness(repo, tasks, task)
    if args.command == "depend":
        if args.replace:
            if args.replace not in task["dependencies"] or tasks[args.replace]["status"] != "abandoned":
                raise ValueError("--replace requires an existing abandoned dependency")
            task["dependencies"].remove(args.replace)
        add_dependency(tasks, task, args.other)
    elif args.command == "complete":
        complete(args, repo, tasks, task)
    elif args.command == "recover":
        if task["type"] != "refactor":
            raise ValueError("stale claim recovery applies only to exclusive refactor tasks")
        if task["owner"].casefold() == args.reviewer.casefold():
            raise ValueError("stale recovery requires a separate reviewer session")
        if time.time() - task["updated_at"] < STALE_SECONDS:
            raise ValueError("claim is not stale; contact the responsible session")
        task.update(status="abandoned", reason=args.reason, recovered_by=args.reviewer)
    elif args.command == "abandon":
        task.update(status="abandoned", reason=args.reason)
    task["updated_at"] = time.time()
    return task


def execute(args):
    repo = Path(git(args.repo, "rev-parse", "--show-toplevel")).resolve()
    common = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    database = common / "factory-tasks.sqlite3"
    with closing(sqlite3.connect(database, timeout=10)) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, record TEXT NOT NULL)")
        read_only = args.command in ("list", "ready")
        connection.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
        tasks = {key: json.loads(value) for key, value in
                 connection.execute("SELECT id, record FROM tasks ORDER BY id")}
        previous = {key: json.dumps(value, sort_keys=True) for key, value in tasks.items()}
        result = dispatch(args, repo, tasks)
        if not read_only:
            for key, task in tasks.items():
                value = json.dumps(task, sort_keys=True)
                if previous.get(key) != value:
                    connection.execute(
                        "INSERT INTO tasks VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET record=excluded.record",
                        (key, value),
                    )
    return result


def text(value):
    if not value.strip():
        raise argparse.ArgumentTypeError("value must not be blank")
    return value.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    create = commands.add_parser("register")
    create.add_argument("id")
    create.add_argument("--type", required=True, choices=("feature", "refactor", "fix", "chore"))
    create.add_argument("--owner", required=True, type=text)
    create.add_argument("--area", required=True, action="append")
    create.add_argument("--depends-on", action="append", default=[])
    create.add_argument("--for-task", action="append", default=[])
    create.add_argument("--base")
    create.add_argument("--baseline-evidence", type=text)
    for name in ("ready", "depend", "renew", "abandon", "complete", "recover"):
        command = commands.add_parser(name)
        command.add_argument("id")
        if name in ("depend", "renew", "abandon", "complete"):
            command.add_argument("--owner", required=True, type=text)
        if name == "depend":
            command.add_argument("other")
            command.add_argument("--replace")
        if name in ("abandon", "recover"):
            command.add_argument("--reason", required=True, type=text)
        if name == "recover":
            command.add_argument("--reviewer", required=True, type=text)
        if name == "complete":
            command.add_argument("--evidence", required=True, type=text)
    args = parser.parse_args()
    try:
        print(json.dumps(execute(args), indent=2))
    except (ValueError, OSError, sqlite3.Error, subprocess.CalledProcessError) as error:
        detail = (error.stderr or str(error)).strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
        print(json.dumps(dict(error=detail)))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

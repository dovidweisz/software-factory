#!/usr/bin/env python3
"""Check commit subjects introduced between an ancestor base and a candidate."""

import argparse
from pathlib import Path
import re
import subprocess
import sys


DEFAULT_PATTERN = r"[a-z]+(?:\([a-zA-Z0-9][a-zA-Z0-9._/-]*\))?!?: (?=[^\r\n]*[^\W_])\S(?:[^\r\n]*\S)?"


def git(repo, *args, acceptable=(0,)):
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode not in acceptable:
        raise ValueError(result.stderr.strip() or f"Git {args[0]} failed ({result.returncode})")
    return result


def resolve_commit(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").stdout.strip()


def check_commits(repo, base_ref, head_ref, pattern):
    shallow = git(repo, "rev-parse", "--is-shallow-repository").stdout.strip()
    if shallow == "true":
        raise ValueError("A complete Git history is required. Fetch the full history and retry.")
    base = resolve_commit(repo, base_ref)
    head = resolve_commit(repo, head_ref)
    ancestor = git(repo, "merge-base", "--is-ancestor", base, head, acceptable=(0, 1))
    if ancestor.returncode:
        raise ValueError("The base must be an ancestor of the candidate head.")
    if head == base:
        raise ValueError("The range has no candidate commits.")
    entries = git(
        repo, "log", "--no-show-signature", "--reverse", "--format=%H%x00%B", "-z",
        f"{base}..{head}", "--",
    ).stdout
    fields = entries.split("\0")
    count = 0
    failures = 0
    if fields[-1] or len(fields) % 2 != 1:
        raise ValueError("Unexpected Git commit log format.")
    for commit, message in zip(fields[:-1:2], fields[1:-1:2]):
        subject = message.partition("\n")[0]
        count += 1
        if not pattern.fullmatch(subject):
            failures += 1
            print(f"{commit[:12]} {subject!r}", file=sys.stderr)
    if failures:
        print(f"{failures} of {count} commit subjects failed policy.", file=sys.stderr)
        return 1
    print(f"Verified {count} commit subjects.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Git checkout (default: current directory)")
    parser.add_argument("--base", required=True, help="Trusted ancestor commit or ref")
    parser.add_argument("--head", default="HEAD", help="Candidate commit or ref (default: HEAD)")
    parser.add_argument("--pattern", default=DEFAULT_PATTERN, help="Reviewed Python regex matched against the entire subject")
    args = parser.parse_args()
    try:
        pattern = re.compile(args.pattern)
        return check_commits(args.repo, args.base, args.head, pattern)
    except (OSError, ValueError, re.error) as error:
        print(f"Commit policy blocked: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

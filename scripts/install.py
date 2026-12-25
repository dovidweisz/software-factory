#!/usr/bin/env python3
"""Manage a local factory overlay from a reviewed central Git commit."""

import argparse
import base64
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile


SOURCE = Path(__file__).resolve().parents[1]
RUNTIME = ".factory-runtime"
MANIFEST = f"{RUNTIME}/manifest.json"
EXCLUDE = "Git info/exclude"
EXCLUDE_BEGIN = b"# BEGIN software-factory managed exclusions"
EXCLUDE_END = b"# END software-factory managed exclusions"
PIN = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
ROLE = re.compile(r"\.codex/agents/([a-z][a-z0-9-]*)\.toml")
SKILL = re.compile(r"\.agents/skills/factory-[a-z0-9-]+/SKILL\.md")
TOOLS = ("scripts/verify.py", "scripts/check_commits.py", "scripts/coordinate.py")
GUIDANCE = re.compile(r"factory/(?:templates/)?[a-z][a-z0-9-]*\.md")
HANDOFF = (
    "For factory tasks, read .factory-runtime/factory/constitution.md, owner.md, "
    "workflow.md and catalog.md in that directory, and apply .factory/project.md "
    "when present. Propose changes to managed files in the central factory repository."
)


def git(directory, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(directory), *args], stderr=subprocess.PIPE)


def destination(source):
    if GUIDANCE.fullmatch(source) or source in TOOLS:
        return f"{RUNTIME}/{source}"
    role = ROLE.fullmatch(source)
    if role:
        return f".codex/agents/factory-{role[1]}.toml"
    if SKILL.fullmatch(source):
        return source
    return None


def managed_path(name):
    if name == MANIFEST or SKILL.fullmatch(name):
        return True
    if re.fullmatch(r"\.codex/agents/factory-[a-z][a-z0-9-]*\.toml", name):
        return True
    return name.startswith(f"{RUNTIME}/") and destination(name[len(RUNTIME) + 1:]) == name


def release(revision):
    if not isinstance(revision, str) or not PIN.fullmatch(revision):
        raise ValueError("use a full reviewed factory commit ID")
    actual = git(SOURCE, "rev-parse", "--verify", f"{revision}^{{commit}}").decode().strip()
    if actual != revision:
        raise ValueError("factory version must identify the commit itself")
    files = {}
    for entry in git(SOURCE, "ls-tree", "-rz", revision).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        path = name.decode("utf-8", errors="surrogateescape")
        target = destination(path)
        if not target:
            continue
        mode, kind, blob = metadata.decode().split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError(f"factory payload must be a regular file: {path}")
        content = git(SOURCE, "cat-file", "blob", blob)
        role = ROLE.fullmatch(path)
        if role:
            expected = f'name = "{role[1]}"'.encode()
            lines = content.splitlines(keepends=True)
            if not lines or lines[0].rstrip(b"\r\n") != expected:
                raise ValueError(f"unexpected factory role name: {path}")
            content = lines[0].replace(expected, f'name = "factory-{role[1]}"'.encode(), 1)
            content += b"".join(lines[1:])
        files[target] = content
    required = {destination(path) for path in (
        "factory/constitution.md", "factory/owner.md", "factory/workflow.md",
        "factory/catalog.md", "factory/onboarding.md", "factory/templates/project.md",
        "scripts/verify.py",
    )}
    if not required <= files.keys():
        raise ValueError("commit is missing the required factory payload")
    inventory = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    files[MANIFEST] = json_bytes(dict(format=1, version=revision, files=inventory))
    return files


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def safe_path(root, name):
    if not managed_path(name):
        raise ValueError(f"path outside factory ownership: {name}")
    parts = PurePosixPath(name).parts
    current = root
    for index, part in enumerate(parts):
        current /= part
        try:
            mode = current.lstat().st_mode
        except FileNotFoundError:
            continue
        expected = stat.S_ISREG if index == len(parts) - 1 else stat.S_ISDIR
        if not expected(mode):
            raise ValueError(f"conflicting file, directory, or symlink: {current}")
    return current


def operation_path(root, scratch, name):
    if name != EXCLUDE:
        return safe_path(root, name)
    info = scratch / "info"
    exclude = info / "exclude"
    for path, expected in ((info, stat.S_ISDIR), (exclude, stat.S_ISREG)):
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            continue
        if not expected(mode):
            raise ValueError(f"conflicting file, directory, or symlink: {path}")
    return exclude


def exclusion_section(files):
    if not files:
        return b""
    entries = [b"/" + name.encode("ascii") for name in sorted(files)]
    return b"\n".join([EXCLUDE_BEGIN, *entries, EXCLUDE_END, b""])


def update_exclusions(content, current, desired):
    lines = (content or b"").splitlines(keepends=True)
    begins = [index for index, line in enumerate(lines)
              if line.rstrip(b"\r\n") == EXCLUDE_BEGIN]
    ends = [index for index, line in enumerate(lines)
            if line.rstrip(b"\r\n") == EXCLUDE_END]
    if not begins and not ends:
        return exclusion_section(desired) + (content or b"") if desired else content
    if len(begins) != 1 or len(ends) != 1 or begins[0] >= ends[0]:
        raise ValueError("malformed or duplicate software-factory exclusions")
    begin, end = begins[0], ends[0] + 1
    if b"".join(lines[begin:end]) != exclusion_section(current):
        raise ValueError("software-factory exclusions differ from the installed inventory")
    return b"".join(lines[:begin]) + exclusion_section(desired) + b"".join(lines[end:])


def verify_ignored(root, files):
    if not files:
        return
    result = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "-z", "--stdin"],
        input=b"".join(name.encode("ascii") + b"\0" for name in files),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if result.returncode not in (0, 1):
        result.check_returncode()
    ignored = set(result.stdout.split(b"\0"))
    visible = [name for name in sorted(files) if name.encode("ascii") not in ignored]
    if visible:
        raise ValueError(f"project ignore rules expose managed files: {', '.join(visible)}")


def read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def assert_untracked(root, names):
    if not names:
        return
    listings = [git(root, "ls-files", "-z")]
    try:
        head = git(root, "rev-parse", "--verify", "--quiet", "HEAD").strip().decode()
    except subprocess.CalledProcessError as error:
        if error.returncode != 1:
            raise
        # A symbolic HEAD with no ref is normal in an empty checkout.
        ref = git(root, "symbolic-ref", "HEAD").strip().decode()
        try:
            git(root, "show-ref", "--verify", "--quiet", ref)
        except subprocess.CalledProcessError as missing:
            if missing.returncode != 1:
                raise
        else:
            raise error
    else:
        listings.append(git(root, "ls-tree", "-rz", "--name-only", head))
    tracked = {os.fsdecode(name) for data in listings for name in data.split(b"\0") if name}
    for name in names:
        if tracked.intersection({name, *map(str, PurePosixPath(name).parents)}) or any(
            entry.startswith(name + "/") for entry in tracked
        ):
            raise ValueError(f"factory overlay would touch a tracked path: {name}")


def overlay_paths(root):
    for pattern in (
        f"{RUNTIME}/factory/*.md", f"{RUNTIME}/factory/templates/*.md",
        *(f"{RUNTIME}/{tool}" for tool in TOOLS), ".codex/agents/factory-*.toml",
        ".agents/skills/factory-*/SKILL.md",
    ):
        for path in root.glob(pattern):
            name = path.relative_to(root).as_posix()
            if managed_path(name):
                yield name


def installation(root):
    manifest = read(safe_path(root, MANIFEST))
    if manifest is None:
        if next(overlay_paths(root), None):
            raise ValueError("managed-looking files exist without an inventory; review their ownership")
        return None, {}
    version = json.loads(manifest)["version"]
    expected = release(version)
    if manifest != expected[MANIFEST]:
        raise ValueError("installation manifest differs from the pinned factory inventory")
    assert_untracked(root, expected)
    drift = [name for name, content in expected.items() if read(safe_path(root, name)) != content]
    if drift:
        raise ValueError(f"modified or missing managed files: {', '.join(drift)}")
    return version, expected


def atomic_write(path, content, scratch, *, create=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=scratch, prefix="factory-write-", delete=False) as handle:
        temp = Path(handle.name)
        try:
            if not create:
                os.fchmod(handle.fileno(), stat.S_IMODE(path.stat().st_mode))
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
            if create:
                os.link(temp, path)
            else:
                os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def encoded(data):
    return None if data is None else base64.b64encode(data).decode("ascii")


def decoded(data):
    return None if data is None else base64.b64decode(data, validate=True)


def replace(root, scratch, name, before, after):
    path = operation_path(root, scratch, name)
    if read(path) != before:
        raise ValueError(f"file changed during operation: {name}")
    if after is None:
        path.unlink()
    else:
        atomic_write(path, after, scratch, create=before is None)


@contextmanager
def locked(path):
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def recover(root, scratch, journal, apply):
    stored = json.loads(journal.read_bytes())
    if stored["target"] != str(root):
        raise ValueError("journal belongs to a different target path")
    changes = []
    assert_untracked(root, [name for name in stored["changes"] if name != EXCLUDE])
    for name, record in stored["changes"].items():
        current = read(operation_path(root, scratch, name))
        before, after = map(decoded, record)
        if current not in (before, after):
            raise ValueError(f"interrupted operation conflicts with changes to {name}")
        if current != before:
            changes.append((name, current, before))
    for name, current, before in changes:
        print(f"{'Restore' if apply else 'Would restore'} {name}")
        if apply:
            replace(root, scratch, name, current, before)
    if apply:
        journal.unlink()


def operate(args, root, scratch):
    journal = scratch / "factory-install-journal.json"
    if journal.is_symlink():
        raise ValueError("journal path is a symbolic link")
    if journal.exists():
        if args.operation != "rollback":
            raise ValueError("interrupted operation; preview rollback, then rerun rollback --apply")
        recover(root, scratch, journal, args.apply)
        return
    if args.operation == "rollback":
        print("No interrupted operation.")
        return

    version, current = installation(root)
    exclude = read(operation_path(root, scratch, EXCLUDE))
    if args.operation == "status":
        if args.revision is not None:
            if not PIN.fullmatch(args.revision):
                raise ValueError("use a full reviewed factory commit ID")
            if args.revision != version:
                raise ValueError("installed factory does not match the required project pin")
        unexpected = sorted(set(overlay_paths(root)) - current.keys())
        if unexpected:
            raise ValueError(f"factory-namespaced files missing from inventory: {', '.join(unexpected)}")
        if update_exclusions(exclude, current, current) != exclude:
            raise ValueError("managed exclusions are missing; run install at the same pin")
        verify_ignored(root, current)
        print(f"Verified factory {version} ({len(current) - 1} managed files)." if version
              else "Factory is not installed.")
        return
    if args.operation == "install" and version and args.revision != version:
        raise ValueError("factory already installed; use upgrade to change versions")
    if args.operation == "upgrade" and not version:
        raise ValueError("factory is not installed; use install")
    desired = release(args.revision) if args.operation in ("install", "upgrade") else {}
    names = sorted(current.keys() | desired.keys(), key=lambda name: (name == MANIFEST, name))
    assert_untracked(root, names)
    next_exclude = update_exclusions(exclude, current, desired)
    changes = {}
    if exclude != next_exclude:
        changes[EXCLUDE] = (exclude, next_exclude)
        print(f"{'Update' if args.apply else 'Would update'} {EXCLUDE}")
    for name in names:
        before, after = current.get(name), desired.get(name)
        if read(safe_path(root, name)) != before:
            raise ValueError(f"unowned destination already exists: {name}")
        if before != after:
            changes[name] = (before, after)
            action = "Remove" if after is None else "Create" if before is None else "Replace"
            print(f"{action if args.apply else 'Would ' + action.lower()} {name}")
    if not changes:
        verify_ignored(root, desired)
        print("No changes.")
        return
    if args.apply:
        serialized = {name: list(map(encoded, pair)) for name, pair in changes.items()}
        atomic_write(journal, json_bytes(dict(target=str(root), changes=serialized)), scratch, create=True)
        for name, (before, after) in changes.items():
            replace(root, scratch, name, before, after)
        try:
            verify_ignored(root, desired)
        except (ValueError, subprocess.CalledProcessError):
            recover(root, scratch, journal, apply=True)
            raise
        journal.unlink()
    if args.operation == "install":
        print(f"Optional project-owned AGENTS.md handoff: {HANDOFF}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "status", "upgrade", "uninstall", "rollback"))
    parser.add_argument("target", type=Path, help="root of a separate authorized Git checkout")
    parser.add_argument("--revision", help="full factory Git commit ID for install, upgrade, or strict status")
    parser.add_argument("--apply", action="store_true", help="apply the previewed operation")
    args = parser.parse_args()
    if args.operation in ("install", "upgrade") and args.revision is None:
        parser.error("--revision is required for install and upgrade")
    if args.operation in ("uninstall", "rollback") and args.revision is not None:
        parser.error("--revision is unavailable for uninstall and rollback")
    if args.apply and args.operation == "status":
        parser.error("status is read-only")
    try:
        root = args.target.resolve(strict=True)
        if root.is_relative_to(SOURCE) or SOURCE.is_relative_to(root):
            raise ValueError("use a separate target checkout")
        if Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel")).rstrip("\n")).resolve() != root:
            raise ValueError("use the root of a target Git checkout")
        scratch = Path(os.fsdecode(git(root, "rev-parse", "--absolute-git-dir")).rstrip("\n"))
        exclude_path = Path(os.fsdecode(git(
            root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"
        )).rstrip("\n"))
        if exclude_path != scratch / "info" / "exclude":
            raise ValueError("use a standalone checkout; linked worktrees share Git exclusions")
        if args.apply:
            with locked(scratch / "factory-install.lock"):
                operate(args, root, scratch)
        else:
            operate(args, root, scratch)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        detail = (error.stderr or b"").decode(errors="replace").strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
        print(f"Factory operation blocked: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

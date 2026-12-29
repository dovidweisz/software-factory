#!/usr/bin/env python3
"""Run explicitly trusted project checks and emit one JSON report to stdout."""

import argparse
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path


RISKS = ("low", "standard", "high")
IMPACTS = ("ui", "behavior", "backend", "api", "sql", "schema", "security")
EXIT = {"pass": 0, "fail": 1, "blocked": 2}


def routing(manifest):
    impacts = manifest["impacts"]
    if not isinstance(impacts, list) or not impacts or any(item not in IMPACTS for item in impacts):
        raise ValueError(f"impacts must list one or more of {', '.join(IMPACTS)}")

    roles = ["cohesion", "verification"]
    skills = []
    risk = "low"
    if "ui" in impacts:
        roles.append("ux")
        skills.append("factory-ux")
    if any(impact in impacts for impact in ("behavior", "backend", "api", "sql")):
        risk = "standard"
    if any(impact in impacts for impact in ("backend", "api", "sql", "schema")):
        roles.append("backend")
        skills.append("factory-backend")
    if "schema" in impacts or "security" in impacts:
        risk = "high"
    if "security" in impacts:
        roles.append("security")
        skills.append("factory-security")

    escalation = manifest.get("escalation")
    if "escalation" in manifest:
        if (
            not isinstance(escalation, dict)
            or escalation.get("risk") not in RISKS[1:]
            or not nonempty(escalation.get("reason"))
        ):
            raise ValueError("escalation needs a standard or high risk and a reason")
        risk = max(risk, escalation["risk"], key=RISKS.index)
    return risk, roles, skills


def validate_checks(checks):
    if not isinstance(checks, list) or not checks:
        raise ValueError("at least one check is required")
    ids = set()
    for check in checks:
        name = check["id"]
        if not isinstance(name, str) or not name.strip() or name in ids:
            raise ValueError("check IDs must be nonempty and unique")
        ids.add(name)
        if type(check["required"]) is not bool:
            raise ValueError(f"{name}: required must be a boolean")
        argv = check["argv"]
        if not isinstance(argv, list) or not argv or any(
            not isinstance(arg, str) or not arg or "\x00" in arg for arg in argv
        ):
            raise ValueError(f"{name}: argv must be a nonempty list of strings")
        if "skip_reason" in check and not nonempty(check["skip_reason"]):
            raise ValueError(f"{name}: skip_reason must explain the skip")
        timeout = check.get("timeout_seconds", 30)
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 300:
            raise ValueError(f"{name}: timeout_seconds must be between 0 and 300")
    if not any(check["required"] for check in checks):
        raise ValueError("at least one check must be mandatory")


def run_check(check, cwd):
    result = dict(id=check["id"], required=check["required"], argv=check["argv"])
    start = time.monotonic()
    if "skip_reason" in check:
        result.update(status="skipped", reason=check["skip_reason"])
    else:
        executable = shutil.which(check["argv"][0], path=None)
        # Relative executable names containing a slash resolve in the project.
        if "/" in check["argv"][0] and not Path(check["argv"][0]).is_absolute():
            executable = shutil.which(str(cwd / check["argv"][0]))
        if executable is None:
            result.update(status="blocked", reason="Executable unavailable")
        else:
            try:
                with subprocess.Popen(
                    [str(Path(executable).absolute()), *check["argv"][1:]],
                    cwd=cwd,
                    stdin=subprocess.DEVNULL,
                    stdout=sys.stderr,
                    start_new_session=os.name == "posix",
                ) as process:
                    try:
                        exit_code = process.wait(timeout=check.get("timeout_seconds", 30))
                    except subprocess.TimeoutExpired:
                        if os.name == "posix":
                            try:
                                os.killpg(process.pid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                        else:
                            process.kill()
                        result.update(status="blocked", reason="Check timed out")
                    else:
                        result.update(status="pass" if exit_code == 0 else "fail", exit_code=exit_code)
            except OSError as error:
                result.update(status="blocked", reason=str(error))
    result["duration_seconds"] = round(time.monotonic() - start, 3)
    return result


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def git(root, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), *args], text=True, stderr=subprocess.PIPE
    ).rstrip("\n")


def output_directory(value):
    parts = value.split("/")
    if "\\" in value or any(part.casefold() in ("", ".", "..", ".git") for part in parts):
        raise argparse.ArgumentTypeError("use a literal checkout-relative output directory")
    return Path(value)


def ignored_output(root, entry, output_dirs):
    if not entry.startswith("!! "):
        return False
    path = Path(entry[3:].rstrip("/"))
    for directory in output_dirs:
        if path.is_relative_to(directory) and (root / directory).is_dir():
            artifact = root / path
            # Check each component so even a symlink resolving within the checkout is rejected.
            if any((root / parent).is_symlink() for parent in (path, *path.parents)):
                return False
            if artifact.is_dir():
                return not any(child.is_symlink() for child in artifact.rglob("*"))
            return artifact.is_file()
    return False


def clean_revision(root, output_dirs=()):
    index = git(root, "ls-files", "-v", "-z")
    if any(entry and (entry[0].islower() or entry[0] == "S") for entry in index.split("\0")):
        raise ValueError("acceptance cannot use assume-unchanged or skip-worktree index entries")
    status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                 "--ignored=traditional", "--ignore-submodules=none")
    if any(not ignored_output(root, entry, output_dirs) for entry in status.split("\0") if entry):
        raise ValueError("acceptance requires a clean checkout")
    return git(root, "rev-parse", "HEAD")


def checkout(manifest_path):
    root = Path(git(manifest_path.parent, "rev-parse", "--show-toplevel")).resolve()
    manifest_name = manifest_path.relative_to(root).as_posix()
    return root, manifest_name


def verify_factory_pin(root, revision, factory_revision):
    pin_name = ".factory/factory-revision"
    entry = git(root, "ls-tree", revision, "--", pin_name)
    if factory_revision is not None and not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", factory_revision):
        raise ValueError("--factory-revision must be a full lowercase Git commit ID")
    if entry:
        if factory_revision is None:
            raise ValueError("tracked factory pin requires protected --factory-revision")
        if not entry.startswith(("100644 blob ", "100755 blob ")):
            raise ValueError("tracked factory pin must be a regular file")
        if git(root, "cat-file", "blob", f"{revision}:{pin_name}") != factory_revision:
            raise ValueError("tracked factory pin differs from protected --factory-revision")


def delivery_checks(delivery, revision):
    required = ("journey", "local", "preview", "data_access", "release", "operations", "target")
    if not isinstance(delivery, dict) or delivery.get("revision") != revision or not nonempty(delivery.get("environment")):
        return dict.fromkeys(required, "blocked")

    statuses = {}
    for name in required:
        record = delivery.get(name)
        statuses[name] = "blocked"
        if not isinstance(record, dict) or not nonempty(record.get("source")):
            continue
        status = record.get("status")
        if status in ("pass", "fail"):
            statuses[name] = status
        elif nonempty(record.get("reason")):
            if status == "not_applicable" and name in ("preview", "data_access", "release", "operations"):
                statuses[name] = status
            elif name == "target" and status == "pending":
                statuses[name] = status
    if statuses["target"] == "pending" and statuses["release"] != "pass":
        statuses["target"] = "blocked"
    return statuses


def assess_attestation(path, root, manifest_name, revision, roles, factory_revision):
    if path.resolve().is_relative_to(root):
        raise ValueError("trusted attestation must be supplied from outside the candidate checkout")
    data = json.loads(path.read_text())
    if data["revision"] != revision or data["manifest"] != manifest_name:
        raise ValueError("attestation must match the evaluated revision and manifest")
    if factory_revision is not None and data.get("factory_revision") != factory_revision:
        raise ValueError("trusted attestation must match the protected factory revision")

    implementers = data["implementers"]
    records = data["decisions"]
    if not isinstance(implementers, list) or not implementers or not all(map(nonempty, implementers)):
        raise ValueError("trusted attestation must identify all implementers")
    if not isinstance(records, list) or any(not isinstance(record, dict) for record in records):
        raise ValueError("attested decisions must be a list of objects")

    contributor_ids = {identity.strip().casefold() for identity in implementers}
    statuses = {}
    for role in roles:
        matches = [record for record in records if record.get("role") == role]
        statuses[role] = "blocked"
        if len(matches) != 1:
            continue
        record = matches[0]
        principal = record.get("principal")
        if (
            nonempty(principal)
            and principal.strip().casefold() not in contributor_ids
            and record.get("revision") == revision
            and nonempty(record.get("source"))
            and record.get("decision") == "approve"
        ):
            statuses[role] = "pass"
    return statuses, delivery_checks(data.get("delivery"), revision)


def evaluate(args):
    if not args.trust_manifest:
        raise ValueError("review the current manifest and executable code, then use --trust-manifest")
    path = args.manifest.resolve()
    if args.accept:
        root, manifest_name = checkout(path)
        revision = clean_revision(root)
        verify_factory_pin(root, revision, args.factory_revision)
        committed = subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(root), "cat-file", "blob", f"{revision}:{manifest_name}"],
            stderr=subprocess.PIPE,
        )
        if path.read_bytes() != committed:
            raise ValueError("manifest bytes differ from the evaluated Git revision")
        manifest = json.loads(committed)
    else:
        manifest = json.loads(path.read_text())
    risk, roles, skills = routing(manifest)
    checks = manifest["checks"]
    validate_checks(checks)
    report = dict(risk=risk, skills=skills, required_reviews=roles,
                  acceptance_status="not_evaluated", delivery_status="not_evaluated")
    if "escalation" in manifest:
        report["escalation"] = manifest["escalation"]

    if args.accept:
        # Read the trusted input before executing candidate checks.
        required_decisions = [*roles, "owner"] if risk == "high" else roles
        reviews, delivery = assess_attestation(
            args.trusted_attestation, root, manifest_name, revision, required_decisions, args.factory_revision
        )
        report.update(revision=revision, review_status=reviews, delivery_checks=delivery)
        if args.factory_revision is not None:
            report["attested_factory_revision"] = args.factory_revision

    results = [run_check(check, path.parent) for check in checks]
    mandatory = [result["status"] for result in results if result["required"]]
    if "fail" in mandatory:
        status = "fail"
    elif all(outcome == "pass" for outcome in mandatory):
        status = "pass"
    else:
        status = "blocked"
    report.update(checks=results, check_status=status)

    if args.accept:
        try:
            if clean_revision(root, args.allow_ignored_output) != revision:
                raise ValueError("checkout revision changed during checks")
        except (ValueError, subprocess.CalledProcessError) as error:
            report["error"] = str(error)
        if status == "fail" or "fail" in delivery.values():
            report.update(acceptance_status="fail", delivery_status="fail")
        elif (status != "pass" or "error" in report or "blocked" in delivery.values()
              or any(value != "pass" for value in reviews.values())):
            report.update(acceptance_status="blocked", delivery_status="blocked")
        else:
            report.update(acceptance_status="pass", delivery_status=delivery["target"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--trust-manifest", action="store_true",
                        help="confirm you reviewed the manifest and the code it executes")
    parser.add_argument("--accept", action="store_true",
                        help="gate acceptance on mandatory checks and trusted revision-bound decisions")
    parser.add_argument("--require-delivery", action="store_true",
                        help="require acceptance and verified behavior in the intended environment")
    parser.add_argument("--trusted-attestation", type=Path,
                        help="protected verifier input assembled from authenticated decisions")
    parser.add_argument("--factory-revision", metavar="FULL_PIN",
                        help="protected factory pin independently validated by the attestor")
    parser.add_argument("--allow-ignored-output", action="append", default=[],
                        type=output_directory, metavar="DIR",
                        help="allow new ignored output in this checkout-relative directory after checks")
    args = parser.parse_args()
    try:
        if args.accept != (args.trusted_attestation is not None):
            raise ValueError("--accept and --trusted-attestation are required together")
        if args.require_delivery and not args.accept:
            raise ValueError("--require-delivery requires --accept")
        if args.factory_revision is not None and not args.accept:
            raise ValueError("--factory-revision requires --accept")
        if args.allow_ignored_output and not args.accept:
            raise ValueError("--allow-ignored-output requires --accept")
        report = evaluate(args)
    except (AttributeError, KeyError, OSError, OverflowError, TypeError, ValueError,
            subprocess.CalledProcessError) as error:
        report = dict(check_status="not_run", error=str(error),
                      acceptance_status="blocked" if args.accept else "not_evaluated",
                      delivery_status="blocked" if args.require_delivery or args.accept else "not_evaluated")
    print(json.dumps(report, indent=2))
    if args.require_delivery:
        return EXIT.get(report["delivery_status"], 2)
    return EXIT.get(report["acceptance_status"] if args.accept else report["check_status"], 2)


if __name__ == "__main__":
    sys.exit(main())

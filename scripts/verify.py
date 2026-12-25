#!/usr/bin/env python3
"""Run explicitly trusted project checks and emit one JSON report to stdout."""

import argparse
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path


def routing(impacts):
    if not isinstance(impacts, list) or not impacts or any(
        item not in ("ui", "behavior", "schema", "security") for item in impacts
    ):
        raise ValueError("impacts must list ui, behavior, schema or security")
    risk = "low"
    roles = ["cohesion", "verification"]
    skills = []
    if "ui" in impacts:
        roles.append("ux")
        skills.append("factory-ux")
    if "behavior" in impacts:
        risk = "standard"
    if "schema" in impacts:
        risk = "high"
        roles.append("backend")
        skills.append("factory-backend")
    if "security" in impacts:
        risk = "high"
        roles.append("security")
        skills.append("factory-security")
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


def assess_reviews(evidence, roles):
    implementer = evidence.get("implementer")
    reviews = evidence.get("reviews", [])
    if not isinstance(reviews, list) or any(not isinstance(review, dict) for review in reviews):
        raise ValueError("reviews must be a list of objects")
    statuses = {}
    for role in roles:
        matches = [review for review in reviews if review.get("role") == role]
        statuses[role] = "blocked"
        if len(matches) != 1 or not nonempty(implementer):
            continue
        review = matches[0]
        reviewer = review.get("reviewer")
        if (
            nonempty(reviewer)
            and reviewer.strip().casefold() != implementer.strip().casefold()
            and review.get("decision") == "pass"
            and nonempty(review.get("evidence"))
        ):
            statuses[role] = "pass"
    return statuses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--trust-manifest", action="store_true",
                        help="confirm you reviewed the manifest and the code it executes")
    parser.add_argument("--evidence", type=Path, help="review evidence JSON for this revision")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text())
        risk, roles, skills = routing(manifest["impacts"])
        checks = manifest["checks"]
        validate_checks(checks)
        evidence = json.loads(args.evidence.read_text()) if args.evidence else {}
        reviews = assess_reviews(evidence, roles)
        if not args.trust_manifest:
            raise ValueError("review the current manifest and executable code, then use --trust-manifest")
        results = [run_check(check, args.manifest.resolve().parent) for check in checks]
        mandatory = [result["status"] for result in results if result["required"]]
        if "fail" in mandatory:
            status = "fail"
        elif all(outcome == "pass" for outcome in mandatory):
            status = "pass"
        else:
            status = "blocked"
        approval = "ready" if (
            status == "pass" and all(value == "pass" for value in reviews.values())
            and (risk != "high" or nonempty(evidence.get("owner_approval")))
        ) else "blocked"
        report = dict(risk=risk, skills=skills, checks=results, status=status,
                      review_status=reviews, approval=approval, evidence=evidence)
    except (AttributeError, KeyError, OSError, OverflowError, TypeError, ValueError) as error:
        report = dict(status="blocked", approval="blocked", error=str(error))
    print(json.dumps(report, indent=2))
    return {"pass": 0, "fail": 1, "blocked": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())

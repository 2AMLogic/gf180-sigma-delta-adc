"""Check the committed T1 baseline offline, or regenerate it with the pinned klt.

Uses gf180-sar-adc's run_signoff.py split between grading and freshness
checks, with the spec table comparison from gf180-modexp's check_signoff.py.
Only --regen runs the grader. The offline check never assigns a grade.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "signoff/block-manifest.json"
REPORT = "signoff/tier-report.json"
FRESHNESS = "signoff/freshness.json"
SPEC = "spec/target-spec.md"
SYNTH = "flow/request-synth.json"
TOOLCHAIN = "layout/toolchain.json"


def load(path):
    return json.loads((ROOT / path).read_bytes())


def spec_rows(text):
    """Read the status line and the first two columns of the §1–3 tables."""
    status = text.split("**Status**: **", 1)[1].split("**", 1)[0]
    rows = {}
    for line in text.split("## 4.", 1)[0].splitlines():
        if not re.match(r"^\|\s*\d+\.\d+", line):
            continue
        _, label, parameter, *_ = line.split("|")
        number, _, mark = label.strip().partition(" ")
        if number in rows or mark.strip() not in ("", "**RATIFIED**", "**proposed**"):
            raise ValueError(f"{SPEC}: duplicate row or unknown status in {label!r}")
        rows[number] = {"parameter": parameter.strip(), "status": mark.strip(" *") or "proposed"}
    return {"path": SPEC, "status": status, "ratified": status == "RATIFIED", "rows": rows}


def input_hashes(manifest):
    """Pin both the report bytes and the inputs named by each citation."""
    if manifest["specification"] != spec_rows((ROOT / SPEC).read_text(encoding="utf-8")):
        raise ValueError(f"{MANIFEST}: specification disagrees with {SPEC}")

    # The ERC run used an older supply file. Pin the current file too, since
    # changing it can change the grader's stale_evidence verdict.
    paths = {MANIFEST, SPEC, SYNTH, "flow/erc-supply.json"}
    for key, entry in manifest["evidence"].items():
        parts = entry if isinstance(entry, list) else [entry]
        for part in parts:
            path = part["file"]
            if (ROOT / path).resolve().relative_to(ROOT).as_posix() != path:
                raise ValueError(f"{MANIFEST}: expected a repository-relative file for {key}")
            paths.add(path)
            recorded = load(path)["provenance"]["input"]["content_hash"]
            if not recorded or part["content_hash"] != recorded:
                raise ValueError(f"{MANIFEST}: {key} input hash disagrees with {path}")

    sources = [
        (ROOT / SYNTH).parent.joinpath(name).resolve().relative_to(ROOT).as_posix()
        for name in load(SYNTH)["sources"]
    ]
    paths.update(sources)
    hashes = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}

    # klt _provenance.combined_content_hash at e26fc891 hashes the sorted
    # hex digests, independent of source paths. Refuse stale RTL even on regen.
    combined = "".join(sorted(hashes[path] for path in sources))
    digest = hashlib.sha256(combined.encode("ascii")).hexdigest()
    if manifest["evidence"]["1.digital"]["content_hash"] != "sha256:" + digest:
        raise ValueError(f"{SYNTH}: RTL sources disagree with the cited synthesis input hash")
    return hashes


def grade(pin):
    run = subprocess.run(
        [
            "uvx",
            "--from",
            pin["klt_install"],
            "klt",
            "signoff",
            "--manifest",
            MANIFEST,
            "--format",
            "json",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        check=False,
    )
    if run.returncode not in (0, 3):  # 3 is a valid below-T1 verdict
        raise ValueError(f"klt signoff exited {run.returncode}")
    return run.stdout


def run_signoff(regen):
    pin = load(TOOLCHAIN)
    commit = pin["klt_last_verified_commit"]
    pinned = pin["klt_install"].endswith("@" + commit)
    if "signoff" not in pin["klt_required_commands"] or not pinned:
        raise ValueError(f"{TOOLCHAIN}: missing signoff or inconsistent klt pin")

    manifest = load(MANIFEST)
    hashes = input_hashes(manifest)
    data = grade(pin) if regen else (ROOT / REPORT).read_bytes()
    report = json.loads(data)
    if report["build"]["git_commit"] != commit:
        raise ValueError(f"{REPORT}: grader differs from {TOOLCHAIN}")
    for field in ("block", "kind", "partition_boundary"):
        if report[field] != manifest[field]:
            raise ValueError(f"{REPORT}: {field} disagrees with {MANIFEST}")

    # Bind the full grader output (including every unmet status and reason)
    # to the exact manifest and evidence used for this run.
    hashes[REPORT] = hashlib.sha256(data).hexdigest()
    if regen:
        (ROOT / REPORT).write_bytes(data)
        (ROOT / FRESHNESS).write_text(json.dumps(hashes, indent=2, sort_keys=True) + "\n")
    else:
        expected = load(FRESHNESS)
        if not isinstance(expected, dict):
            raise ValueError(f"{FRESHNESS}: expected a map of files to SHA-256 digests")
        for path in sorted(hashes.keys() | expected.keys()):
            if hashes.get(path) != expected.get(path):
                raise ValueError(f"{path}: SHA-256 differs from {FRESHNESS}")

    print(f"Signoff: {report['t1_met_count']} of {report['t1_item_count']} T1 rows met")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="check freshness offline")
    mode.add_argument("--regen", action="store_true", help="refresh report and hashes with uvx")
    args = parser.parse_args()
    try:
        run_signoff(args.regen)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(f"Signoff check failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

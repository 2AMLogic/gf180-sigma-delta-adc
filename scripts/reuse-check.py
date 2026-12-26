#!/usr/bin/env python3
"""Check the reuse pins of REUSE.md against reuse.lock.json (issue #2).

    python3 -I scripts/reuse-check.py                 # offline: the in-tree files match the lock
    python3 -I scripts/reuse-check.py --upstream DIR  # and DIR is a clone or URL of the source: the pinned
                                                      # commit still holds the declared blobs and each retargeted
                                                      # file is exactly base + declared patch

Offline, every `retargeted` import must exist at its local path with the locked
SHA-256, the lock must be well formed (schema, full commit, 40-hex blob ids,
a decision record per import), and REUSE.md and the lock must agree on the
source commit, paths and blob IDs. With --upstream, each blob id is recomputed
from the file at the pinned commit, and each patch is applied to that base and
compared with the locked digest, so a changed pin, a changed base or a local edit that the lock
does not declare is reported against its path. Exit 1 on any failure.
Standard library only.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
LOCK = REPO / "reuse.lock.json"
REUSE_MD = REPO / "REUSE.md"
USES = ("retargeted", "reference", "read-only")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REUSE_ROW = re.compile(r"^\| \[`([^`]+)`\]\(([^)]+)\)[^|]*\| `([0-9a-f]{40})` \|", re.M)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def apply_patch(base, patch):
    """Apply a unified diff (context 3) to text; every context and removed line must match."""
    lines = base.splitlines(keepends=True)
    out, pos, i = [], 0, 0
    hunks = patch.splitlines(keepends=True)
    while i < len(hunks) and not hunks[i].startswith("@@"):
        i += 1
    while i < len(hunks):
        header = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", hunks[i])
        if not header:
            raise ValueError(f"malformed hunk header {hunks[i]!r}")
        start = int(header.group(1)) - 1
        out += lines[pos:start]
        pos = start
        i += 1
        while i < len(hunks) and not hunks[i].startswith("@@"):
            mark, text = hunks[i][:1], hunks[i][1:]
            if mark == " ":
                if pos >= len(lines) or lines[pos] != text:
                    raise ValueError(f"context mismatch at base line {pos + 1}")
                out.append(text)
                pos += 1
            elif mark == "-":
                if pos >= len(lines) or lines[pos] != text:
                    raise ValueError(f"removed line mismatch at base line {pos + 1}")
                pos += 1
            elif mark == "+":
                out.append(text)
            elif mark != "\\":
                raise ValueError(f"unexpected diff line {hunks[i]!r}")
            i += 1
    out += lines[pos:]
    return "".join(out)


def upstream_bytes(source, path, errors):
    """The file at the pinned commit, from a local clone or a temporary clone of a URL."""
    if source.kind == "url":
        if source.clone is None:
            source.clone = tempfile.mkdtemp(prefix="reuse-upstream-")
            subprocess.run(["git", "clone", "--quiet", "--filter=blob:none", "--no-checkout", source.where, source.clone],
                           check=True, capture_output=True)
        where = source.clone
    else:
        where = source.where
    try:
        return subprocess.run(["git", "-C", where, "cat-file", "blob", f"{source.commit}:{path}"], check=True,
                              capture_output=True).stdout
    except subprocess.CalledProcessError:
        errors.append(f"{path}: not found at commit {source.commit} in {where}")
        return None


def documented_blobs(reuse, repo, commit, errors):
    """Read the source's path-to-blob mapping from the REUSE.md table."""
    prefix = f"{repo}/blob/"
    blobs = {}
    for path, url, blob in REUSE_ROW.findall(reuse):
        if not url.startswith(prefix):
            continue
        if url != f"{prefix}{commit}/{path}":
            errors.append(f"REUSE.md: {path} does not link to the locked source at {commit}")
        if path in blobs:
            errors.append(f"REUSE.md: duplicate source path {path}")
        blobs[path] = blob
    return blobs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--upstream", metavar="DIR_OR_URL", help="clone or URL of the source repository")
    a = ap.parse_args()
    errors = []
    try:
        lock = json.loads(LOCK.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {LOCK.relative_to(REPO)}: {exc}", file=sys.stderr)
        return 1
    if lock.get("schema") != 1:
        errors.append(f"{LOCK.relative_to(REPO)}: schema {lock.get('schema')!r} is not 1")
    repo, commit = lock.get("source", {}).get("repo"), lock.get("source", {}).get("commit", "")
    if not repo or not HEX40.match(commit):
        errors.append(f"{LOCK.relative_to(REPO)}: source.repo or a full 40-hex source.commit is missing")
    imports = lock.get("imports", [])
    if not imports:
        errors.append(f"{LOCK.relative_to(REPO)}: no imports")
    try:
        reuse = REUSE_MD.read_text(encoding="utf-8")
    except OSError as exc:
        errors.append(f"REUSE.md: {exc}")
        reuse = ""
    documented = documented_blobs(reuse, repo, commit, errors)
    source = None
    if a.upstream:
        source = argparse.Namespace(kind="url" if "://" in a.upstream else "dir", where=a.upstream, clone=None, commit=commit)
    checked = 0
    locked_paths = set()
    for imp in imports:
        path = imp.get("path", "?")
        if path in locked_paths:
            errors.append(f"{path}: duplicate source path in {LOCK.name}")
        locked_paths.add(path)
        for key in ("path", "blob", "use", "decision"):
            if not imp.get(key):
                errors.append(f"{path}: import is missing {key}")
        if imp.get("use") not in USES:
            errors.append(f"{path}: use {imp.get('use')!r} is not one of {USES}")
        if not HEX40.match(imp.get("blob", "")):
            errors.append(f"{path}: blob id is not a full 40-hex git blob id")
        if path not in documented:
            errors.append(f"{path}: REUSE.md has no full blob ID for this path from {repo}")
        elif imp.get("blob") != documented[path]:
            errors.append(f"{path}: {LOCK.name} declares blob {imp.get('blob')}, REUSE.md declares {documented[path]}")
        if imp.get("use") in ("retargeted", "reference"):
            if not (REPO / imp.get("local", "")).exists():
                errors.append(f"{path}: local file {imp.get('local')!r} does not exist")
            if not (REPO / imp.get("decision", "")).exists():
                errors.append(f"{path}: decision record {imp.get('decision')!r} does not exist")
        if imp.get("use") == "retargeted":
            local = imp.get("local")
            try:
                data = (REPO / local).read_bytes()
            except OSError as exc:
                errors.append(f"{local}: {exc.strerror or exc} (locked as the retargeted copy of {path})")
                continue
            if not HEX64.match(imp.get("sha256", "")):
                errors.append(f"{local}: the lock has no SHA-256 for it")
            elif sha256(data) != imp["sha256"]:
                errors.append(f"{local}: SHA-256 {sha256(data)} differs from the locked {imp['sha256']} "
                              f"(edit it and update reuse.lock.json, or restore the retargeted file)")
            if not imp.get("patch"):
                errors.append(f"{local}: the lock declares no patch from {path}")
            checked += 1
        if source is not None:
            base = upstream_bytes(source, path, errors)
            if base is None:
                continue
            got = git_blob_id(base)
            if got != imp.get("blob"):
                errors.append(f"{path}: at commit {commit} the blob id is {got}, the lock declares {imp.get('blob')} "
                              f"(the pin or the declared base changed)")
            if imp.get("use") == "retargeted" and imp.get("patch"):
                try:
                    patched = apply_patch(base.decode("utf-8"), imp["patch"]).encode("utf-8")
                except (ValueError, UnicodeDecodeError) as exc:
                    errors.append(f"{imp.get('local')}: the declared patch does not apply to {path} at {commit}: {exc}")
                else:
                    if sha256(patched) != imp.get("sha256"):
                        errors.append(f"{imp.get('local')}: {path} plus the declared patch digests to {sha256(patched)}, "
                                      f"the lock declares {imp.get('sha256')} (the patch no longer describes the retarget)")
                    if (REPO / imp.get("local", "")).exists() and (REPO / imp["local"]).read_bytes() != patched:
                        errors.append(f"{imp['local']}: differs from {path} plus the declared patch (undeclared local change)")
    for path in sorted(documented.keys() - locked_paths):
        errors.append(f"{path}: REUSE.md declares a source blob missing from {LOCK.name}")
    if source is not None and source.clone:
        subprocess.run(["rm", "-rf", source.clone], check=False)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    mode = "with the pinned source" if source is not None else "offline"
    if errors:
        print(f"reuse check FAILED ({mode}): {len(errors)} error(s)", file=sys.stderr)
        return 1
    print(f"reuse check PASS ({mode}): {len(imports)} imports from {repo} @ {commit[:12]}, "
          f"{checked} retargeted files match their locked SHA-256"
          + (", every blob id and every declared patch reproduce the pinned source" if source is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

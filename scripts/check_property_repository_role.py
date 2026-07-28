#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = Path("config/release/propertyquarry_repository_role.v1.json")
MANIFEST_PATH = Path("docs/PROPERTYQUARRY_RELEASE_MANIFEST.md")
MANIFEST_START = "<!-- propertyquarry-release-manifest-json:start -->"
MANIFEST_END = "<!-- propertyquarry-release-manifest-json:end -->"
SCHEMA = "propertyquarry.repository_role.v1"
EXPECTED_POLICY = {
    "canonical": {
        "branch": "main",
        "release_authority": True,
        "repository": "ArchonMegalon/propertyquarry",
        "url": "https://github.com/ArchonMegalon/propertyquarry.git",
    },
    "legacy": {
        "branch": "main",
        "release_authority": False,
        "repository": "ArchonMegalon/property",
        "required_posture": "noncanonical_verifier_only",
        "url": "https://github.com/ArchonMegalon/property.git",
    },
    "policy": {
        "allow_legacy_release_manifest": False,
        "allow_legacy_release_workflows": False,
        "canonical_may_require_legacy_runtime": False,
        "require_distinct_repositories": True,
    },
    "product": "PropertyQuarry",
    "schema": "propertyquarry.repository_role_policy.v1",
}
FORBIDDEN_RELEASE_WORKFLOWS = (
    Path(".github/workflows/smoke-runtime.yml"),
    Path(".github/workflows/propertyquarry-publish-runtime-images.yml"),
    Path(".github/workflows/propertyquarry-security-runner-bootstrap.yml"),
)
ALLOWED_WORKFLOW = Path(".github/workflows/propertyquarry-noncanonical.yml")


class RoleError(RuntimeError):
    pass


def _regular_file(path: Path) -> Path:
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
        raise RoleError(f"not_regular:{path}")
    return path


def _policy(root: Path) -> dict[str, object]:
    try:
        payload = json.loads(
            _regular_file(root / POLICY_PATH).read_text(encoding="utf-8")
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RoleError("repository_role_policy_invalid") from exc
    if payload != EXPECTED_POLICY:
        raise RoleError("repository_role_policy_mismatch")
    if (
        payload["canonical"]["repository"]
        == payload["legacy"]["repository"]
    ):
        raise RoleError("repository_role_policy_self_reference")
    return payload


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["/usr/bin/git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
        env={
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0",
            "HOME": "/nonexistent",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "/usr/bin:/bin",
        },
    )
    if result.returncode != 0:
        raise RoleError(f"git_{args[0] if args else 'command'}_failed")
    return result.stdout.strip()


def audit(root: Path = ROOT, *, require_clean: bool = False) -> dict[str, object]:
    root = root.resolve(strict=True)
    policy = _policy(root)
    failures: list[str] = []
    origin_urls = _git(root, "config", "--get-all", "remote.origin.url").splitlines()
    origin = origin_urls[0] if len(origin_urls) == 1 else ""
    if origin != policy["legacy"]["url"]:
        failures.append("legacy_origin_url_mismatch")
    manifest = _regular_file(root / MANIFEST_PATH).read_text(encoding="utf-8")
    if MANIFEST_START in manifest or MANIFEST_END in manifest:
        failures.append("legacy_release_manifest_authority_present")
    if "NONCANONICAL" not in manifest:
        failures.append("legacy_manifest_tombstone_missing")
    if "ArchonMegalon/propertyquarry" not in manifest:
        failures.append("canonical_repository_pointer_missing")
    for path in FORBIDDEN_RELEASE_WORKFLOWS:
        if (root / path).exists():
            failures.append(f"legacy_release_workflow_present:{path}")
    if not (root / ALLOWED_WORKFLOW).is_file():
        failures.append("legacy_noncanonical_workflow_missing")
    clean = not bool(
        _git(
            root,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--ignore-submodules=none",
        )
    )
    if require_clean and not clean:
        failures.append("worktree_not_clean")
    unique_failures = list(dict.fromkeys(failures))
    return {
        "schema": SCHEMA,
        "product": "PropertyQuarry",
        "repository": "ArchonMegalon/property",
        "role": "legacy",
        "release_authority": False,
        "canonical_repository": "ArchonMegalon/propertyquarry",
        "legacy_repository": "ArchonMegalon/property",
        "self_referential": False,
        "origin_url": origin,
        "head_sha": _git(root, "rev-parse", "--verify", "HEAD^{commit}"),
        "clean": clean,
        "policy_path": POLICY_PATH.as_posix(),
        "network_freshness_proven": False,
        "passed": not unique_failures,
        "failures": unique_failures,
    }


def _write(path: Path, receipt: dict[str, object]) -> None:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify that this legacy repository has no release authority."
    )
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument(
        "--expected-repository",
        default="ArchonMegalon/property",
    )
    parser.add_argument("--expected-role", default="legacy")
    parser.add_argument("--require-clean-worktree", action="store_true")
    parser.add_argument("--write", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.expected_repository != "ArchonMegalon/property":
            raise RoleError("expected_repository_mismatch")
        if args.expected_role != "legacy":
            raise RoleError("expected_role_mismatch")
        receipt = audit(
            args.repo_root,
            require_clean=args.require_clean_worktree,
        )
    except (OSError, RoleError) as exc:
        receipt = {
            "schema": SCHEMA,
            "product": "PropertyQuarry",
            "passed": False,
            "failures": [],
            "operational_errors": [str(exc)],
        }
        if args.write:
            _write(args.write, receipt)
        print(f"legacy repository-role audit could not complete: {exc}", file=sys.stderr)
        return 1
    if args.write:
        _write(args.write, receipt)
    if not receipt["passed"]:
        print(
            "legacy repository-role audit failed: "
            + ", ".join(str(item) for item in receipt["failures"]),
            file=sys.stderr,
        )
        return 2
    print(
        "ok: ArchonMegalon/property is legacy "
        "(release authority disabled)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

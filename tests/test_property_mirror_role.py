from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from scripts.check_property_mirror_role import (
    CANONICAL_REPOSITORY,
    CANONICAL_URL,
    MIRROR_REPOSITORY,
    MIRROR_URL,
)


ROOT = Path(__file__).resolve().parents[1]
ROLE_GATE = ROOT / "scripts" / "check_property_repository_role.py"
POLICY = ROOT / "config" / "release" / "propertyquarry_repository_role.v1.json"
MANIFEST = ROOT / "docs" / "PROPERTYQUARRY_RELEASE_MANIFEST.md"
FORBIDDEN_WORKFLOWS = (
    ROOT / ".github" / "workflows" / "smoke-runtime.yml",
    ROOT / ".github" / "workflows" / "propertyquarry-publish-runtime-images.yml",
    ROOT
    / ".github"
    / "workflows"
    / "propertyquarry-security-runner-bootstrap.yml",
)


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        },
    )
    return result.stdout.strip()


def _legacy_fixture(tmp_path: Path) -> Path:
    repo = tmp_path / "property"
    for relative in (
        "config/release/propertyquarry_repository_role.v1.json",
        "docs/PROPERTYQUARRY_RELEASE_MANIFEST.md",
        ".github/NO_GITHUB_ACTIONS.md",
    ):
        destination = repo / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    _git(repo, "init", "-q", "--initial-branch=main")
    _git(repo, "config", "user.email", "role-test@example.invalid")
    _git(repo, "config", "user.name", "Repository Role Test")
    _git(repo, "remote", "add", "origin", MIRROR_URL)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "legacy role fixture")
    return repo


def test_shared_policy_assigns_one_distinct_authority() -> None:
    policy = json.loads(POLICY.read_text(encoding="utf-8"))

    assert policy["canonical"]["repository"] == "ArchonMegalon/propertyquarry"
    assert policy["canonical"]["release_authority"] is True
    assert policy["legacy"]["repository"] == "ArchonMegalon/property"
    assert policy["legacy"]["release_authority"] is False
    assert policy["canonical"]["repository"] != policy["legacy"]["repository"]
    assert policy["policy"]["allow_legacy_release_manifest"] is False
    assert policy["policy"]["allow_legacy_release_workflows"] is False
    assert policy["policy"]["github_actions_release_authority"] is False
    assert policy["policy"]["release_proof_plane"] == "local_docker_operator_receipts"


def test_compatibility_contract_is_not_self_referential() -> None:
    assert CANONICAL_REPOSITORY == "ArchonMegalon/propertyquarry"
    assert MIRROR_REPOSITORY == "ArchonMegalon/property"
    assert CANONICAL_REPOSITORY != MIRROR_REPOSITORY
    assert CANONICAL_URL != MIRROR_URL


def test_legacy_repo_has_tombstone_and_no_release_workflows() -> None:
    manifest = MANIFEST.read_text(encoding="utf-8")

    assert "NONCANONICAL" in manifest
    assert "ArchonMegalon/propertyquarry" in manifest
    assert "<!-- propertyquarry-release-manifest-json:start -->" not in manifest
    assert "<!-- propertyquarry-release-manifest-json:end -->" not in manifest
    assert all(not path.exists() for path in FORBIDDEN_WORKFLOWS)
    workflows = ROOT / ".github" / "workflows"
    assert not workflows.exists() or not any(
        path.suffix.lower() in {".yml", ".yaml"}
        for path in workflows.iterdir()
    )
    marker = (ROOT / ".github" / "NO_GITHUB_ACTIONS.md").read_text(
        encoding="utf-8"
    )
    assert "local Docker operator" in marker


def test_legacy_role_gate_emits_non_authoritative_receipt(tmp_path: Path) -> None:
    repo = _legacy_fixture(tmp_path)
    receipt_path = tmp_path / "receipt.json"

    result = subprocess.run(
        [
            sys.executable,
            str(ROLE_GATE),
            "--repo-root",
            str(repo),
            "--expected-repository",
            "ArchonMegalon/property",
            "--expected-role",
            "legacy",
            "--require-clean-worktree",
            "--write",
            str(receipt_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert receipt["passed"] is True
    assert receipt["role"] == "legacy"
    assert receipt["release_authority"] is False
    assert receipt["canonical_repository"] == "ArchonMegalon/propertyquarry"
    assert receipt["release_proof_plane"] == "local_docker_operator_receipts"
    assert receipt["github_actions_release_authority"] is False
    assert receipt["network_freshness_proven"] is False


def test_legacy_role_gate_blocks_release_manifest_authority(
    tmp_path: Path,
) -> None:
    repo = _legacy_fixture(tmp_path)
    manifest = repo / "docs" / "PROPERTYQUARRY_RELEASE_MANIFEST.md"
    manifest.write_text(
        manifest.read_text(encoding="utf-8")
        + "\n<!-- propertyquarry-release-manifest-json:start -->\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(ROLE_GATE),
            "--repo-root",
            str(repo),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "legacy_release_manifest_authority_present" in result.stderr


def test_legacy_operator_entrypoints_fail_closed() -> None:
    for script in (
        ROOT / "scripts" / "property_release_gates.sh",
        ROOT / "scripts" / "deploy_propertyquarry.sh",
    ):
        result = subprocess.run(
            [str(script)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 2
        assert "Canonical repository" in result.stderr


def test_docs_do_not_claim_legacy_release_authority() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    isolation = (ROOT / "docs" / "REPO_ISOLATION.md").read_text(
        encoding="utf-8"
    )

    assert "NONCANONICAL / RELEASE AUTHORITY DISABLED" in readme
    assert "`ArchonMegalon/propertyquarry`: canonical" in readme
    assert "legacy and has `release_authority: false`" in isolation
    assert "is a public, byte-exact mirror" not in isolation

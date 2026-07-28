from __future__ import annotations

from pathlib import Path

from scripts import check_property_repo_isolation as repo_isolation


ROOT = Path(__file__).resolve().parents[1]


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_repo_isolation_requires_the_governed_deploy_handoff() -> None:
    assert repo_isolation._makefile_deploy_uses_governed_handoff(
        "deploy:\n\t./scripts/deploy_propertyquarry.sh\n"
    )
    assert not repo_isolation._makefile_deploy_uses_governed_handoff(
        "deploy:\n\tdocker compose -f docker-compose.property.yml up -d\n"
    )
    assert not repo_isolation._makefile_deploy_uses_governed_handoff(
        "deploy:\n\t./scripts/deploy_propertyquarry.sh\n\tdocker compose up -d\n"
    )


def test_property_release_scripts_bootstrap_repo_local_app_imports() -> None:
    script_paths = [
        *sorted((ROOT / "scripts").glob("propertyquarry_*.py")),
        *sorted((ROOT / "scripts").glob("check_property_*.py")),
        *sorted((ROOT / "scripts").glob("verify_*property*.py")),
    ]
    offenders: list[str] = []
    for path in script_paths:
        body = path.read_text(encoding="utf-8")
        if "from app." not in body and "import app." not in body:
            continue
        bootstraps_ea = (
            "sys.path.insert" in body
            and (
                'ROOT / "ea"' in body
                or "ROOT / 'ea'" in body
                or 'EA_ROOT = ROOT / "ea"' in body
                or "EA_ROOT = ROOT / 'ea'" in body
            )
        )
        if not bootstraps_ea:
            offenders.append(str(path.relative_to(ROOT)))

    assert offenders == []


def test_repo_isolation_quarantines_inherited_docs() -> None:
    script = _read("scripts/check_property_repo_isolation.py")
    dockerignore = _read(".dockerignore")
    doc = _read("docs/REPO_ISOLATION.md")

    for entry in (
        "docs/black_ledger_newsroom/",
        "docs/chummer5a_parity_lab/",
        "docs/chummer_explain_narration_packs/",
        "docs/chummer_governor_packets/",
        "docs/chummer_launch_followthrough/",
        "docs/chummer_operator_safe_packets/",
        "docs/chummer_organizer_packets/",
    ):
        assert entry in script
        assert entry in dockerignore
        assert entry in doc


def test_legacy_property_release_gate_fails_closed() -> None:
    script = _read("scripts/property_release_gates.sh")

    for required in (
        "RELEASE AUTHORITY DISABLED",
        "noncanonical verifier-only repository",
        "Refusing PropertyQuarry release gates",
        "https://github.com/ArchonMegalon/propertyquarry",
    ):
        assert required in script


def test_legacy_repo_has_no_release_workflow_or_gold_gate_bundle() -> None:
    release_gate = _read("scripts/property_release_gates.sh")
    workflows = ROOT / ".github" / "workflows"
    assert not workflows.exists() or not any(
        path.suffix.lower() in {".yml", ".yaml"}
        for path in workflows.iterdir()
    )
    assert "exit 2" in release_gate
    assert "pytest" not in release_gate
    assert "docker compose" not in release_gate


def test_property_security_posture_blocks_public_tour_render_time_research() -> None:
    script = _read("scripts/check_property_security_posture.py")

    for forbidden_fetcher in (
        "_fetch_listing_research",
        "_reverse_geocode",
        "_fetch_nearby_poi_research",
        "nominatim.openstreetmap.org",
        "overpass-api.de",
    ):
        assert forbidden_fetcher in script
    assert "stored research snapshots" in script
    assert "PROPERTYQUARRY_PUBLIC_MEDIA_ALLOWED_HOSTS" in script

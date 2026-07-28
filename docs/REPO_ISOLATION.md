# Repository Isolation

This repository is the historical `ArchonMegalon/property` extraction. It is a
noncanonical, verifier-only surface and has no PropertyQuarry release authority.
The sole active source and release surface is
`ArchonMegalon/propertyquarry`.

The retained historical runtime surface is intentionally narrow:

- `ea/` application runtime used by the property API and scheduler
- `docker-compose.property.yml`
- `docker-compose.property-legacy-edge.yml` only when an intentional legacy edge alias is still required
- `ea/Dockerfile.property`
- `config/`, `docs/`, `scripts/`, and `tests/` that are property-facing
- `.github/workflows/propertyquarry-noncanonical.yml`

The extraction still carries inherited archives from the broader EA and Chummer work. These are not part of the PropertyQuarry runtime path and must not be referenced by the property compose file, hardened Dockerfile, or property release gates:

- `.codex-design/`
- `.codex-studio/`
- `feedback/`
- `skills/`
- `docs/black_ledger_newsroom/`
- `docs/chummer5a_parity_lab/`
- `docs/chummer_explain_narration_packs/`
- `docs/chummer_governor_packets/`
- `docs/chummer_launch_followthrough/`
- `docs/chummer_operator_safe_packets/`
- `docs/chummer_organizer_packets/`
- `scripts/bootstrap_chummer6_guide_skill.py`

If one of these directories is needed for future work, move that work to the owning repository first or add a dedicated migration issue. Do not wire it into the PropertyQuarry deploy path.

Host-level recovery scripts are quarantined operator artifacts. `scripts/harden_propertyquarry_docker.sh` and `scripts/recover_host_after_reboot.sh` must stay explicitly guarded behind `PROPERTYQUARRY_HOST_RECOVERY_ALLOW=1`, support dry runs, and must not be treated as normal release/runtime entrypoints.

Use `python3 scripts/check_property_repo_isolation.py` to check the retained
archive boundary. Public deploy and release gates are deliberately unavailable
in this repository.

## Canonical and legacy repository roles

The fail-closed policy in
`config/release/propertyquarry_repository_role.v1.json` assigns exactly one
authority:

- `ArchonMegalon/propertyquarry` is canonical and may carry release authority.
- `ArchonMegalon/property` is legacy and has `release_authority: false`.

The repos are not required to have equal commits or trees. A different legacy
head is expected and is never a second candidate. This repository must not
contain canonical release-manifest markers or the protected release,
security-runner-bootstrap, or image-publication workflows.

Verify the local role without making a network-freshness claim:

```text
python3 scripts/check_property_repository_role.py \
  --expected-repository ArchonMegalon/property \
  --expected-role legacy \
  --write _completion/propertyquarry_repository_role/receipt.json
```

The compatibility entrypoint `scripts/check_property_mirror_role.py` delegates
to the same role verifier; it no longer compares a repository to itself or
claims byte-exact mirror status.

## Release-control status

Release and deployment entrypoints in this checkout fail closed with a pointer
to the canonical repository. The single allowed workflow verifies only that
this posture has not regressed. No receipt from this repository is production
launch evidence.

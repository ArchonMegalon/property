#!/usr/bin/env python3
"""Compatibility entrypoint for the retired PropertyQuarry mirror contract."""

from __future__ import annotations

try:
    from scripts.check_property_repository_role import main
except ModuleNotFoundError:
    from check_property_repository_role import main  # type: ignore[no-redef]


CANONICAL_REPOSITORY = "ArchonMegalon/propertyquarry"
MIRROR_REPOSITORY = "ArchonMegalon/property"
CANONICAL_URL = "https://github.com/ArchonMegalon/propertyquarry.git"
MIRROR_URL = "https://github.com/ArchonMegalon/property.git"


if __name__ == "__main__":
    raise SystemExit(main())

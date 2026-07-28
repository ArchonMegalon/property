#!/bin/bash -p
PATH=/usr/sbin:/usr/bin:/sbin:/bin
IFS=$' \t\n'
LANG=C
LC_ALL=C
builtin export PATH IFS LANG LC_ALL
builtin unset BASH_ENV ENV CDPATH PYTHONPATH PYTHONHOME
builtin umask 077
set -euo pipefail
set +x

if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
  builtin printf '%s\n' "Refusing sourced execution of the deploy tombstone." >&2
  return 2
fi

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  builtin printf '%s\n' \
    "Usage: ./scripts/deploy_propertyquarry.sh" \
    "" \
    "DEPLOYMENT AUTHORITY DISABLED: ArchonMegalon/property is a legacy," \
    "noncanonical verifier-only repository." \
    "Deploy only from https://github.com/ArchonMegalon/propertyquarry."
  exit 0
fi

builtin printf '%s\n' \
  "Refusing deployment from noncanonical ArchonMegalon/property." \
  "Canonical repository: https://github.com/ArchonMegalon/propertyquarry" >&2
exit 2

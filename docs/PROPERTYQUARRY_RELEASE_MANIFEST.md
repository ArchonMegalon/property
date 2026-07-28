# NONCANONICAL PropertyQuarry Repository

`ArchonMegalon/property` is a legacy, verifier-only repository. It has no
PropertyQuarry source, image-publication, deployment, protected-runner, Gold, or
release-envelope authority.

The sole canonical PropertyQuarry source and release repository is:

```text
https://github.com/ArchonMegalon/propertyquarry
```

The historical candidate and envelope formerly recorded in this repository are
not current release candidates and cannot be used as deployment provenance.
Different repository heads are expected because this repository is not an exact
runtime mirror. Only the canonical repository may contain the marked
PropertyQuarry release-manifest JSON authority consumed by release tooling.

The shared role policy is
`config/release/propertyquarry_repository_role.v1.json`. The only supported
workflow in this repository verifies that:

- this checkout is `ArchonMegalon/property`;
- its role is `legacy`;
- release authority is `false`;
- no protected release, security-runner bootstrap, or image-publication
  workflow is present; and
- no canonical release-manifest authority markers are present.

Any tool that requires a canonical PropertyQuarry manifest must fail closed in
this repository and direct the operator to `ArchonMegalon/propertyquarry`.

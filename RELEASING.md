# Releasing

Releases are tag-driven. Pushing a `v*` tag builds, runs `make all`, checks that the package version shares its compatibility prefix with the registry version, and publishes. There is no manual upload step and no stored PyPI token.

GitHub runs the workflow file of the tagged commit. Tags on `main` publish `orgdata-contract`, and `v0.1.x` tags on the `release-0.1` branch keep publishing `orgindex-schema` with that branch's workflow.

## Cutting a release

1. Ensure `main` is green: `make all`.
2. Move the `Unreleased` items in `CHANGELOG.md` under the new version.
3. Make sure `registry/registry.yaml` carries a matching version, and that the recompiled descriptor is committed.
4. Tag and push a signed tag on the commit to release:

   ```bash
   git tag -s v0.2.0 -m "v0.2.0"
   git push origin v0.2.0
   ```

5. The workflow pauses at the `pypi` environment for a required reviewer, then publishes.

## Pre-release dry run

A pre-release tag, such as `v0.2.0rc1`, publishes to TestPyPI only, without the approval gate. Consumers cannot depend on it from PyPI, so use it to smoke-test the build:

```bash
pip install --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ "orgdata-contract==0.2.0rc1"
```

## One-time setup for orgdata-contract

- PyPI: add a pending Trusted Publisher for the project `orgdata-contract`, with owner `openshift-eng`, repository `orgindex-schema`, workflow `release.yml` and environment `pypi`.
- TestPyPI: the same, with environment `testpypi`.
- The existing `pypi` and `testpypi` GitHub environments and their reviewers are reused.
- After the first publish, add co-owners on PyPI so the project is not single-owner.
- If the repository is renamed, update both publishers to the new name.

## orgindex-schema 0.1.x

Releases of `orgindex-schema` come from the `release-0.1` branch, following that branch's `RELEASING.md`.

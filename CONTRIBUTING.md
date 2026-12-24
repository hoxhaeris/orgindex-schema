# Contributing

This repository holds the organizational data contract. Changes ripple to the `cyborg` producer, the `orgdatacore` reader and every consumer, so the gates are strict by design.

## Setup

The project uses [uv](https://docs.astral.sh/uv/). No manual virtualenv is needed:

```bash
uv run --extra dev pytest      # run anything through uv
make all                       # the full gate CI runs
```

`make all` runs lint, format-check, typecheck, the tests and the registry drift gate.

## Changing the registry

1. Edit or add a YAML file under `registry/`, one element per file. New elements start as experimental.
2. Run `make registry` to recompile `src/orgdata_contract/descriptor.json`, and commit it. CI fails on a stale descriptor.
3. Add or update cookbook entries for the elements you touch. Stable elements need at least one.
4. Add a `CHANGELOG.md` entry under `Unreleased`.

The registry owner, currently Eris Hoxha, reviews every privacy classification.

## Changing the 0.x index models

They live in `orgindex-schema` on the `release-0.1` branch. Open those pull requests against that branch.

## Dependencies

`uv.lock` is committed. If you change dependencies, run `uv lock` and commit it. CI fails on a stale lock file.

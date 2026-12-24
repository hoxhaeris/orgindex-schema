# Compatibility and versioning

orgdata-contract carries two related versions:

- the package version, derived from the git tag;
- the registry version in `registry/registry.yaml`, which every descriptor records as `registry_version`.

They share a compatibility prefix: the same major and, while the contract is 0.x, the same minor. The release workflow refuses a tag that breaks this.

## Initial development (0.x)

The contract stays on 0.x until the extensibility tests pass and a real consumer has validated it. Until then a breaking change bumps the minor (0.2 to 0.3), and an additive change bumps the patch.

## Stability levels

Every registry element carries one. New elements start as experimental, and promotion is a reviewed change.

| Level | Promise |
|---|---|
| experimental | No promise. Changes appear in the changelog. |
| beta | Three months' notice before a breaking change, with migration notes. |
| stable | Additive changes only. Deprecation requires a replacement. The element stays at least six months and at least two `orgdatacore` minor releases, and is removed only on a quarterly removal date once usage shows no remaining callers. |
| deprecated | Still served, with a named replacement and a removal date. |

The automated compatibility check per stability level is OCPCRT-662.

## The 0.x index models

`orgdata_contract.legacy` re-exports `orgindex_schema`, so both import paths give the same classes. orgindex-schema keeps its own versioning on the `release-0.1` branch, and both freeze when the last supported 0.x shape is declared.

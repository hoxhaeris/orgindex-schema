"""The compiled registry descriptor that producers, readers and generators share (OCPCRT-1031).

`scripts/registry.py` compiles the YAML registry into `descriptor.json`. Every element of the
descriptor states the variants that may contain it, derived from its privacy class, so consumers
never derive visibility themselves.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

DESCRIPTOR_FILE = Path(__file__).with_name("descriptor.json")


class Stability(StrEnum):
    EXPERIMENTAL = "experimental"
    BETA = "beta"
    STABLE = "stable"
    DEPRECATED = "deprecated"


class Multiplicity(StrEnum):
    ONE = "one"
    MANY = "many"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Deprecation(_Model):
    replacement: str
    removal: str


class Lifecycle(_Model):
    summary: str
    description: str
    owner: str
    stability: Stability
    since: str
    deprecated: Deprecation | None = None


class PrivacyClass(_Model):
    description: str
    variants: tuple[str, ...]


class Described(_Model):
    description: str


class Attribute(_Model):
    """An attribute of an entity type or relation, or a field of a record.

    privacy is the attribute's effective class, inherited from its element unless it is stricter.
    It is None for record fields, which take the visibility of the attribute that holds the record.
    """

    type: str
    summary: str
    optional: bool
    privacy: str | None
    variants: tuple[str, ...]
    filterable: bool
    orderable: bool


class Vocabulary(Lifecycle):
    extensible: bool
    codes: dict[str, str]


class Record(Lifecycle):
    fields: dict[str, Attribute]


class EntityType(Lifecycle):
    privacy: str
    variants: tuple[str, ...]
    namespace: str
    names_unique: bool
    dataset: str
    aliases: tuple[str, ...]
    attributes: dict[str, Attribute]


class Derivation(_Model):
    union: tuple[str, ...] | None = None
    closure: str | None = None


class Relation(Lifecycle):
    privacy: str
    variants: tuple[str, ...]
    sources: tuple[str, ...] = Field(description="Entity types a relation starts from")
    targets: tuple[str, ...] = Field(description="Entity types a relation points to")
    inverse: str
    multiplicity: Multiplicity
    instance_key: tuple[str, ...]
    validity: bool
    dataset: str | None
    derivation: Derivation | None
    attributes: dict[str, Attribute]


class Descriptor(_Model):
    registry_version: str
    primitive_version: int
    privacy_classes: dict[str, PrivacyClass]
    variants: dict[str, Described]
    namespaces: dict[str, Described]
    alias_types: dict[str, Described]
    datasets: dict[str, Described]
    vocabularies: dict[str, Vocabulary]
    records: dict[str, Record]
    entity_types: dict[str, EntityType]
    relations: dict[str, Relation]

    def to_json(self) -> str:
        """Deterministic JSON. The compiler sorts every mapping, fields keep model order."""
        return self.model_dump_json(indent=2) + "\n"


def load_descriptor(path: Path = DESCRIPTOR_FILE) -> Descriptor:
    return Descriptor.model_validate_json(path.read_bytes())

"""Checks the registry compiles into the committed descriptor, and that the checks catch mistakes (OCPCRT-1031)."""

import ast
import shutil
from pathlib import Path

import pytest
from scripts.cookbook import load_entries
from scripts.registry import REGISTRY_DIR, RegistryError, compile_registry

from orgdata_contract.descriptor import DESCRIPTOR_FILE, load_descriptor

DESCRIPTOR = compile_registry()


def test_committed_descriptor_matches_the_registry() -> None:
    assert DESCRIPTOR_FILE.read_text() == DESCRIPTOR.to_json()


def test_compiling_twice_gives_identical_bytes() -> None:
    assert compile_registry().to_json() == DESCRIPTOR.to_json()


def test_the_loader_reads_the_committed_descriptor() -> None:
    assert load_descriptor() == DESCRIPTOR


def test_variants_follow_privacy_classes() -> None:
    pii_free_entities = {name for name, entity in DESCRIPTOR.entity_types.items() if "pii_free" in entity.variants}
    pii_free_relations = {name for name, relation in DESCRIPTOR.relations.items() if "pii_free" in relation.variants}
    assert pii_free_entities == {
        "bot",
        "component",
        "jira_component",
        "jira_project",
        "org",
        "pillar",
        "team",
        "team_group",
    }
    assert pii_free_relations == {"ancestor", "jira_mapping", "owns", "parent", "related_component"}


def test_attributes_inherit_their_element_privacy_class() -> None:
    assert DESCRIPTOR.entity_types["employee"].attributes["display_name"].privacy == "personal"
    assert DESCRIPTOR.entity_types["employee"].attributes["display_name"].variants == ("full",)


def test_role_holder_is_keyed_by_role() -> None:
    assert DESCRIPTOR.relations["role_holder"].instance_key == ("role",)


def test_every_relation_the_cookbook_names_exists() -> None:
    for name, entry in load_entries().items():
        for node in ast.walk(ast.parse(entry.python.code)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "related":
                relation = node.args[1]
                assert isinstance(relation, ast.Constant), name
                assert relation.value in DESCRIPTOR.relations, f"{name}: {relation.value}"


@pytest.fixture
def registry(tmp_path: Path) -> Path:
    root = tmp_path / "registry"
    shutil.copytree(REGISTRY_DIR, root)
    return root


def _edit(root: Path, relative: str, old: str, new: str) -> None:
    path = root / relative
    text = path.read_text()
    assert old in text, f"{old!r} not in {relative}"
    path.write_text(text.replace(old, new, 1))


MISTAKES = [
    pytest.param(
        "relations/owns.yaml", "to: [component]", "to: [widget]", "to: unknown entity type 'widget'", id="type"
    ),
    pytest.param(
        "entities/team.yaml", "  privacy: organizational\n", "", "team.yaml: privacy: Field required", id="class"
    ),
    pytest.param(
        "entities/team.yaml",
        "  privacy: organizational\n",
        "  privacy: organizational\n  variants: [full]\n",
        "team.yaml: variants: Extra inputs are not permitted",
        id="per-element-variants",
    ),
    pytest.param(
        "entities/team.yaml", "privacy: organizational", "privacy: secret", "privacy class 'secret'", id="secret"
    ),
    pytest.param(
        "entities/team.yaml",
        "  summary: A team of people that works together.\n",
        "",
        "team.yaml: summary: Field required",
        id="metadata",
    ),
    pytest.param(
        "relations/role_holder.yaml",
        "instance_key: [role]",
        "instance_key: [declaration]",
        "'declaration' is not an attribute",
        id="instance-key",
    ),
    pytest.param(
        "entities/component.yaml", "code:component_kind", "code:flavor", "unknown type 'code:flavor'", id="vocabulary"
    ),
    pytest.param(
        "entities/employee.yaml",
        "display_name: {type: string,",
        "display_name: {type: string, privacy: organizational,",
        "less strict than the element's privacy class",
        id="looser-attribute",
    ),
    pytest.param(
        "relations/effective_member.yaml",
        "union: [people_member, role_holder]",
        "union: [people_member, owns]",
        "'owns' connects entity types outside the union",
        id="union",
    ),
    pytest.param(
        "relations/owns.yaml",
        "inverse: owned_by",
        "inverse: children",
        "'children' is already a relation or another inverse",
        id="inverse",
    ),
    pytest.param(
        "relations/parent.yaml", "since: 0.1.0", "since: 9.0.0", "newer than the registry version", id="since"
    ),
    pytest.param("entities/team.yaml", "team:\n", "squad:\n", "holds one element named after the file", id="file-name"),
    pytest.param(
        "relations/ancestor.yaml",
        "  privacy: organizational\n",
        "  privacy: organizational\n  dataset: core\n",
        "a derived relation is computed by readers and has no dataset",
        id="derived-dataset",
    ),
]


@pytest.mark.parametrize(("relative", "old", "new", "message"), MISTAKES)
def test_a_registry_mistake_is_reported(registry: Path, relative: str, old: str, new: str, message: str) -> None:
    _edit(registry, relative, old, new)
    with pytest.raises(RegistryError) as raised:
        compile_registry(registry)
    assert any(message in problem for problem in raised.value.problems), raised.value.problems

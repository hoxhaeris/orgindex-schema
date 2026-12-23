"""The legacy module re-exports the orgindex-schema 0.x models unchanged (OCPCRT-1035)."""

import orgindex_schema
import pytest

from orgdata_contract import legacy


def test_legacy_exports_every_orgindex_schema_name() -> None:
    assert sorted(legacy.__all__) == sorted(orgindex_schema.__all__)


@pytest.mark.parametrize("name", sorted(orgindex_schema.__all__))
def test_each_export_is_the_same_object(name: str) -> None:
    assert getattr(legacy, name) is getattr(orgindex_schema, name)

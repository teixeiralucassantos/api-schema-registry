import pytest

from schema_registry.registry import (
    SchemaRegistry,
    IncompatibleSchemaError,
    SubjectNotFoundError,
    VersionNotFoundError,
)


def test_first_registration_always_succeeds_with_version_one():
    registry = SchemaRegistry()
    version = registry.register("user-created", {"id": {"field_type": "string"}})
    assert version == 1


def test_adding_optional_field_is_compatible():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    version = registry.register(
        "user-created",
        {"id": {"field_type": "string"}, "nickname": {"field_type": "string", "required": False}},
    )
    assert version == 2


def test_adding_required_field_is_incompatible():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    with pytest.raises(IncompatibleSchemaError):
        registry.register(
            "user-created",
            {"id": {"field_type": "string"}, "email": {"field_type": "string", "required": True}},
        )


def test_removing_required_field_is_incompatible():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}, "email": {"field_type": "string"}})
    with pytest.raises(IncompatibleSchemaError):
        registry.register("user-created", {"id": {"field_type": "string"}})


def test_removing_optional_field_is_compatible():
    registry = SchemaRegistry()
    registry.register(
        "user-created",
        {"id": {"field_type": "string"}, "nickname": {"field_type": "string", "required": False}},
    )
    version = registry.register("user-created", {"id": {"field_type": "string"}})
    assert version == 2


def test_changing_field_type_is_incompatible():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    with pytest.raises(IncompatibleSchemaError):
        registry.register("user-created", {"id": {"field_type": "integer"}})


def test_changing_optional_to_required_is_incompatible():
    registry = SchemaRegistry()
    registry.register(
        "user-created",
        {"id": {"field_type": "string"}, "nickname": {"field_type": "string", "required": False}},
    )
    with pytest.raises(IncompatibleSchemaError):
        registry.register(
            "user-created",
            {"id": {"field_type": "string"}, "nickname": {"field_type": "string", "required": True}},
        )


def test_changing_required_to_optional_is_compatible():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}, "email": {"field_type": "string"}})
    version = registry.register(
        "user-created",
        {"id": {"field_type": "string"}, "email": {"field_type": "string", "required": False}},
    )
    assert version == 2


def test_get_latest_returns_most_recent_version():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    registry.register(
        "user-created",
        {"id": {"field_type": "string"}, "nickname": {"field_type": "string", "required": False}},
    )
    latest = registry.get_latest("user-created")
    assert latest.version == 2
    assert "nickname" in latest.fields


def test_get_version_returns_specific_historical_version():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    registry.register(
        "user-created",
        {"id": {"field_type": "string"}, "nickname": {"field_type": "string", "required": False}},
    )
    v1 = registry.get_version("user-created", 1)
    assert "nickname" not in v1.fields


def test_unknown_subject_raises():
    registry = SchemaRegistry()
    with pytest.raises(SubjectNotFoundError):
        registry.get_latest("inexistente")


def test_unknown_version_raises():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    with pytest.raises(VersionNotFoundError):
        registry.get_version("user-created", 99)


def test_is_compatible_does_not_mutate_registry():
    registry = SchemaRegistry()
    registry.register("user-created", {"id": {"field_type": "string"}})
    assert registry.is_compatible("user-created", {"id": {"field_type": "integer"}}) is False
    assert registry.list_versions("user-created") == [1]


def test_list_versions_returns_all_registered_versions():
    registry = SchemaRegistry()
    registry.register("order", {"id": {"field_type": "string"}})
    registry.register("order", {"id": {"field_type": "string"}, "total": {"field_type": "number", "required": False}})
    registry.register(
        "order",
        {
            "id": {"field_type": "string"},
            "total": {"field_type": "number", "required": False},
            "currency": {"field_type": "string", "required": False},
        },
    )
    assert registry.list_versions("order") == [1, 2, 3]

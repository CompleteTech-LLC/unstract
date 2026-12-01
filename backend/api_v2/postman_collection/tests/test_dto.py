"""Postman collection contracts for deployed APIs and pipelines."""

from __future__ import annotations

import pytest
from django.test import override_settings
from pipeline_v2.models import Pipeline
from utils.user_context import UserContext

from api_v2.models import APIDeployment
from api_v2.postman_collection.constants import CollectionKey
from api_v2.postman_collection.dto import PostmanCollection


def _build_collection(instance: APIDeployment | Pipeline) -> dict:
    with override_settings(WEB_APP_ORIGIN_URL="https://example.unstract.com"):
        return PostmanCollection.create(instance, api_key="test-api-key").to_dict()


@pytest.fixture
def api_collection() -> dict:
    return _build_collection(
        APIDeployment(
            display_name="My API",
            description="An API deployment",
            api_endpoint="deployment/api/org/my-api/",
        )
    )


def _item_by_name(collection: dict, name: str) -> dict:
    for item in collection["item"]:
        if item["name"] == name:
            return item
    raise AssertionError(f"item {name!r} not found in collection")


def test_execute_item_captures_the_id_and_clears_stale_values(
    api_collection: dict,
) -> None:
    execute_item = _item_by_name(api_collection, CollectionKey.EXECUTE_API_KEY)
    (event,) = execute_item["event"]
    assert event["listen"] == "test"

    script = "\n".join(event["script"]["exec"])
    assert (
        'pm.collectionVariables.set("execution_id", response.message.execution_id)'
        in script
    )
    assert "else" in script
    assert (
        'pm.collectionVariables.set("execution_id", "REPLACE_WITH_EXECUTION_ID")'
        in script
    )
    assert "console.warn" in script


def test_status_item_uses_the_declared_literal_execution_id(api_collection: dict) -> None:
    assert api_collection["variable"] == [
        {"key": "execution_id", "value": "REPLACE_WITH_EXECUTION_ID"}
    ]
    status_item = _item_by_name(api_collection, CollectionKey.STATUS_API_KEY)

    assert "event" not in status_item
    url = status_item["request"]["url"]
    assert "execution_id={{execution_id}}" in url
    assert "%7B" not in url and "%7D" not in url


def test_pipeline_has_no_scripts_or_collection_variables() -> None:
    previous_org = UserContext.get_organization_identifier()
    UserContext.set_organization_identifier("test-org")
    try:
        collection = _build_collection(Pipeline(pipeline_name="My Pipeline"))
    finally:
        UserContext.set_organization_identifier(previous_org)

    assert collection["variable"] == []
    _item_by_name(collection, CollectionKey.EXECUTE_PIPELINE_API_KEY)
    assert all("event" not in item for item in collection["item"])


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(pytest.main([__file__, "-q"]))

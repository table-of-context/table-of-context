"""Check real Issue similarity on a clone with its own provisioned vector index."""

import asyncio
import os
import re

import pytest

from tests.mcp.http_contract.demo_http import api_database as api_database
from tests.mcp.http_contract.demo_http import api_owner as api_owner
from tests.mcp.http_contract.demo_http import (
    application_catalogue as application_catalogue,
)
from tests.mcp.http_contract.demo_http import records as records
from tests.mcp.http_contract.results import Tools


@pytest.fixture(autouse=True)
def semantic_test_index(isolate_semantic_providers, monkeypatch):
    # The default test isolation clears QDRANT_URL. Only this explicit suite may
    # reconnect to a local collection provisioned for its own disposable clone.
    prefix = os.environ.get("QDRANT_COLLECTION_PREFIX", "")
    assert re.fullmatch(r"mcp_test_[a-z0-9_]{1,31}", prefix), (
        "Set a dedicated mcp_test_ collection prefix"
    )
    url = os.environ.get("TOC_MCP_TEST_QDRANT_URL", "")
    assert re.fullmatch(r"http://127[.]0[.]0[.]1:[0-9]{1,5}", url), (
        "Set the isolated loopback vector endpoint"
    )
    monkeypatch.setenv("QDRANT_URL", url)
    monkeypatch.setenv("EMBEDDING_MODEL_LOCAL_FILES_ONLY", "true")
    monkeypatch.setenv("EMBEDDING_MODEL_DOWNLOAD_ENABLED", "false")


def test_seeded_issue_similarity(
    issue_reader, table_of_context, records, record_property
):
    # Compare one indexed domain Issue with its authoritative seeded identity and title.
    issue = records.issue

    async def verify():
        async with table_of_context.connect(human=issue_reader) as human:
            tools = Tools(human, await human.list_tools(), record_property)
            matches = await tools.call(
                "data_issue_find_similar",
                title=issue.title,
                description=issue.description,
                data_domain_id=issue.data_domain_id,
                minimum_score=0,
            )
            result = next(item for item in matches["items"] if item["id"] == issue.id)
            assert result["title"] == issue.title
            assert matches["returned_count"] == len(matches["items"])

    asyncio.run(verify())

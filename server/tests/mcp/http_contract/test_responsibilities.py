"""Compare complete contact pages across transports and concurrent agents."""

import asyncio

import httpx

from tests.external_applications.http_contract.conftest import register
from tests.external_applications.http_contract.support import status
from tests.mcp.http_contract.results import Tools


def test_concurrent_domain_contacts(table_of_context, api_owner, record_property):
    # Both domains have the same owner. Only the assigned domain may appear in a page.
    owner, _, domain, foreign = api_owner
    operation = "data_domain_list_responsibilities"
    app = register(table_of_context.admin, domain.id, {"domain_responsibility_read"})

    async def verify():
        # Reconnect after concurrent reads to check that no earlier scope survives.
        async def read(profile, expected_domain):
            async with table_of_context.connect(profile) as client:
                tools = Tools(client, await client.list_tools(), record_property)
                page = await tools.call(operation, limit=1)
                assert page["domain_id"] == expected_domain
                assert page["total"] == 1
                assert [person["user_id"] for person in page["items"]] == [owner.id]
                assert page["items"][0]["roles"] == ["data_domain_owner"]
                assert "email" not in page["items"][0]
                return page

        primary, _ = await asyncio.gather(
            read("all", domain.id), read("foreign", foreign.id)
        )
        assert await read("all", domain.id) == primary

        # Compare filtered totals, page boundaries and all exposed fields with REST.
        async with (
            table_of_context.connect("all") as client,
            httpx.AsyncClient(
                base_url=table_of_context.url,
                trust_env=False,
                headers={"Authorization": f"Bearer {app.token}"},
            ) as rest,
        ):
            tools = Tools(client, await client.list_tools(), record_property)
            for params, total in (
                ({"limit": 1}, 1),
                ({"offset": 1}, 1),
                ({"search": "Résumé 北"}, 0),
            ):
                page = await tools.call(operation, **params)
                response = await rest.get(
                    "/application/domain/responsibilities", params=params
                )
                status(response, 200)
                assert page == response.json()
                assert page["total"] == total
                assert page["items"] == (primary["items"] if "limit" in params else [])
            record_property("mcp_rest_parity", operation)

    asyncio.run(verify())

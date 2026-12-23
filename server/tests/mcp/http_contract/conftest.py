"""Prepare registered External Agents for the production HTTP listener."""

import os
from dataclasses import dataclass
from secrets import token_urlsafe
from uuid import uuid4

import httpx
import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

from app.core.rate_limiting import request_throttle
from app.core.security import hash_password
from app.external_agents.permissions import READ_TOOLS, SUPPORTED_PERMISSIONS
from app.users.domain_responsibility import UserDomainResponsibility
from app.users.model import User
from tests.external_applications.http_contract.conftest import (
    api_database as api_database,
)
from tests.external_applications.http_contract.conftest import api_owner as api_owner
from tests.external_applications.http_contract.conftest import api_url as api_url
from tests.external_applications.http_contract.support import Credential, status


def issue_agent(
    admin, domain_id, permissions, *, enabled=True, role="lead_data_steward"
):
    # Separate stable agent authority from one-time bearer issuance through the real routes.
    registration = {
        "name": f"MCP acceptance {uuid4().hex[:12]}",
        "description": "Disposable External Agent integration fixture",
        "domain_id": domain_id,
        "domain_role": role,
        "enabled": enabled,
        "permissions": sorted(permissions),
    }
    response = admin.post("/admin/external-agents", json=registration)
    status(response, 201)
    identity = response.json()["id"]
    response = admin.post(f"/admin/external-agents/{identity}/tokens", json={})
    status(response, 201)
    assert response.headers["cache-control"] == "no-store"
    token = response.json()
    assert token["agent_id"] == identity
    return Credential(identity, token["id"], token["token"]), registration


@dataclass
class TableOfContext:
    """Keep the browser preparation client and credential-only MCP clients separate."""

    url: str
    admin: httpx.Client
    profiles: dict[str, Credential]

    def connect(
        self, profile=None, *, mode=None, prefix="", human: httpx.Client | None = None
    ):
        # A fixed approved Host keeps ephemeral loopback ports independent of production configuration.
        headers = {"Host": "127.0.0.1"}
        if profile is not None:
            headers["Authorization"] = f"Bearer {self.profiles[profile].token}"
        if human is not None:
            assert profile is None
            headers["X-Table-Of-Context-CSRF"] = "1"
            headers["Cookie"] = "; ".join(
                f"{name}={value}" for name, value in human.cookies.items()
            )
        # Alternate whole-suite runs can exercise the handshake-era SDK client with the same workflows.
        selected = mode or (
            "legacy"
            if os.environ.get("TOC_MCP_TEST_BASELINE") == "legacy"
            else "2026-07-28"
        )
        return Client(
            StreamableHttpTransport(self.url + prefix + "/mcp/", headers=headers),
            mode=selected,
            cache=False,
            timeout=30,
        )


@pytest.fixture
def table_of_context(api_url, api_owner, monkeypatch):
    # The administrator only prepares the catalogue and lifecycle; MCP calls use standalone bearer clients.
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "2400")
    monkeypatch.setenv("GLOBAL_RATE_LIMIT_REQUESTS_PER_MINUTE", "4800")
    request_throttle.cache_clear()
    owner, password, domain, foreign = api_owner
    with httpx.Client(
        base_url=api_url, trust_env=False, headers={"X-Table-Of-Context-CSRF": "1"}
    ) as admin:
        status(
            admin.post(
                "/auth/login", json={"username": owner.username, "password": password}
            ),
            200,
        )
        profiles = {}
        for name, domain_id, grants, role in (
            ("all", domain.id, SUPPORTED_PERMISSIONS, "lead_data_steward"),
            ("foreign", foreign.id, SUPPORTED_PERMISSIONS, "lead_data_steward"),
            ("read", domain.id, READ_TOOLS, "reader"),
            ("narrow", domain.id, ["use_case_get"], "reader"),
            ("none", domain.id, [], "lead_data_steward"),
            ("disabled", domain.id, SUPPORTED_PERMISSIONS, "lead_data_steward"),
            ("expired", domain.id, SUPPORTED_PERMISSIONS, "lead_data_steward"),
            ("revoked", domain.id, SUPPORTED_PERMISSIONS, "lead_data_steward"),
        ):
            credential, registration = issue_agent(admin, domain_id, grants, role=role)
            profiles[name] = credential
            path = f"/admin/external-agent-tokens/{credential.token_id}"
            if name == "disabled":
                status(
                    admin.put(
                        f"/admin/external-agents/{credential.application_id}",
                        json={**registration, "enabled": False},
                    ),
                    200,
                )
            elif name == "expired":
                status(admin.post(path + "/expire"), 200)
            elif name == "revoked":
                status(admin.delete(path), 204)
        yield TableOfContext(api_url, admin, profiles)


@pytest.fixture
def issue_reader(api_url, api_database, api_owner):
    # Human-only Issue discovery must work without the administrator's preparation session.
    name = f"issue-reader-{uuid4().hex[:12]}"
    password = token_urlsafe(24)
    with api_database.begin() as db:
        reader = User(
            username=name,
            email=f"{name}@example.test",
            password=hash_password(password),
            role="guest",
        )
        db.add(reader)
        db.flush()
        db.add(
            UserDomainResponsibility(
                user_id=reader.id, domain_id=api_owner[2].id, role="steward"
            )
        )
    with httpx.Client(
        base_url=api_url, trust_env=False, headers={"X-Table-Of-Context-CSRF": "1"}
    ) as session:
        status(
            session.post("/auth/login", json={"username": name, "password": password}),
            200,
        )
        yield session

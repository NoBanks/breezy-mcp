"""Tests for breezy_mcp server."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from breezy_mcp.client import BreezyAPIError
from breezy_mcp.server import (
    _check_write_enabled,
    call_tool,
    list_tools,
)


@pytest.fixture
def mock_client():
    """Create a mock Breezy client."""
    client = AsyncMock()
    client.list_companies = AsyncMock(return_value=[
        {"id": "company-1", "name": "Acme Corp"},
        {"id": "company-2", "name": "Beta Inc"},
    ])
    client.list_positions = AsyncMock(return_value=[
        {"id": "pos-1", "title": "Software Engineer"},
        {"id": "pos-2", "title": "Product Manager"},
    ])
    client.get_position = AsyncMock(return_value={
        "id": "pos-1",
        "title": "Software Engineer",
        "description": "Build great software",
    })
    client.list_candidates = AsyncMock(return_value=[
        {"id": "cand-1", "name": "Alice Smith"},
        {"id": "cand-2", "name": "Bob Jones"},
    ])
    client.get_candidate = AsyncMock(return_value={
        "id": "cand-1",
        "name": "Alice Smith",
        "email": "alice@example.com",
    })
    client.add_candidate = AsyncMock(return_value={
        "id": "cand-new",
        "name": "New Candidate",
    })
    client.update_candidate = AsyncMock(return_value={
        "id": "cand-1",
        "name": "Updated Name",
    })
    client.move_candidate_stage = AsyncMock(return_value={
        "id": "cand-1",
        "stage_id": "new-stage",
    })
    return client


@pytest.mark.asyncio
async def test_list_tools():
    """Test that list_tools returns all 8 tools."""
    tools = await list_tools()
    tool_names = [t.name for t in tools]
    assert "list_companies" in tool_names
    assert "list_positions" in tool_names
    assert "get_position" in tool_names
    assert "list_candidates" in tool_names
    assert "get_candidate" in tool_names
    assert "add_candidate" in tool_names
    assert "update_candidate" in tool_names
    assert "move_candidate_stage" in tool_names
    assert len(tools) == 8


@pytest.mark.asyncio
async def test_list_companies(mock_client):
    """Test list_companies tool."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool("list_companies", {})
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert len(data) == 2
        assert data[0]["id"] == "company-1"
        assert data[0]["name"] == "Acme Corp"


@pytest.mark.asyncio
async def test_list_positions(mock_client):
    """Test list_positions tool."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool("list_positions", {"company_id": "company-1"})
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert len(data) == 2
        assert data[0]["id"] == "pos-1"
        assert data[0]["title"] == "Software Engineer"


@pytest.mark.asyncio
async def test_list_positions_with_state(mock_client):
    """Test list_positions with state filter."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "list_positions",
            {"company_id": "company-1", "state": "draft"},
        )
        assert len(result) == 1
        mock_client.list_positions.assert_called_once_with(
            company_id="company-1",
            state="draft",
        )


@pytest.mark.asyncio
async def test_get_position(mock_client):
    """Test get_position tool."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "get_position",
            {"company_id": "company-1", "position_id": "pos-1"},
        )
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["id"] == "pos-1"
        assert data["title"] == "Software Engineer"


@pytest.mark.asyncio
async def test_list_candidates(mock_client):
    """Test list_candidates tool."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "list_candidates",
            {"company_id": "company-1", "position_id": "pos-1"},
        )
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert len(data) == 2
        assert data[0]["id"] == "cand-1"
        assert data[0]["name"] == "Alice Smith"


@pytest.mark.asyncio
async def test_get_candidate(mock_client):
    """Test get_candidate tool."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "get_candidate",
            {
                "company_id": "company-1",
                "position_id": "pos-1",
                "candidate_id": "cand-1",
            },
        )
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["id"] == "cand-1"
        assert data["name"] == "Alice Smith"


@pytest.mark.asyncio
async def test_add_candidate_write_disabled(mock_client):
    """Test add_candidate is blocked when write is disabled."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "add_candidate",
            {
                "company_id": "company-1",
                "position_id": "pos-1",
                "name": "New Candidate",
            },
        )
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "write" in data["error"].lower()
        assert "disabled" in data["error"].lower()


@pytest.mark.asyncio
async def test_add_candidate_write_enabled(mock_client):
    """Test add_candidate works when write is enabled."""
    with patch.dict("os.environ", {"BREEZY_ALLOW_WRITE": "true"}):
        with patch("breezy_mcp.server.get_client", return_value=mock_client):
            result = await call_tool(
                "add_candidate",
                {
                    "company_id": "company-1",
                    "position_id": "pos-1",
                    "name": "New Candidate",
                    "email_address": "new@example.com",
                },
            )
            assert len(result) == 1
            data = json.loads(result[0].text)
            assert data["id"] == "cand-new"
            mock_client.add_candidate.assert_called_once()


@pytest.mark.asyncio
async def test_update_candidate_write_disabled(mock_client):
    """Test update_candidate is blocked when write is disabled."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "update_candidate",
            {
                "company_id": "company-1",
                "position_id": "pos-1",
                "candidate_id": "cand-1",
                "name": "Updated Name",
            },
        )
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "write" in data["error"].lower()
        assert "disabled" in data["error"].lower()


@pytest.mark.asyncio
async def test_update_candidate_write_enabled(mock_client):
    """Test update_candidate works when write is enabled."""
    with patch.dict("os.environ", {"BREEZY_ALLOW_WRITE": "true"}):
        with patch("breezy_mcp.server.get_client", return_value=mock_client):
            result = await call_tool(
                "update_candidate",
                {
                    "company_id": "company-1",
                    "position_id": "pos-1",
                    "candidate_id": "cand-1",
                    "name": "Updated Name",
                },
            )
            assert len(result) == 1
            data = json.loads(result[0].text)
            assert data["id"] == "cand-1"
            mock_client.update_candidate.assert_called_once()


@pytest.mark.asyncio
async def test_move_candidate_stage_write_disabled(mock_client):
    """Test move_candidate_stage is blocked when write is disabled."""
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool(
            "move_candidate_stage",
            {
                "company_id": "company-1",
                "position_id": "pos-1",
                "candidate_id": "cand-1",
                "stage_id": "interview",
            },
        )
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "write" in data["error"].lower()
        assert "disabled" in data["error"].lower()


@pytest.mark.asyncio
async def test_move_candidate_stage_write_enabled(mock_client):
    """Test move_candidate_stage works when write is enabled."""
    with patch.dict("os.environ", {"BREEZY_ALLOW_WRITE": "true"}):
        with patch("breezy_mcp.server.get_client", return_value=mock_client):
            result = await call_tool(
                "move_candidate_stage",
                {
                    "company_id": "company-1",
                    "position_id": "pos-1",
                    "candidate_id": "cand-1",
                    "stage_id": "interview",
                },
            )
            assert len(result) == 1
            data = json.loads(result[0].text)
            assert data["id"] == "cand-1"
            mock_client.move_candidate_stage.assert_called_once()


@pytest.mark.asyncio
async def test_api_error_handling(mock_client):
    """Test that API errors return structured response with status code."""
    mock_client.list_companies = AsyncMock(
        side_effect=BreezyAPIError(status_code=404, body={"message": "Not found"}),
    )
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool("list_companies", {})
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data
        assert "status" in data
        assert data["status"] == 404


@pytest.mark.asyncio
async def test_generic_error_handling(mock_client):
    """Test that generic errors return structured response."""
    mock_client.list_companies = AsyncMock(side_effect=Exception("Unexpected error"))
    with patch("breezy_mcp.server.get_client", return_value=mock_client):
        result = await call_tool("list_companies", {})
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert "error" in data


@pytest.mark.asyncio
async def test_check_write_enabled_true():
    """Test _check_write_enabled returns True when env var is set."""
    with patch.dict("os.environ", {"BREEZY_ALLOW_WRITE": "true"}):
        enabled, message = _check_write_enabled()
        assert enabled is True
        assert message is None


@pytest.mark.asyncio
async def test_check_write_enabled_false():
    """Test _check_write_enabled returns False and message when env var not set."""
    with patch.dict("os.environ", {}, clear=True):
        enabled, message = _check_write_enabled()
        assert enabled is False
        assert message is not None
        assert "write" in message.lower()
        assert "disabled" in message.lower()
        assert "BREEZY_ALLOW_WRITE" in message

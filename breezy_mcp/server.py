"""MCP server for Breezy HR API v3."""

import json
import os
from typing import Any

from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import BreezyClient, BreezyAPIError
from .schemas import (
    ListCompaniesInput,
    ListPositionsInput,
    GetPositionInput,
    ListCandidatesInput,
    GetCandidateInput,
    AddCandidateInput,
    UpdateCandidateInput,
    MoveCandidateStageInput,
)


def get_client() -> BreezyClient:
    """Factory function to create a BreezyClient instance."""
    return BreezyClient()


def _check_write_enabled() -> tuple[bool, str | None]:
    """Check if write operations are enabled via environment variable.
    
    Returns:
        tuple: (is_enabled, error_message). error_message is None if enabled.
    """
    allow_write = os.environ.get("BREEZY_ALLOW_WRITE", "false").lower()
    if allow_write != "true":
        return False, "Write operations are disabled. Set BREEZY_ALLOW_WRITE=true to enable write operations."
    return True, None


async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Call a tool by name with the given arguments.
    
    Args:
        name: The name of the tool to call.
        arguments: The arguments to pass to the tool.
    
    Returns:
        list[TextContent]: The result of the tool call.
    """
    client = get_client()
    
    try:
        if name == "list_companies":
            result = await client.list_companies()
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "list_positions":
            input_data = ListPositionsInput(**arguments)
            result = await client.list_positions(
                company_id=input_data.company_id,
                state=input_data.state,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "get_position":
            input_data = GetPositionInput(**arguments)
            result = await client.get_position(
                company_id=input_data.company_id,
                position_id=input_data.position_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "list_candidates":
            input_data = ListCandidatesInput(**arguments)
            result = await client.list_candidates(
                company_id=input_data.company_id,
                position_id=input_data.position_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "get_candidate":
            input_data = GetCandidateInput(**arguments)
            result = await client.get_candidate(
                company_id=input_data.company_id,
                position_id=input_data.position_id,
                candidate_id=input_data.candidate_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "add_candidate":
            is_enabled, error_msg = _check_write_enabled()
            if not is_enabled:
                return [TextContent(type="text", text=json.dumps({"error": error_msg}))]
            input_data = AddCandidateInput(**arguments)
            result = await client.add_candidate(
                company_id=input_data.company_id,
                position_id=input_data.position_id,
                name=input_data.name,
                email_address=input_data.email_address,
                headline=input_data.headline,
                summary=input_data.summary,
                tags=input_data.tags,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "update_candidate":
            is_enabled, error_msg = _check_write_enabled()
            if not is_enabled:
                return [TextContent(type="text", text=json.dumps({"error": error_msg}))]
            input_data = UpdateCandidateInput(**arguments)
            result = await client.update_candidate(
                company_id=input_data.company_id,
                position_id=input_data.position_id,
                candidate_id=input_data.candidate_id,
                name=input_data.name,
                email_address=input_data.email_address,
                summary=input_data.summary,
                tags=input_data.tags,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        elif name == "move_candidate_stage":
            is_enabled, error_msg = _check_write_enabled()
            if not is_enabled:
                return [TextContent(type="text", text=json.dumps({"error": error_msg}))]
            input_data = MoveCandidateStageInput(**arguments)
            result = await client.move_candidate_stage(
                company_id=input_data.company_id,
                position_id=input_data.position_id,
                candidate_id=input_data.candidate_id,
                stage_id=input_data.stage_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]
        
        else:
            return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]
    
    except BreezyAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e), "status": e.status_code}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def list_tools() -> list[Tool]:
    """Return the list of available tools."""
    return [
        Tool(
            name="list_companies",
            description="List all companies accessible to the authenticated user. Returns company details including ID, name, and settings.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="list_positions",
            description="List all positions (job listings) for a company. Filter by state to get published, draft, or archived positions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "state": {
                        "type": "string",
                        "description": "Filter positions by state",
                        "default": "published",
                        "enum": ["published", "draft", "archived"],
                    },
                },
                "required": ["company_id"],
            },
        ),
        Tool(
            name="get_position",
            description="Get detailed information about a specific position including description, requirements, and pipeline stages.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "position_id": {
                        "type": "string",
                        "description": "The unique identifier of the position",
                    },
                },
                "required": ["company_id", "position_id"],
            },
        ),
        Tool(
            name="list_candidates",
            description="List all candidates for a specific position. Returns candidate summaries with their current pipeline stage.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "position_id": {
                        "type": "string",
                        "description": "The unique identifier of the position",
                    },
                },
                "required": ["company_id", "position_id"],
            },
        ),
        Tool(
            name="get_candidate",
            description="Get detailed information about a specific candidate including their resume, notes, and activity history.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "position_id": {
                        "type": "string",
                        "description": "The unique identifier of the position",
                    },
                    "candidate_id": {
                        "type": "string",
                        "description": "The unique identifier of the candidate",
                    },
                },
                "required": ["company_id", "position_id", "candidate_id"],
            },
        ),
        Tool(
            name="add_candidate",
            description="Add a new candidate to a position. Requires BREEZY_ALLOW_WRITE=true environment variable.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "position_id": {
                        "type": "string",
                        "description": "The unique identifier of the position",
                    },
                    "name": {
                        "type": "string",
                        "description": "Full name of the candidate",
                    },
                    "email_address": {
                        "type": "string",
                        "description": "Email address of the candidate",
                    },
                    "headline": {
                        "type": "string",
                        "description": "Professional headline or title",
                    },
                    "summary": {
                        "type": "string",
                        "description": "Brief summary or notes about the candidate",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Tags to associate with the candidate",
                    },
                },
                "required": ["company_id", "position_id", "name"],
            },
        ),
        Tool(
            name="update_candidate",
            description="Update an existing candidate's information. Requires BREEZY_ALLOW_WRITE=true environment variable.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "position_id": {
                        "type": "string",
                        "description": "The unique identifier of the position",
                    },
                    "candidate_id": {
                        "type": "string",
                        "description": "The unique identifier of the candidate",
                    },
                    "name": {
                        "type": "string",
                        "description": "Updated full name of the candidate",
                    },
                    "email_address": {
                        "type": "string",
                        "description": "Updated email address of the candidate",
                    },
                    "summary": {
                        "type": "string",
                        "description": "Updated summary or notes about the candidate",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Updated tags for the candidate",
                    },
                },
                "required": ["company_id", "position_id", "candidate_id"],
            },
        ),
        Tool(
            name="move_candidate_stage",
            description="Move a candidate to a different pipeline stage. Requires BREEZY_ALLOW_WRITE=true environment variable.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "The unique identifier of the company",
                    },
                    "position_id": {
                        "type": "string",
                        "description": "The unique identifier of the position",
                    },
                    "candidate_id": {
                        "type": "string",
                        "description": "The unique identifier of the candidate",
                    },
                    "stage_id": {
                        "type": "string",
                        "description": "The unique identifier of the target pipeline stage",
                    },
                },
                "required": ["company_id", "position_id", "candidate_id", "stage_id"],
            },
        ),
    ]


async def main() -> None:
    """Main entry point for the MCP server."""
    server = StdioServer()
    
    @server.list_tools()
    async def handle_list_tools() -> list[Tool]:
        return await list_tools()
    
    @server.call_tool()
    async def handle_call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        return await call_tool(name, arguments)
    
    await server.run()


def main_sync() -> None:
    """Synchronous wrapper for main entry point."""
    import asyncio
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()

"""Pydantic input schemas for Breezy HR MCP server tools."""

from pydantic import BaseModel


class ListCompaniesInput(BaseModel):
    """Input for list_companies tool. No parameters required."""
    pass


class ListPositionsInput(BaseModel):
    """Input for list_positions tool."""
    company_id: str
    state: str = "published"


class GetPositionInput(BaseModel):
    """Input for get_position tool."""
    company_id: str
    position_id: str


class ListCandidatesInput(BaseModel):
    """Input for list_candidates tool."""
    company_id: str
    position_id: str


class GetCandidateInput(BaseModel):
    """Input for get_candidate tool."""
    company_id: str
    position_id: str
    candidate_id: str


class AddCandidateInput(BaseModel):
    """Input for add_candidate tool (write operation)."""
    company_id: str
    position_id: str
    name: str
    email_address: str | None = None
    headline: str | None = None
    summary: str | None = None
    tags: list[str] | None = None


class UpdateCandidateInput(BaseModel):
    """Input for update_candidate tool (write operation)."""
    company_id: str
    position_id: str
    candidate_id: str
    name: str | None = None
    email_address: str | None = None
    summary: str | None = None
    tags: list[str] | None = None


class MoveCandidateStageInput(BaseModel):
    """Input for move_candidate_stage tool (write operation)."""
    company_id: str
    position_id: str
    candidate_id: str
    stage_id: str

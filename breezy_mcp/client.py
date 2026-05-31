import os
import httpx
from typing import Any


class BreezyAPIError(Exception):
    """Exception raised for Breezy API errors."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Breezy API error {status_code}: {body}")


class BreezyClient:
    """Async client for the Breezy HR API v3."""

    def __init__(
        self,
        email: str | None = None,
        password: str | None = None,
        access_token: str | None = None,
        api_base: str | None = None,
    ):
        self.email = email or os.getenv("BREEZY_EMAIL")
        self.password = password or os.getenv("BREEZY_PASSWORD")
        self._access_token = access_token or os.getenv("BREEZY_ACCESS_TOKEN")
        self.api_base = api_base or os.getenv("BREEZY_API_BASE", "https://api.breezy.hr/v3")
        self._client = httpx.AsyncClient(timeout=60.0)
        self._token_cached = self._access_token is not None

    async def _ensure_token(self) -> str:
        """Ensure we have a valid access token."""
        if self._access_token:
            return self._access_token

        if not self.email or not self.password:
            raise ValueError("Email and password required for sign-in")

        response = await self._client.post(
            f"{self.api_base}/signin",
            json={"email": self.email, "password": self.password},
        )
        if response.status_code != 200:
            raise BreezyAPIError(response.status_code, response.text)

        data = response.json()
        self._access_token = data["access_token"]
        self._token_cached = True
        return self._access_token

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make an authenticated request to the Breezy API."""
        token = await self._ensure_token()
        headers = {"Authorization": token}

        response = await self._client.request(
            method,
            f"{self.api_base}{path}",
            params=params,
            json=json,
            headers=headers,
        )

        if response.status_code == 401 and not self._token_cached:
            self._access_token = None
            token = await self._ensure_token()
            headers = {"Authorization": token}
            response = await self._client.request(
                method,
                f"{self.api_base}{path}",
                params=params,
                json=json,
                headers=headers,
            )

        if response.status_code >= 400:
            raise BreezyAPIError(response.status_code, response.text)

        return response.json()

    async def list_companies(self) -> dict[str, Any]:
        """List all companies the user has access to."""
        return await self._request("GET", "/companies")

    async def list_positions(
        self,
        company_id: str,
        state: str = "published",
    ) -> dict[str, Any]:
        """List positions for a company."""
        return await self._request(
            "GET",
            f"/company/{company_id}/positions",
            params={"state": state},
        )

    async def get_position(
        self,
        company_id: str,
        position_id: str,
    ) -> dict[str, Any]:
        """Get a specific position."""
        return await self._request(
            "GET",
            f"/company/{company_id}/position/{position_id}",
        )

    async def list_candidates(
        self,
        company_id: str,
        position_id: str,
    ) -> dict[str, Any]:
        """List candidates for a position."""
        return await self._request(
            "GET",
            f"/company/{company_id}/position/{position_id}/candidates",
        )

    async def get_candidate(
        self,
        company_id: str,
        position_id: str,
        candidate_id: str,
    ) -> dict[str, Any]:
        """Get a specific candidate."""
        return await self._request(
            "GET",
            f"/company/{company_id}/position/{position_id}/candidate/{candidate_id}",
        )

    async def add_candidate(
        self,
        company_id: str,
        position_id: str,
        name: str,
        email_address: str | None = None,
        headline: str | None = None,
        summary: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Add a new candidate to a position."""
        body: dict[str, Any] = {"name": name}
        if email_address is not None:
            body["email_address"] = email_address
        if headline is not None:
            body["headline"] = headline
        if summary is not None:
            body["summary"] = summary
        if tags is not None:
            body["tags"] = tags
        return await self._request(
            "POST",
            f"/company/{company_id}/position/{position_id}/candidates",
            json=body,
        )

    async def update_candidate(
        self,
        company_id: str,
        position_id: str,
        candidate_id: str,
        name: str | None = None,
        email_address: str | None = None,
        summary: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """Update an existing candidate."""
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if email_address is not None:
            body["email_address"] = email_address
        if summary is not None:
            body["summary"] = summary
        if tags is not None:
            body["tags"] = tags
        return await self._request(
            "PUT",
            f"/company/{company_id}/position/{position_id}/candidate/{candidate_id}",
            json=body,
        )

    async def move_candidate_stage(
        self,
        company_id: str,
        position_id: str,
        candidate_id: str,
        stage_id: str,
    ) -> dict[str, Any]:
        """Move a candidate to a different pipeline stage."""
        return await self._request(
            "PUT",
            f"/company/{company_id}/position/{position_id}/candidate/{candidate_id}/stage",
            json={"stage_id": stage_id},
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

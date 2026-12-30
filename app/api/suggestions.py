import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Request, Response, status

from app.api.deps import QuotaServiceDep, SuggestionServiceDep
from app.core.config import get_settings
from app.llm.client import LLMError
from app.schemas.suggestion import SuggestionRequest, SuggestionResponse
from app.services.quota_service import QuotaExceeded
from ipaddress import ip_address, ip_network

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/suggestions", tags=["suggestions"])

REMAINING_HEADER = "X-Quota-Remaining"


def client_ip(request: Request) -> str:
    header = get_settings().client_ip_header
    value = request.headers.get(header) if header else None
    if value is None:
        value = request.client.host if request.client else "unknown"
    try:
        ip = ip_address(value)
    except ValueError:
        return value
    if ip.version == 6:
        # One IPv6 user owns a whole /64 block, so the block counts as one address.
        return str(ip_network((ip, 64), strict=False))
    return value

@router.post("")
def suggest_habits(
    service: SuggestionServiceDep,
    quota: QuotaServiceDep,
    http_request: Request,
    response: Response,
    install_id: Annotated[UUID, Header(alias="X-Install-ID")],
    request: SuggestionRequest | None = None,
) -> SuggestionResponse:
    ip = client_ip(http_request)
    try:
        ticket = quota.consume(str(install_id), ip)
    except QuotaExceeded:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily limit reached. Please try again tomorrow.",
            headers={REMAINING_HEADER: "0"},
        ) from None

    try:
        result = service.suggest(request or SuggestionRequest())
    except LLMError as e:
        quota.refund(ticket)
        # LLMError messages hold no user data or model output, see app/llm.
        logger.error("Suggestion request failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Suggestions are temporarily unavailable. Please try again later.",
        ) from None

    remaining = ticket.remaining
    if result.support_message:
        quota.refund(ticket)
        remaining += 1

    response.headers[REMAINING_HEADER] = str(remaining)
    return result

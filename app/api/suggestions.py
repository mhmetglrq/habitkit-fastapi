import logging

from fastapi import APIRouter, HTTPException, status

from app.api.deps import SuggestionServiceDep
from app.llm.client import LLMError
from app.schemas.suggestion import SuggestionRequest, SuggestionResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.post("")
def suggest_habits(
    service: SuggestionServiceDep,
    request: SuggestionRequest | None = None,
) -> SuggestionResponse:
    try:
        return service.suggest(request or SuggestionRequest())
    except LLMError as e:
        # LLMError messages hold no user data or model output, see app/llm.
        logger.error("Suggestion request failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Suggestions are temporarily unavailable. Please try again later.",
        ) from None

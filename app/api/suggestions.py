from fastapi import APIRouter, HTTPException, status

from app.api.deps import SuggestionServiceDep, UserIdDep
from app.llm.client import LLMError
from app.schemas.suggestion import SuggestionRequest, SuggestionResponse

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.post("/suggestions", response_model=SuggestionResponse)
def suggest_habits(
    service: SuggestionServiceDep,
    user_id: UserIdDep,
    request: SuggestionRequest | None = None,
):
    try:
        return service.suggest(user_id, request or SuggestionRequest())
    except LLMError as e:
        # 503 Service Unavailable, LLM service is unavailable or failed to generate suggestions
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e)
        )

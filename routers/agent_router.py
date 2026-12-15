from collections.abc import Callable

from fastapi import APIRouter
from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)


def create_agent_router(
    answer_question: Callable[[str], str]
) -> APIRouter:
    router = APIRouter()

    @router.post("/ask")
    def ask_question(request: QuestionRequest) -> dict[str, str]:
        answer = answer_question(request.question)
        return {"question": request.question, "answer": answer}

    return router

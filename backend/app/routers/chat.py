
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.models import User
from app.services.auth_dependencies import get_current_user
from app.services.rag_service import ask_knowledge_base

router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)


class ChatRequest(BaseModel):
    question: str


@router.post("/ask")
def ask_question(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):

    try:
        result = ask_knowledge_base(request.question)

        return {
            "success": True,
            "question": request.question,
            "answer": result["answer"],
            "sources": result["sources"],
            "user": {
                "id": current_user.id,
                "email": current_user.email,
                "role": current_user.role
            }
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate answer: {str(error)}"
        )

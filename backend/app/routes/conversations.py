import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from ..provider_errors import get_error_code, get_log_message
from ..rag import answer_question

router = APIRouter(prefix="/api/conversations")
logger = logging.getLogger(__name__)


class NewConversation(BaseModel):
    title: str = Field(min_length=1, max_length=80)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_ids: list[str] = Field(min_length=1, max_length=500)

    @field_validator("question")
    @classmethod
    def question_is_not_blank(cls, question: str) -> str:
        if not question.strip():
            raise ValueError("Enter a question.")
        return question.strip()


def check_conversation(request: Request, conversation_id: str):
    if not request.app.state.db.conversation_exists(conversation_id):
        raise HTTPException(404, "Conversation not found.")


@router.get("")
def list_conversations(request: Request):
    return request.app.state.db.list_conversations()


@router.post("", status_code=201)
def create_conversation(request: Request, body: NewConversation):
    return request.app.state.db.create_conversation(body.title)


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(request: Request, conversation_id: str):
    check_conversation(request, conversation_id)
    request.app.state.db.delete_conversation(conversation_id)


@router.get("/{conversation_id}/messages")
def list_messages(request: Request, conversation_id: str):
    check_conversation(request, conversation_id)
    return request.app.state.db.list_messages(conversation_id)


@router.post("/{conversation_id}/messages")
def ask_question(request: Request, conversation_id: str, body: Question):
    state = request.app.state
    check_conversation(request, conversation_id)

    # Only search documents indexed with the current embedding model.
    selected_ids = set(body.document_ids)
    documents = [
        document
        for document in state.db.list_documents()
        if document["id"] in selected_ids
        and document["embedding_id"] == state.embedder.identifier
    ]
    if len(documents) < len(selected_ids):
        raise HTTPException(422, "A selected document is missing or must be reindexed.")

    messages = state.db.list_messages(conversation_id)
    try:
        answer = answer_question(
            body.question, messages, documents, state.store, state.llm, state.settings
        )
    except Exception as error:
        # Provider errors can contain document text, so only log the error type.
        logger.error("Answering failed: %s", get_log_message(error))
        raise HTTPException(502, get_error_code(error)) from error

    answer["provider"] = state.llm.name
    state.db.save_exchange(conversation_id, body.question, answer)
    return answer

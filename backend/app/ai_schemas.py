"""The JSON formats that the LLM must use for its replies."""

from typing import Literal

from pydantic import BaseModel


class Citation(BaseModel):
    source: int
    quote: str


class Statement(BaseModel):
    text: str
    citations: list[Citation]


class QuestionPlan(BaseModel):
    kind: Literal["conversation", "documents"]
    reply: str
    queries: list[str]
    whole_document: bool
    document_numbers: list[int]


class Answer(BaseModel):
    evidence: Literal["full", "partial", "none"]
    statements: list[Statement]


class Overview(BaseModel):
    summary: list[Statement]
    key_points: list[Statement]
    suggested_questions: list[str]

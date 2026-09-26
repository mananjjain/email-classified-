"""
Pydantic Schemas for Structured AI Output.
Enforces typed, validated classification results from the LangChain LLM pipeline.
"""

from typing import Literal
from pydantic import BaseModel, Field


class EmailClassification(BaseModel):
    """
    Structured classification result for an incoming email.
    """
    category: Literal["IMPORTANT", "NOT_IMPORTANT"] = Field(
        description="The classification category: exactly 'IMPORTANT' or 'NOT_IMPORTANT'."
    )
    priority: Literal["HIGH", "LOW"] = Field(
        description="Priority assessment: 'HIGH' for critical, actionable, deadline-driven, or security/financial emails; 'LOW' otherwise."
    )
    reason: str = Field(
        description="Short, concise explanation (1-2 sentences) justifying the category and priority."
    )

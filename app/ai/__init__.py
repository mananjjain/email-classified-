"""
AI & LangChain Orchestration Module.
Contains Pydantic schema, prompt templates, and the Ollama classification pipeline.
"""

from .schemas import EmailClassification
from .prompt import EMAIL_CLASSIFICATION_PROMPT
from .classifier import EmailClassifier

__all__ = [
    "EmailClassification",
    "EMAIL_CLASSIFICATION_PROMPT",
    "EmailClassifier",
]

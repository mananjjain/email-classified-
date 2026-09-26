"""
Email Classifier module using LangChain and Ollama (Qwen3).
Handles prompt construction, LLM invocation, and structured output parsing.
"""

import json
import re
import urllib.request
from typing import Optional, Any
from langchain_ollama import ChatOllama
from langchain_core.output_parsers import PydanticOutputParser

from app.config import OLLAMA_MODEL, OLLAMA_BASE_URL
from app.ai.schemas import EmailClassification
from app.ai.prompt import EMAIL_CLASSIFICATION_PROMPT


class ClassificationError(Exception):
    """Exception raised when email classification fails."""
    pass


class EmailClassifier:
    """
    Orchestrates email classification using LangChain and local Ollama model.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.0
    ):
        self.model = model or OLLAMA_MODEL
        self.base_url = base_url or OLLAMA_BASE_URL
        self.temperature = temperature
        
        # Initialize LangChain ChatOllama with memory-efficient parameters
        self.llm = ChatOllama(
            model=self.model,
            base_url=self.base_url,
            temperature=self.temperature,
            num_predict=512,   # Enough tokens for full JSON structured output
            num_ctx=1024,      # Minimal context to reduce RAM footprint
            keep_alive="10m",  # Keep model warm but free memory sooner
        )
        
        # Set up structured output chain
        self.parser = PydanticOutputParser(pydantic_object=EmailClassification)
        self.structured_llm = self.llm.with_structured_output(EmailClassification)
        self.chain = EMAIL_CLASSIFICATION_PROMPT | self.structured_llm

    @staticmethod
    def check_ollama_status(base_url: Optional[str] = None) -> dict[str, Any]:
        """
        Pings Ollama server and lists loaded models to check availability.
        """
        url = base_url or OLLAMA_BASE_URL
        endpoint = f"{url.rstrip('/')}/api/tags"
        try:
            req = urllib.request.Request(endpoint, headers={"User-Agent": "AIEmailClassifier/1.0"})
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name") for m in data.get("models", [])]
                    return {
                        "available": True,
                        "models": models,
                        "error": None
                    }
                return {
                    "available": False,
                    "models": [],
                    "error": f"Ollama returned HTTP status {resp.status}"
                }
        except Exception as exc:
            return {
                "available": False,
                "models": [],
                "error": f"Could not connect to Ollama at {url}: {exc}"
            }

    def _fallback_parse(self, raw_text: str) -> Optional[EmailClassification]:
        """
        Fallback parser if with_structured_output encounters raw text or markdown block.
        """
        try:
            # Try finding JSON block inside text
            match = re.search(r"\{.*\}", raw_text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                return EmailClassification(**data)
        except Exception:
            pass

        # Heuristic fallback based on keywords if JSON extraction fails
        text_upper = raw_text.upper()
        if "NOT_IMPORTANT" in text_upper or "NOT IMPORTANT" in text_upper:
            category = "NOT_IMPORTANT"
            priority = "LOW"
        elif "IMPORTANT" in text_upper:
            category = "IMPORTANT"
            priority = "HIGH" if "HIGH" in text_upper else "LOW"
        else:
            category = "NOT_IMPORTANT"
            priority = "LOW"

        return EmailClassification(
            category=category,
            priority=priority,
            reason=raw_text.strip()[:200] or "Classified by AI model."
        )

    def classify_email(self, email_data: dict[str, Any]) -> EmailClassification:
        """
        Executes LangChain classification on the given email dictionary.
        Optimized for high-speed inference.
        """
        raw_body = email_data.get("body") or "(Empty Body)"
        # Trim body to first 400 chars to keep token count low and avoid OOM
        llm_body = raw_body[:400] if len(raw_body) > 400 else raw_body

        input_vars = {
            "sender": email_data.get("sender") or "Unknown Sender",
            "subject": email_data.get("subject") or "(No Subject)",
            "date": email_data.get("date") or "Unknown Date",
            "body": llm_body,
        }

        try:
            result = self.chain.invoke(input_vars)
            
            # If result is already a Pydantic model
            if isinstance(result, EmailClassification):
                return result
            
            # If result is a dict
            if isinstance(result, dict):
                return EmailClassification(**result)
            
            # If result is a string or AIMessage
            raw_content = getattr(result, "content", str(result))
            parsed = self._fallback_parse(raw_content)
            if parsed:
                return parsed

            raise ClassificationError(f"Unexpected response format from LLM: {result}")
        except Exception as exc:
            err_str = str(exc)
            
            # Check for memory constraint error — cascade through smaller models
            if "requires more system memory" in err_str:
                fallback_models = []
                if self.model != "qwen2.5:1.5b":
                    fallback_models.append("qwen2.5:1.5b")
                if self.model != "qwen2.5:0.5b":
                    fallback_models.append("qwen2.5:0.5b")
                
                for fallback_model in fallback_models:
                    try:
                        self.model = fallback_model
                        self.llm = ChatOllama(
                            model=self.model,
                            base_url=self.base_url,
                            temperature=self.temperature,
                            num_predict=512,
                            num_ctx=1024,
                        )
                        self.structured_llm = self.llm.with_structured_output(EmailClassification)
                        self.chain = EMAIL_CLASSIFICATION_PROMPT | self.structured_llm
                        result = self.chain.invoke(input_vars)
                        if isinstance(result, EmailClassification):
                            return result
                        if isinstance(result, dict):
                            return EmailClassification(**result)
                        break  # If we got a result, stop trying
                    except Exception as fallback_exc:
                        if "requires more system memory" not in str(fallback_exc):
                            break  # Different error, stop cascade

            # Check if it was an Ollama connection error
            if "Connection refused" in err_str or "Failed to establish a new connection" in err_str:
                raise ClassificationError(
                    f"Failed to reach Ollama at {self.base_url}. Ensure Ollama is running ('ollama serve')."
                ) from exc
            
            # Try manual invocation fallback through direct prompt formatting
            try:
                formatted_prompt = EMAIL_CLASSIFICATION_PROMPT.format_messages(**input_vars)
                raw_response = self.llm.invoke(formatted_prompt)
                fallback_parsed = self._fallback_parse(raw_response.content)
                if fallback_parsed:
                    return fallback_parsed
            except Exception:
                pass

            raise ClassificationError(f"Error classifying email '{input_vars['subject']}': {exc}") from exc

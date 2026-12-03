"""
IBM watsonx.ai Granite client.

Provides:
- Text generation via IBM Granite LLM
- Embedding generation via Granite Embedding model
- Graceful fallback / demo mode when credentials are absent
"""
from __future__ import annotations

import json
import time
from typing import Any, AsyncGenerator, Optional
import structlog

from app.core.config import settings

log = structlog.get_logger()

# --------------------------------------------------------------------------- #
# Lazy imports — only fail at call-time if SDK not installed                   #
# --------------------------------------------------------------------------- #
_watsonx_client: Any = None
_embed_client: Any = None


def _get_watsonx_client():
    global _watsonx_client
    if _watsonx_client is not None:
        return _watsonx_client

    if not settings.watsonx_configured:
        return None

    try:
        from ibm_watsonx_ai import APIClient, Credentials
        creds = Credentials(
            url=settings.ibm_watsonx_url,
            api_key=settings.ibm_watsonx_api_key,
        )
        _watsonx_client = APIClient(credentials=creds, project_id=settings.ibm_watsonx_project_id)
        log.info("watsonx.ai client initialized")
        return _watsonx_client
    except Exception as exc:
        log.warning("Failed to initialize watsonx.ai client", error=str(exc))
        return None


# --------------------------------------------------------------------------- #
# Text Generation                                                               #
# --------------------------------------------------------------------------- #

GENERATION_PARAMS_DEFAULT = {
    "max_new_tokens": 1024,
    "temperature": 0.3,
    "top_p": 0.9,
    "repetition_penalty": 1.1,
}


def generate_text(prompt: str, params: Optional[dict] = None) -> str:
    """
    Generate text using IBM Granite via watsonx.ai.
    Falls back to a clearly-labelled demo response when not configured.
    """
    client = _get_watsonx_client()

    if client is None:
        log.warning("watsonx.ai not configured — returning demo response")
        return _demo_response(prompt)

    try:
        from ibm_watsonx_ai.foundation_models import ModelInference
        model = ModelInference(
            model_id=settings.ibm_granite_model_id,
            api_client=client,
        )
        gen_params = {**GENERATION_PARAMS_DEFAULT, **(params or {})}
        result = model.generate_text(prompt=prompt, params=gen_params)
        return result
    except Exception as exc:
        log.error("Granite generation failed", error=str(exc))
        return f"[Error: Unable to generate response — {exc}]"


async def generate_text_async(prompt: str, params: Optional[dict] = None) -> str:
    """Async wrapper around synchronous Granite call."""
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, generate_text, prompt, params)


async def stream_text(prompt: str, params: Optional[dict] = None) -> AsyncGenerator[str, None]:
    """
    Stream tokens from Granite. Yields text chunks.
    Falls back to yielding the full demo response in one chunk.
    """
    client = _get_watsonx_client()

    if client is None:
        demo = _demo_response(prompt)
        # Simulate streaming for the demo
        words = demo.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
        return

    try:
        from ibm_watsonx_ai.foundation_models import ModelInference
        model = ModelInference(
            model_id=settings.ibm_granite_model_id,
            api_client=client,
        )
        gen_params = {**GENERATION_PARAMS_DEFAULT, **(params or {})}
        gen_params["max_new_tokens"] = params.get("max_new_tokens", 1024) if params else 1024

        for chunk in model.generate_text_stream(prompt=prompt, params=gen_params):
            yield chunk
    except Exception as exc:
        log.error("Granite stream failed", error=str(exc))
        yield f"[Stream error: {exc}]"


# --------------------------------------------------------------------------- #
# Embeddings                                                                    #
# --------------------------------------------------------------------------- #

def get_embedding(text: str) -> list[float]:
    """
    Generate an embedding vector using watsonx.ai.
    Falls back to sentence-transformers locally when not configured.
    """
    client = _get_watsonx_client()

    if client is None:
        return _local_embedding(text)

    try:
        from ibm_watsonx_ai.foundation_models import Embeddings
        from ibm_watsonx_ai.metanames import EmbedTextParamsMetaNames as EmbedParams

        embed_params = {EmbedParams.TRUNCATE_INPUT_TOKENS: 512}
        embedding = Embeddings(
            model_id="ibm/slate-125m-english-rtrvr",
            params=embed_params,
            credentials={
                "url": settings.ibm_watsonx_url,
                "apikey": settings.ibm_watsonx_api_key,
            },
            project_id=settings.ibm_watsonx_project_id,
        )
        result = embedding.embed_query(text)
        return result
    except Exception as exc:
        log.warning("Granite embedding failed, using local fallback", error=str(exc))
        return _local_embedding(text)


_local_model = None


def _local_embedding(text: str) -> list[float]:
    """Use sentence-transformers as fallback embedding."""
    global _local_model
    try:
        from sentence_transformers import SentenceTransformer
        if _local_model is None:
            _local_model = SentenceTransformer("all-MiniLM-L6-v2")
        return _local_model.encode(text).tolist()
    except Exception as exc:
        log.error("Local embedding also failed", error=str(exc))
        return [0.0] * 384


# --------------------------------------------------------------------------- #
# Demo mode                                                                     #
# --------------------------------------------------------------------------- #

def _demo_response(prompt: str) -> str:
    """Return a clearly-labelled demo response when IBM credentials are absent."""
    return (
        "[DEMO MODE — IBM watsonx.ai credentials not configured]\n\n"
        "To enable real AI responses:\n"
        "1. Set IBM_WATSONX_API_KEY in your .env file\n"
        "2. Set IBM_WATSONX_PROJECT_ID in your .env file\n"
        "3. Set IBM_WATSONX_URL (default: https://us-south.ml.cloud.ibm.com)\n\n"
        f"Your question was: {prompt[:200]}...\n\n"
        "Example nutrition facts (demo):\n"
        "- 2 idlis (~60g each): ~150 kcal, 5g protein, 30g carbs\n"
        "- 1 bowl sambar (~200ml): ~80 kcal, 4g protein, 12g carbs\n"
        "- 1 banana (~120g): ~105 kcal, 1.3g protein, 27g carbs\n"
    )


def get_integration_status() -> dict:
    """Return integration status for health-check endpoint."""
    return {
        "watsonx_configured": settings.watsonx_configured,
        "cloudant_configured": settings.cloudant_configured,
        "usda_configured": settings.usda_configured,
        "granite_model_id": settings.ibm_granite_model_id,
        "demo_mode": not settings.watsonx_configured,
    }

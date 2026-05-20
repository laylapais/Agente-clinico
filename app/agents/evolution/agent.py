"""Clinical evolution analysis — natural language generation only.

The LLM never performs calculations; all scores and evidence come from heuristics.py.
"""

import time

import app.agents.evolution.tools  # noqa: F401  — registers tools on import
from app.agents.evolution.prompts import SYSTEM_PROMPT, build_user_prompt
from app.agents.evolution.schemas import AgentResponse, PatientContext
from app.core.exceptions.handlers import LLMError
from app.core.logging.logger import get_logger
from app.infrastructure.llm.client import llm_complete
from app.infrastructure.llm.registry import get_tools

logger = get_logger(__name__)


async def run_analysis(context: PatientContext, model: str) -> AgentResponse:
    """Runs the LLM analysis for a patient context.

    Raises LLMError on any failure so the service layer can map it to 503.
    """
    user_prompt = build_user_prompt(context)
    start = time.monotonic()

    try:
        result = await llm_complete(
            model=model,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_format=AgentResponse,
            tools=get_tools(),
        )
        elapsed = time.monotonic() - start
        logger.info(
            "llm_analysis_complete",
            patient_id=context.patient_id,
            elapsed_ms=round(elapsed * 1000),
            model=model,
        )
        return result  # type: ignore[return-value]
    except Exception as exc:
        elapsed = time.monotonic() - start
        logger.error(
            "llm_analysis_failed",
            patient_id=context.patient_id,
            elapsed_ms=round(elapsed * 1000),
            error=str(exc),
        )
        raise LLMError(f"Falha na análise LLM: {exc}") from exc

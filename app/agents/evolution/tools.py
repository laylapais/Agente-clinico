"""Clinical tools available to the LLM agent.

To add a new tool: define an async function decorated with @tool.
The schema is generated automatically from type hints.
"""

from app.infrastructure.llm.registry import tool

NEGATIVE_TERMS: list[str] = [
    "piora",
    "dor intensa",
    "edema",
    "limitação funcional",
    "incapacidade",
    "agravamento",
    "piora funcional",
    "dor severa",
    "edema persistente",
    "deterioração",
    "recidiva",
    "exacerbação",
]

POSITIVE_TERMS: list[str] = [
    "melhora",
    "evolução satisfatória",
    "alta",
    "estabilidade",
    "redução da dor",
    "recuperação",
    "melhora funcional",
    "sem queixas",
    "assintomático",
    "remissão",
]


def extract_clinical_terms(texts: list[str], term_list: list[str]) -> list[str]:
    found: set[str] = set()
    for text in texts:
        lower_text = text.lower()
        for term in term_list:
            if term.lower() in lower_text:
                found.add(term)
    return list(found)


@tool(description="Verifica se um termo clínico é considerado negativo (sinal de piora).")
async def classify_term(term: str) -> str:
    term_lower = term.lower()
    if any(t.lower() in term_lower for t in NEGATIVE_TERMS):
        return f"'{term}' é um termo negativo — indica piora clínica."
    if any(t.lower() in term_lower for t in POSITIVE_TERMS):
        return f"'{term}' é um termo positivo — indica melhora clínica."
    return f"'{term}' não está classificado como positivo ou negativo."


@tool(description="Interpreta o score de heurística clínica (0.0 a 1.0) em linguagem natural.")
async def interpret_score(score: float) -> str:
    if score >= 0.7:
        return f"Score {score:.2f}: agravamento severo — intervenção urgente recomendada."
    if score >= 0.4:
        return f"Score {score:.2f}: piora moderada — monitoramento intensivo indicado."
    if score >= 0.2:
        return f"Score {score:.2f}: leve instabilidade — acompanhamento de rotina suficiente."
    return f"Score {score:.2f}: quadro estável — sem sinais de agravamento."

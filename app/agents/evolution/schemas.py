from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    patient_id: str = Field(..., min_length=1, max_length=20, description="Código externo do paciente")
    question: str = Field(..., min_length=5, max_length=500, description="Pergunta clínica em linguagem natural")
    model: str = Field(default="gpt-4o", description="Modelo LiteLLM (ex: 'gpt-4o', 'anthropic/claude-sonnet-4-6', 'gemini/gemini-2.0-flash').")


class EvidenceData(BaseModel):
    recent_visits: int = Field(..., description="Número de visitas nos últimos N dias")
    avg_interval_days: float = Field(..., description="Intervalo médio entre visitas em dias")
    detected_terms: list[str] = Field(default_factory=list, description="Termos clínicos detectados")


class AnalyzeResponse(BaseModel):
    answer: str = Field(..., description="Resposta em linguagem natural gerada pelo LLM")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Score de confiança calculado pelas heurísticas")
    explanation: list[str] = Field(default_factory=list, description="Justificativas em linguagem natural")
    evidence: EvidenceData


class HeuristicResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0)
    explanations: list[str]
    recent_visits: int
    avg_interval_days: float


class PatientContext(BaseModel):
    patient_id: str
    question: str
    total_visits: int
    recent_visits: int
    avg_interval_days: float
    historical_avg_interval: float
    recent_frequency: float
    historical_frequency: float
    detected_terms: list[str]
    heuristic_score: float
    recent_evolution_texts: list[str]


class AgentResponse(BaseModel):
    """Typed response from the LLM — only natural language, no calculations."""

    answer: str = Field(..., description="Resposta contextual em linguagem natural")

# Agente Clínico Analítico

> API REST baseada em FastAPI + PydanticAI + GPT-4o para análise de evolução clínica de pacientes.

## Visão Geral

O sistema analisa a evolução clínica de pacientes aplicando heurísticas determinísticas no backend Python e utilizando um LLM apenas para geração de linguagem natural contextualizada. O LLM nunca realiza cálculos — toda inferência determinística fica no backend.

## Arquitetura

```mermaid
graph TB
    Client-->|POST /api/v1/agent/analyze|API
    API-->|AnalyzeRequest|Service
    Service-->|cache hit|Redis
    Service-->|cache miss|Orchestrator
    Orchestrator-->|patient_code|PatientRepo
    Orchestrator-->|patient_id|VisitRepo
    Orchestrator-->Heuristics
    Orchestrator-->NLP
    Orchestrator-->|PatientContext|Agent
    Agent-->|prompt estruturado|GPT-4o
    GPT-4o-->|AgentResponse|Agent
    Agent-->|AnalyzeResponse|Service
    Service-->Redis
    Service-->|AnalyzeResponse|API
    API-->|200 OK|Client
```

## Fluxo do Agente

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant SVC as AnalysisService
    participant ORCH as Orchestrator
    participant H as Heuristics
    participant NLP as NLP Tools
    participant LLM as GPT-4o

    C->>API: POST /api/v1/agent/analyze
    API->>SVC: analyze(request)
    SVC->>SVC: check Redis cache
    SVC->>ORCH: analyze(patient_code, question)
    ORCH->>ORCH: fetch patient + visits from DB
    ORCH->>H: compute_heuristic_result(visits, terms)
    H-->>ORCH: HeuristicResult (score, explanations)
    ORCH->>NLP: extract_clinical_terms(texts)
    NLP-->>ORCH: detected_terms
    ORCH->>ORCH: build PatientContext
    ORCH->>LLM: run(user_prompt)
    Note over LLM: LLM apenas gera texto<br/>NÃO faz cálculos
    LLM-->>ORCH: AgentResponse(answer)
    ORCH-->>SVC: AnalyzeResponse
    SVC->>SVC: set Redis cache
    SVC-->>API: AnalyzeResponse
    API-->>C: 200 OK
```

## Stack

| Camada | Tecnologia |
|--------|-----------|
| API | FastAPI 0.110+ |
| Validação | Pydantic v2 |
| Agente LLM | PydanticAI |
| LLM | OpenAI GPT-4o |
| Banco | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 async |
| Cache | Redis 7 |
| Logging | structlog |
| Qualidade | mypy strict + ruff + pytest >= 80% |

## Estrutura do Projeto

```
app/
├── agents/evolution/     # Agente PydanticAI, heurísticas, NLP, schemas
├── api/v1/endpoints/     # POST /analyze, GET /health
├── services/             # AnalysisService (orquestração + cache)
├── repositories/         # PatientRepository, VisitRepository
├── infrastructure/       # Database, Redis, LLM config
├── core/                 # Settings, logging, exception handlers
├── scripts/              # seed.py, factories.py, seed_data/
└── main.py               # FastAPI app factory
```

## Setup Local

### Pré-requisitos

- Python 3.11+
- Docker + Docker Compose
- Conta OpenAI com acesso ao GPT-4o

### 1. Instalar dependências

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows
pip install -e ".[dev]"
```

### 2. Configurar variáveis de ambiente

```bash
cp .env.example .env
# Edite .env e preencha OPENAI_API_KEY
```

### 3. Subir infraestrutura

```bash
make up
```

### 4. Aplicar migrações

```bash
make migrate
```

### 5. Popular banco com dados de seed

```bash
make seed
```

### 6. Iniciar servidor

```bash
make dev
```

Acesse: http://localhost:8000/docs

## Variáveis de Ambiente

| Variável | Obrigatória | Padrão | Descrição |
|----------|-------------|--------|-----------|
| `LLM_PROVIDER` | Não | `openai` | Provedor LLM: `openai`, `anthropic` ou `gemini` |
| `OPENAI_API_KEY` | Se `LLM_PROVIDER=openai` | — | Chave da API OpenAI |
| `ANTHROPIC_API_KEY` | Se `LLM_PROVIDER=anthropic` | — | Chave da API Anthropic |
| `GEMINI_API_KEY` | Se `LLM_PROVIDER=gemini` | — | Chave da API Google Gemini |
| `LLM_MODEL` | Não | — | Sobrescreve o modelo padrão (ex: `google-gla:gemini-1.5-pro`) |
| `DATABASE_URL` | Sim | `postgresql+asyncpg://...` | URL do PostgreSQL async |
| `REDIS_URL` | Não | `redis://localhost:6379/0` | URL do Redis |
| `CACHE_TTL` | Não | `300` | TTL do cache em segundos |
| `RECENT_WINDOW_DAYS` | Não | `30` | Janela de visitas "recentes" em dias |
| `LLM_RETRIES` | Não | `2` | Número de retries do agente LLM |
| `LOG_LEVEL` | Não | `INFO` | Nível de log |

### Modelos disponíveis por provedor

| Provedor | `LLM_PROVIDER` | Modelo padrão | Outros modelos |
|----------|----------------|---------------|----------------|
| OpenAI | `openai` | `openai:gpt-4o` | `openai:gpt-4o-mini` |
| Anthropic | `anthropic` | `anthropic:claude-sonnet-4-6` | `anthropic:claude-opus-4-7`, `anthropic:claude-haiku-4-5-20251001` |
| Google Gemini | `gemini` | `google-gla:gemini-2.0-flash` | `google-gla:gemini-1.5-pro`, `google-gla:gemini-1.5-flash` |

## API

### POST /api/v1/agent/analyze

**Request:**
```json
{
  "patient_id": "88675",
  "question": "Paciente piorou nos últimos 7 dias?"
}
```

**Response (200 OK):**
```json
{
  "answer": "Há sinais de piora recente",
  "confidence": 0.84,
  "explanation": [
    "frequência de atendimentos aumentou",
    "intervalo médio reduziu",
    "evoluções recentes possuem termos negativos"
  ],
  "evidence": {
    "recent_visits": 6,
    "avg_interval_days": 1.8,
    "detected_terms": ["dor intensa", "piora funcional"]
  }
}
```

**curl:**
```bash
curl -X POST http://localhost:8000/api/v1/agent/analyze \
  -H "Content-Type: application/json" \
  -d '{"patient_id": "88675", "question": "Paciente piorou nos últimos 7 dias?"}'
```

## Testes

```bash
# Todos os testes com cobertura
make test

# Apenas unitários (sem DB/Redis)
make test-unit

# Relatório de cobertura HTML
make test-coverage
```

**Objetivo de cobertura**: >= 80%

## Decisões Técnicas

| Decisão | Rationale |
|---------|-----------|
| LLM-last | Todo processamento determinístico ocorre antes da chamada ao LLM — evita hallucinations |
| PydanticAI `result_type` | Validação automática da resposta do LLM + retry em caso de falha |
| Heurísticas como funções puras | Testáveis unitariamente sem banco/LLM |
| Cache Redis por patient+question | Reduz custo de API em requests repetidos — TTL 5 min |
| Repositório simples (sem UoW) | Dois domínios (Patient, Visit) não justificam Unit of Work |
| sentence-transformers diferido | Incluído como extensão futura — MVP usa keyword matching |

from app.agents.evolution.schemas import PatientContext

SYSTEM_PROMPT = """Você é um assistente clínico analítico especializado em interpretar evoluções de pacientes.

Suas responsabilidades:
- Interpretar em linguagem natural os dados clínicos estruturados fornecidos
- Gerar respostas contextuais e explicativas sobre a evolução do paciente
- Responder à pergunta clínica com base EXCLUSIVAMENTE nos dados fornecidos

REGRAS ABSOLUTAS:
- NÃO realize cálculos — todos os dados numéricos já estão calculados
- NÃO invente dados ou suponha informações não fornecidas
- NÃO altere os valores de frequência, intervalo ou score
- Baseie sua resposta APENAS nos dados do contexto fornecido
- Seja objetivo, claro e use linguagem médica acessível
- Responda sempre em português brasileiro

Formato de resposta:
- answer: Uma frase direta respondendo à pergunta clínica
"""


def build_user_prompt(context: PatientContext) -> str:
    """Builds a structured user prompt from patient context for the LLM."""
    negative_terms_str = ", ".join(context.detected_terms) if context.detected_terms else "nenhum"
    recent_texts_str = (
        "\n".join(f"  - {t}" for t in context.recent_evolution_texts[:5])
        if context.recent_evolution_texts
        else "  - nenhuma evolução disponível"
    )

    return f"""Pergunta clínica: {context.question}

DADOS DO PACIENTE {context.patient_id}:
- Total de atendimentos: {context.total_visits}
- Atendimentos recentes (últimos 30 dias): {context.recent_visits}
- Intervalo médio entre visitas: {context.avg_interval_days} dias
- Intervalo médio histórico: {context.historical_avg_interval} dias
- Frequência recente (visitas/dia): {context.recent_frequency:.4f}
- Frequência histórica (visitas/dia): {context.historical_frequency:.4f}
- Score de piora calculado: {context.heuristic_score:.2f} (0.0 = estável, 1.0 = agravamento severo)
- Termos negativos detectados: {negative_terms_str}

EVOLUÇÕES RECENTES:
{recent_texts_str}

Com base EXCLUSIVAMENTE nesses dados, responda à pergunta clínica de forma objetiva e contextualizada."""

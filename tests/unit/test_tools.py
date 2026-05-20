import pytest

from app.agents.evolution.tools import NEGATIVE_TERMS, extract_clinical_terms


class TestExtractClinicalTerms:
    def test_finds_term_in_text(self) -> None:
        texts = ["Paciente com piora funcional progressiva."]
        result = extract_clinical_terms(texts, NEGATIVE_TERMS)
        assert "piora" in result

    def test_case_insensitive_match(self) -> None:
        texts = ["PACIENTE COM DOR INTENSA NA REGIÃO LOMBAR."]
        result = extract_clinical_terms(texts, NEGATIVE_TERMS)
        assert "dor intensa" in result

    def test_no_match_returns_empty(self) -> None:
        texts = ["Paciente em bom estado geral, sem queixas."]
        result = extract_clinical_terms(texts, NEGATIVE_TERMS)
        assert result == []

    def test_multiple_texts_aggregated(self) -> None:
        texts = ["Piora do quadro.", "Edema persistente nos membros."]
        result = extract_clinical_terms(texts, NEGATIVE_TERMS)
        assert "piora" in result
        assert "edema" in result

    def test_deduplication(self) -> None:
        texts = ["piora identificada", "nova piora observada", "piora continua"]
        result = extract_clinical_terms(texts, NEGATIVE_TERMS)
        assert result.count("piora") == 1

    def test_empty_texts_returns_empty(self) -> None:
        result = extract_clinical_terms([], NEGATIVE_TERMS)
        assert result == []

    def test_empty_term_list_returns_empty(self) -> None:
        result = extract_clinical_terms(["texto qualquer"], [])
        assert result == []

    def test_returns_list(self) -> None:
        result = extract_clinical_terms(["piora"], NEGATIVE_TERMS)
        assert isinstance(result, list)

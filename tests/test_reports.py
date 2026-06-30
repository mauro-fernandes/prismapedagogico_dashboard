"""Tests for the reports module (sections + builder).

These tests validate that the PDF pipeline produces valid output without
requiring Streamlit.  They use small synthetic DataFrames to exercise the
full path: analysis data → Plotly figures → kaleido PNG → fpdf2 PDF bytes.
"""

from __future__ import annotations

import pandas as pd
import pytest

from prisma_pedagogico.reports.sections import (
    ReportPDF,
    add_chart_image,
    add_data_table,
    add_identification_block,
    add_intro_text,
    add_kpi_block,
    add_lined_area,
    add_section_heading,
    add_signature_block,
    add_text_block,
)
from prisma_pedagogico.reports.builder import (
    generate_batch_turmas_zip,
    generate_student_report,
    generate_turma_report,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def sample_metricas() -> dict:
    return {
        "total_alunos": 12,
        "media_acertos": 58.3,
        "mediana_acertos": 55.0,
        "media_questoes_certas": 17.5,
    }


@pytest.fixture()
def sample_df() -> pd.DataFrame:
    """Minimal student response DataFrame with 4 students, 5 questions."""
    return pd.DataFrame(
        {
            "student_name": ["Ana", "Bruno", "Carla", "Diego"],
            "turma": ["PDF1", "PDF1", "PDF1", "PDF1"],
            "unidade": ["CED01-A"] * 4,
            "segmento": ["2"] * 4,
            "percent_correct": [70.0, 45.0, 80.0, 55.0],
            "num_correct": [14, 9, 16, 11],
            "num_questions": [20, 20, 20, 20],
            "Q1": [1, 0, 1, 1],
            "Q2": [1, 1, 1, 0],
            "Q3": [0, 0, 1, 0],
            "Q4": [1, 1, 1, 1],
            "Q5": [1, 0, 1, 0],
        }
    )


@pytest.fixture()
def sample_question_summary() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "question_number": [1, 2, 3, 4, 5],
            "total_respostas": [4, 4, 4, 4, 4],
            "total_acertos": [3, 3, 1, 4, 2],
            "taxa_acerto": [0.75, 0.75, 0.25, 1.0, 0.5],
            "percentual_acerto": [75.0, 75.0, 25.0, 100.0, 50.0],
        }
    )


@pytest.fixture()
def sample_gargalo(sample_question_summary) -> pd.DataFrame:
    return (
        sample_question_summary.sort_values("percentual_acerto")
        .head(3)
        .reset_index(drop=True)
    )


@pytest.fixture()
def sample_bands() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "turma": ["PDF1"] * 4,
            "faixa": pd.Categorical(
                ["Crítico", "Em desenvolvimento", "Adequado", "Avançado"],
                categories=["Crítico", "Em desenvolvimento", "Adequado", "Avançado"],
                ordered=True,
            ),
            "quantidade": [1, 1, 1, 1],
            "percentual": [25.0, 25.0, 25.0, 25.0],
        }
    )


# ---------------------------------------------------------------------------
# Section tests
# ---------------------------------------------------------------------------


class TestReportPDF:
    def test_creates_pdf_with_header_and_footer(self):
        pdf = ReportPDF(subtitle="2\u00ba Segmento \u00b7 Turma PDF1")
        pdf.alias_nb_pages()
        pdf.add_page()
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 10, "Test content")
        output = bytes(pdf.output())
        assert isinstance(output, bytes)
        assert output[:5] == b"%PDF-"
        assert len(output) > 100

    def test_footer_includes_generation_timestamp_text(self):
        class SpyReportPDF(ReportPDF):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.captured_cells: list[str] = []

            def cell(self, *args, **kwargs):
                if len(args) >= 3 and isinstance(args[2], str):
                    self.captured_cells.append(args[2])
                return super().cell(*args, **kwargs)

        pdf = SpyReportPDF(subtitle="2\u00ba Segmento \u00b7 Turma PDF1")
        pdf.alias_nb_pages()
        pdf.add_page()
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 10, "Test content")

        pdf.footer()

        assert any(text.startswith("Gerado em ") for text in pdf.captured_cells)

    def test_creates_pdf_without_logo(self):
        pdf = ReportPDF(logo_path="/nonexistent/logo.png")
        pdf.alias_nb_pages()
        pdf.add_page()
        output = pdf.output()
        assert output[:5] == b"%PDF-"


class TestSections:
    def test_add_identification_block(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_identification_block(
            pdf,
            {
                "Segmento": "2\u00ba Segmento EJA",
                "Turma": "PDF1",
                "N\u00ba de alunos": "12",
            },
        )
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_intro_text(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_intro_text(pdf)
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_kpi_block(self, sample_metricas):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_kpi_block(pdf, sample_metricas)
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_section_heading(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_section_heading(pdf, "Test Section")
        output = pdf.output()
        assert output[:5] == b"%PDF-"


class TestChartEmbedding:
    def test_add_chart_image_with_plotly_figure(self):
        """Validates the full kaleido pipeline: Figure → PNG → PDF."""
        import plotly.express as px

        fig = px.bar(x=["A", "B", "C"], y=[10, 20, 30])
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_chart_image(pdf, fig, title="Test Chart", caption="A test caption.")
        output = pdf.output()
        assert output[:5] == b"%PDF-"
        assert len(output) > 1000  # non-trivial size means image was embedded


# ---------------------------------------------------------------------------
# Builder tests
# ---------------------------------------------------------------------------


class TestGenerateTurmaReport:
    def test_produces_valid_pdf_bytes(
        self,
        sample_df,
        sample_metricas,
        sample_question_summary,
        sample_gargalo,
        sample_bands,
    ):
        result = generate_turma_report(
            df_filtrado=sample_df,
            metricas=sample_metricas,
            resumo_turmas=pd.DataFrame(
                {
                    "turma": ["PDF1"],
                    "total_alunos": [4],
                    "media_acertos": [62.5],
                    "mediana_acertos": [62.5],
                }
            ),
            resumo_questoes=sample_question_summary,
            gargalo_summary=sample_gargalo,
            faixas_desempenho=sample_bands,
            segmento="2",
            turma="PDF1",
            unidade="CED01-A",
            quiz_version="2026.1",
        )
        assert isinstance(result, bytes)
        assert result[:5] == b"%PDF-"
        assert len(result) > 5000  # multiple pages with charts

    def test_handles_empty_optional_data(
        self,
        sample_df,
        sample_metricas,
        sample_question_summary,
        sample_gargalo,
        sample_bands,
    ):
        """Builder should not crash when optional DataFrames are empty."""
        result = generate_turma_report(
            df_filtrado=sample_df,
            metricas=sample_metricas,
            resumo_turmas=pd.DataFrame(),
            resumo_questoes=sample_question_summary,
            gargalo_summary=sample_gargalo,
            faixas_desempenho=sample_bands,
            comparativo_disciplinas=pd.DataFrame(),
            resumo_descritores=pd.DataFrame(),
        )
        assert isinstance(result, bytes)
        assert result[:5] == b"%PDF-"


class TestNewSections:
    def test_add_data_table(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        df = pd.DataFrame({"Aluno": ["Ana", "Bruno"], "Nota": [85.5, 42.3]})
        add_data_table(pdf, df, title="Ranking")
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_data_table_with_highlight(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        df = pd.DataFrame(
            {"Aluno": ["Ana", "Bruno"], "Status": ["Adequado", "Critico"]}
        )
        add_data_table(
            pdf,
            df,
            title="Status",
            highlight_col="Status",
            highlight_colors={"Critico": (254, 226, 226)},
        )
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_text_block(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_text_block(pdf, "Resumo de desempenho.", title="Sintese")
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_lined_area(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_lined_area(pdf, title="Intervencoes", num_lines=5)
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_signature_block(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_signature_block(pdf)
        output = pdf.output()
        assert output[:5] == b"%PDF-"

    def test_add_signature_block_custom_roles(self):
        pdf = ReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()
        add_signature_block(pdf, roles=["Diretor(a)", "Coordenador(a)", "Professor(a)"])
        output = pdf.output()
        assert output[:5] == b"%PDF-"


class TestGenerateTurmaReportWithPhase2And3:
    def test_full_report_with_ranking_and_discrimination(
        self,
        sample_df,
        sample_metricas,
        sample_question_summary,
        sample_gargalo,
        sample_bands,
    ):
        ranking = pd.DataFrame(
            {
                "student_name": ["Ana", "Bruno", "Carla", "Diego"],
                "turma": ["PDF1"] * 4,
                "percent_correct": [70.0, 45.0, 80.0, 55.0],
                "num_correct": [14, 9, 16, 11],
                "num_questions": [20] * 4,
                "media_turma": [62.5] * 4,
                "desvio_da_media": [7.5, -17.5, 17.5, -7.5],
                "status": ["Adequado", "Cr\u00edtico", "Adequado", "Adequado"],
            }
        )
        disc_index = pd.DataFrame(
            {
                "question_number": [1, 2, 3, 4, 5],
                "indice_discriminacao": [0.45, 0.32, 0.18, 0.55, 0.28],
                "classificacao": [
                    "Excelente",
                    "Bom",
                    "Fraco",
                    "Excelente",
                    "Aceitavel",
                ],
            }
        )
        result = generate_turma_report(
            df_filtrado=sample_df,
            metricas=sample_metricas,
            resumo_turmas=pd.DataFrame(
                {
                    "turma": ["PDF1"],
                    "total_alunos": [4],
                    "media_acertos": [62.5],
                    "mediana_acertos": [62.5],
                }
            ),
            resumo_questoes=sample_question_summary,
            gargalo_summary=sample_gargalo,
            faixas_desempenho=sample_bands,
            ranking=ranking,
            discrimination_index=disc_index,
            segmento="2",
            turma="PDF1",
            unidade="CED01-A",
            quiz_version="2026.1",
        )
        assert isinstance(result, bytes)
        assert result[:5] == b"%PDF-"
        assert len(result) > 10000


# ---------------------------------------------------------------------------
# Student report tests (Phase 4B)
# ---------------------------------------------------------------------------


class TestGenerateStudentReport:
    def test_produces_valid_pdf(self):
        profile = {
            "student_name": "Ana Silva",
            "turma": "PDF1",
            "unidade": "CED01-A",
            "percent_correct": 70.0,
            "num_correct": 14,
            "num_questions": 20,
            "media_turma": 62.5,
            "mediana_turma": 60.0,
            "desvio_da_media": 7.5,
            "status": "Adequado",
            "responses": {
                "Q1": 1,
                "Q2": 1,
                "Q3": 0,
                "Q4": 1,
                "Q5": 0,
            },
        }
        result = generate_student_report(
            profile=profile,
            segmento="2",
        )
        assert isinstance(result, bytes)
        assert result[:5] == b"%PDF-"
        assert len(result) > 1000

    def test_critical_student_report(self):
        profile = {
            "student_name": "Bruno Souza",
            "turma": "PDF1",
            "unidade": "CED01-A",
            "percent_correct": 30.0,
            "num_correct": 6,
            "num_questions": 20,
            "media_turma": 62.5,
            "mediana_turma": 60.0,
            "desvio_da_media": -32.5,
            "status": "Critico",
            "responses": {"Q1": 0, "Q2": 1, "Q3": 0},
        }
        result = generate_student_report(profile=profile)
        assert isinstance(result, bytes)
        assert result[:5] == b"%PDF-"

    def test_empty_profile_still_works(self):
        profile = {
            "student_name": "X",
            "turma": "",
            "unidade": "",
            "percent_correct": 0.0,
            "num_correct": 0,
            "num_questions": 0,
            "media_turma": 0.0,
            "mediana_turma": 0.0,
            "desvio_da_media": 0.0,
            "status": "Critico",
            "responses": {},
        }
        result = generate_student_report(profile=profile)
        assert isinstance(result, bytes)
        assert result[:5] == b"%PDF-"


# ---------------------------------------------------------------------------
# Batch ZIP tests (Phase 4C)
# ---------------------------------------------------------------------------


class TestGenerateBatchZIP:
    def test_produces_valid_zip(self, sample_df):
        import zipfile as zf
        import io

        result = generate_batch_turmas_zip(
            df=sample_df,
            segmento="2",
            unidade="CED01-A",
        )
        assert isinstance(result, bytes)

        with zf.ZipFile(io.BytesIO(result), "r") as z:
            names = z.namelist()
            assert len(names) >= 1
            assert all(n.endswith(".pdf") for n in names)

            # Each file should be a valid PDF
            for name in names:
                pdf_data = z.read(name)
                assert pdf_data[:5] == b"%PDF-"

    def test_multiple_turmas(self):
        import zipfile as zf
        import io

        df = pd.DataFrame(
            {
                "student_name": ["Ana", "Bruno", "Carla", "Diego"],
                "turma": ["T1", "T1", "T2", "T2"],
                "unidade": ["U1"] * 4,
                "segmento": ["2"] * 4,
                "percent_correct": [70.0, 45.0, 80.0, 55.0],
                "num_correct": [14, 9, 16, 11],
                "num_questions": [20] * 4,
                "Q1": [1, 0, 1, 1],
                "Q2": [1, 1, 1, 0],
                "Q3": [0, 0, 1, 0],
            }
        )
        result = generate_batch_turmas_zip(df=df, segmento="2")

        with zf.ZipFile(io.BytesIO(result), "r") as z:
            names = z.namelist()
            assert len(names) == 2  # T1 and T2

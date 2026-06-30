import pandas as pd

from prisma_pedagogico.core.analysis import (
    build_dashboard_metrics,
    build_descriptor_performance_summary,
    build_discrimination_index,
    build_gargalo_summary,
    build_student_performance_profile,
    count_habilidades,
    enrich_question_summary_with_answer_key,
    filter_data,
    filter_questions_by_discipline,
)


def _sample_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Segmento": ["2º Segmento", "3º Segmento"],
            "Unidade": ["PDF1", "PDF2"],
            "Turma": ["A", "B"],
            "N_Alunos": [10, 20],
            "Media_Portugues": [40.0, 60.0],
            "Media_Matematica": [30.0, 50.0],
            "Media_Global": [35.0, 55.0],
            "Pior_Habilidade_Port": ["Leitura", "Leitura"],
            "Pior_Habilidade_Mat": ["Tabela", "Gráficos"],
        }
    )


def test_filter_data_applies_segment_and_unit_filters():
    df = _sample_dataframe()

    filtered = filter_data(df, "2º Segmento", "PDF1")

    assert len(filtered) == 1
    assert filtered.iloc[0]["Turma"] == "A"


def test_build_dashboard_metrics_returns_expected_values():
    df = _sample_dataframe()

    metrics = build_dashboard_metrics(df)

    assert metrics == {
        "total_alunos": 30,
        "media_global": 45.0,
        "media_portugues": 50.0,
        "media_matematica": 40.0,
    }


def test_count_habilidades_aggregates_occurrences():
    df = _sample_dataframe()

    contagem = count_habilidades(df, "Pior_Habilidade_Port")

    assert list(contagem.columns) == ["Habilidade Crítica", "Nº de Turmas Afetadas"]
    assert contagem.iloc[0]["Habilidade Crítica"] == "Leitura"
    assert contagem.iloc[0]["Nº de Turmas Afetadas"] == 2


def _sample_question_summary() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "question_number": [1, 2, 3, 4, 5, 6],
            "total_respostas": [10, 10, 10, 10, 10, 10],
            "total_acertos": [9, 8, 3, 2, 7, 1],
            "taxa_acerto": [0.9, 0.8, 0.3, 0.2, 0.7, 0.1],
            "percentual_acerto": [90.0, 80.0, 30.0, 20.0, 70.0, 10.0],
        }
    )


def test_build_gargalo_summary_returns_n_worst_questions():
    summary = _sample_question_summary()

    gargalo = build_gargalo_summary(summary, n=3)

    assert len(gargalo) == 3
    # Must be sorted ascending (worst first): Q6 (10%), Q4 (20%), Q3 (30%)
    assert list(gargalo["question_number"]) == [6, 4, 3]
    assert list(gargalo["percentual_acerto"]) == [10.0, 20.0, 30.0]


def test_build_gargalo_summary_empty_input():
    gargalo = build_gargalo_summary(pd.DataFrame())

    assert gargalo.empty


def test_enrich_question_summary_with_answer_key_adds_disciplina():
    summary = _sample_question_summary()
    answer_key_df = pd.DataFrame(
        {
            "question_number": [1, 2, 3, 4, 5, 6],
            "key_letter": ["A", "B", "C", "D", "A", "B"],
            "disciplina": [
                "Português",
                "Português",
                "Matemática",
                "Matemática",
                "Português",
                "Matemática",
            ],
            "tags": [[], [], [], [], [], []],
        }
    )

    enriched = enrich_question_summary_with_answer_key(summary, answer_key_df)

    assert "disciplina" in enriched.columns
    assert (
        enriched.loc[enriched["question_number"] == 1, "disciplina"].iloc[0]
        == "Português"
    )
    assert (
        enriched.loc[enriched["question_number"] == 3, "disciplina"].iloc[0]
        == "Matemática"
    )
    assert len(enriched) == len(summary)


def _sample_enriched_summary() -> pd.DataFrame:
    """Question summary enriched with answer-key tags (list[str] per question)."""
    return pd.DataFrame(
        {
            "question_number": [1, 2, 3, 4],
            "total_respostas": [10, 10, 10, 10],
            "total_acertos": [9, 4, 2, 7],
            "taxa_acerto": [0.9, 0.4, 0.2, 0.7],
            "percentual_acerto": [90.0, 40.0, 20.0, 70.0],
            "disciplina": ["Português", "Português", "Matemática", "Matemática"],
            "tags": [
                ["Português", "Localização de informação explícita", "EM13LP02"],
                ["Português", "Inferência de sentido", "EM13LP05"],
                ["Matemática", "Localização de informação explícita", "EM13MAT01"],
                ["Matemática", "Resolução de problemas", "EM13MAT02"],
            ],
        }
    )


def test_build_descriptor_performance_summary_returns_one_row_per_descriptor():
    enriched = _sample_enriched_summary()

    result = build_descriptor_performance_summary(enriched)

    assert not result.empty
    assert "descritor" in result.columns
    assert "media_acerto" in result.columns
    assert "num_questoes" in result.columns
    assert "total_respostas" in result.columns
    # disciplina tags must be excluded
    assert "Português" not in result["descritor"].values
    assert "Matemática" not in result["descritor"].values


def test_build_descriptor_performance_summary_sorted_ascending():
    enriched = _sample_enriched_summary()

    result = build_descriptor_performance_summary(enriched)

    # Must be sorted worst first (ascending media_acerto)
    assert list(result["media_acerto"]) == sorted(result["media_acerto"])


def test_build_descriptor_performance_summary_shared_descriptor_groups_questions():
    """'Localização de informação explícita' appears in Q1 (90%) and Q3 (20%)."""
    enriched = _sample_enriched_summary()

    result = build_descriptor_performance_summary(enriched)

    shared = result[result["descritor"] == "Localização de informação explícita"]
    assert len(shared) == 1
    assert int(shared.iloc[0]["num_questoes"]) == 2
    assert abs(float(shared.iloc[0]["media_acerto"]) - 55.0) < 0.01


def test_build_descriptor_performance_summary_pior_questao_is_worst():
    enriched = _sample_enriched_summary()

    result = build_descriptor_performance_summary(enriched)

    shared = result[result["descritor"] == "Localização de informação explícita"]
    # Q3 has 20% — worst of the two
    assert int(shared.iloc[0]["pior_questao"]) == 3


def test_build_descriptor_performance_summary_empty_input():
    result = build_descriptor_performance_summary(pd.DataFrame())

    assert result.empty


def test_build_descriptor_performance_summary_no_tags_column():
    df = pd.DataFrame({"question_number": [1], "percentual_acerto": [80.0]})

    result = build_descriptor_performance_summary(df)

    assert result.empty


def test_build_descriptor_performance_summary_ignores_empty_tag_lists():
    df = pd.DataFrame(
        {
            "question_number": [1, 2],
            "total_respostas": [10, 10],
            "percentual_acerto": [85.0, 20.0],
            "tags": [[], ["Matemática", "EM13MAT01"]],
        }
    )

    result = build_descriptor_performance_summary(df)

    assert not result.empty
    assert "EM13MAT01" in result["descritor"].values
    assert "nan" not in result["descritor"].str.casefold().values
    assert "<na>" not in result["descritor"].str.casefold().values


def test_build_descriptor_performance_summary_filters_portugues_without_accent():
    df = pd.DataFrame(
        {
            "question_number": [1],
            "total_respostas": [10],
            "percentual_acerto": [60.0],
            "tags": [["portugues", "Descritor X"]],
        }
    )

    result = build_descriptor_performance_summary(df)

    assert len(result) == 1
    assert result.iloc[0]["descritor"] == "Descritor X"


def test_build_descriptor_performance_summary_without_total_respostas():
    df = pd.DataFrame(
        {
            "question_number": [1, 2],
            "percentual_acerto": [70.0, 30.0],
            "tags": [["Descritor X"], ["Descritor X"]],
        }
    )

    result = build_descriptor_performance_summary(df)

    assert not result.empty
    assert "media_acerto" in result.columns
    assert "num_questoes" in result.columns
    assert "total_respostas" not in result.columns


# ---------------------------------------------------------------------------
# filter_questions_by_discipline
# ---------------------------------------------------------------------------


def _student_df_with_questions() -> pd.DataFrame:
    """Student response DataFrame with Q-columns for both disciplines."""
    return pd.DataFrame(
        {
            "student_name": ["Alice", "Bob"],
            "turma": ["A", "A"],
            "segmento": ["2", "2"],
            "Q1": [1, 0],  # Português
            "Q2": [1, 1],  # Português
            "Q3": [0, 1],  # Matemática
            "Q4": [1, 0],  # Matemática
            "num_correct": [3, 2],
            "num_questions": [4, 4],
            "percent_correct": [75.0, 50.0],
        }
    )


def _answer_key_df() -> pd.DataFrame:
    """Answer key with disciplina per question."""
    return pd.DataFrame(
        {
            "question_number": [1, 2, 3, 4],
            "key_letter": ["A", "B", "C", "D"],
            "disciplina": ["Portugu\u00eas", "Portugu\u00eas", "Matem\u00e1tica", "Matem\u00e1tica"],
        }
    )


def test_filter_questions_by_discipline_keeps_only_selected():
    df = _student_df_with_questions()
    ak = _answer_key_df()

    result = filter_questions_by_discipline(df, ak, "Portugu\u00eas")

    assert "Q1" in result.columns
    assert "Q2" in result.columns
    assert "Q3" not in result.columns
    assert "Q4" not in result.columns
    # Alice: Q1=1, Q2=1 -> 2/2 = 100%
    assert result.iloc[0]["num_correct"] == 2
    assert result.iloc[0]["num_questions"] == 2
    assert result.iloc[0]["percent_correct"] == 100.0
    # Bob: Q1=0, Q2=1 -> 1/2 = 50%
    assert result.iloc[1]["num_correct"] == 1
    assert result.iloc[1]["percent_correct"] == 50.0


def test_filter_questions_by_discipline_todas_returns_unchanged():
    df = _student_df_with_questions()
    ak = _answer_key_df()

    result = filter_questions_by_discipline(df, ak, "Todas")

    assert list(result.columns) == list(df.columns)
    assert result.equals(df)


def test_filter_questions_by_discipline_empty_returns_unchanged():
    df = _student_df_with_questions()
    ak = _answer_key_df()

    result = filter_questions_by_discipline(df, ak, "")

    assert result.equals(df)


def test_filter_questions_by_discipline_no_answer_key_returns_unchanged():
    df = _student_df_with_questions()

    result = filter_questions_by_discipline(df, pd.DataFrame(), "Portugu\u00eas")

    assert result.equals(df)


# ---------------------------------------------------------------------------
# build_discrimination_index
# ---------------------------------------------------------------------------


def test_discrimination_index_returns_one_row_per_question():
    df = pd.DataFrame(
        {
            "student_name": ["Ana", "Bruno", "Carla", "Diego"],
            "turma": ["T1"] * 4,
            "Q1": [1, 0, 1, 0],
            "Q2": [1, 1, 1, 0],
            "Q3": [0, 0, 0, 1],
            "percent_correct": [66.7, 33.3, 66.7, 33.3],
        }
    )
    result = build_discrimination_index(df)

    assert len(result) == 3
    assert list(result.columns) == [
        "question_number",
        "indice_discriminacao",
        "classificacao",
    ]
    assert list(result["question_number"]) == [1, 2, 3]
    # Q3 should have negative/low discrimination (inverted pattern)
    assert result.loc[result["question_number"] == 3, "indice_discriminacao"].iloc[0] < 0.2


def test_discrimination_index_empty_df():
    result = build_discrimination_index(pd.DataFrame())
    assert result.empty


def test_discrimination_index_classifies_correctly():
    # Perfect discrimination: Q1 exactly matches total score ranking
    df = pd.DataFrame(
        {
            "student_name": [f"S{i}" for i in range(20)],
            "turma": ["T1"] * 20,
            "Q1": [1] * 10 + [0] * 10,
            "Q2": [1, 0] * 10,
            "percent_correct": list(range(100, 0, -5)),
        }
    )
    result = build_discrimination_index(df)
    q1_class = result.loc[result["question_number"] == 1, "classificacao"].iloc[0]
    assert q1_class in ("Excelente", "Bom")


# ---------------------------------------------------------------------------
# build_student_performance_profile
# ---------------------------------------------------------------------------


def test_student_profile_returns_correct_data():
    df = pd.DataFrame(
        {
            "student_name": ["Ana", "Bruno", "Carla"],
            "turma": ["T1"] * 3,
            "unidade": ["U1"] * 3,
            "Q1": [1, 0, 1],
            "Q2": [1, 1, 0],
            "Q3": [0, 0, 1],
            "num_correct": [2, 1, 2],
            "num_questions": [3, 3, 3],
            "percent_correct": [66.7, 33.3, 66.7],
        }
    )
    profile = build_student_performance_profile(df, "Bruno")

    assert profile["student_name"] == "Bruno"
    assert profile["turma"] == "T1"
    assert profile["percent_correct"] == 33.3
    assert profile["num_correct"] == 1
    assert profile["status"] == "Critico"
    assert profile["responses"]["Q1"] == 0
    assert profile["responses"]["Q2"] == 1
    assert len(profile["responses"]) == 3


def test_student_profile_empty_df():
    assert build_student_performance_profile(pd.DataFrame(), "X") == {}


def test_student_profile_not_found():
    df = pd.DataFrame(
        {"student_name": ["Ana"], "turma": ["T1"], "Q1": [1], "percent_correct": [100.0]}
    )
    assert build_student_performance_profile(df, "NotExists") == {}

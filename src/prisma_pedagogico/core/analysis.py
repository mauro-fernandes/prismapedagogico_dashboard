"""Dashboard analysis helpers.

These functions keep filtering and summary calculations out of the Streamlit
UI layer so they can be tested independently.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd


def _percent_correct_series(df: pd.DataFrame) -> pd.Series:
    if "percent_correct" in df.columns:
        return pd.to_numeric(df["percent_correct"], errors="coerce")
    if {"num_correct", "num_questions"}.issubset(df.columns):
        num_correct = pd.to_numeric(df["num_correct"], errors="coerce")
        num_questions = pd.to_numeric(df["num_questions"], errors="coerce")
        return (num_correct / num_questions) * 100
    return pd.Series(dtype="float64")


def _question_columns(df: pd.DataFrame) -> list[str]:
    return sorted(
        [column for column in df.columns if re.fullmatch(r"Q\d+", str(column))],
        key=lambda column: int(str(column)[1:]),
    )


def filter_data(df: pd.DataFrame, segmento: str, unidade: str) -> pd.DataFrame:
    """Return a filtered copy of the dashboard data."""

    df_filtrado = df.copy()
    if segmento != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Segmento"] == segmento]
    if unidade != "Todas":
        df_filtrado = df_filtrado[df_filtrado["Unidade"] == unidade]
    return df_filtrado


def build_dashboard_metrics(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute the headline dashboard metrics for the filtered dataset."""

    return {
        "total_alunos": int(df["N_Alunos"].sum()),
        "media_global": float(df["Media_Global"].mean()),
        "media_portugues": float(df["Media_Portugues"].mean()),
        "media_matematica": float(df["Media_Matematica"].mean()),
    }


def count_habilidades(df: pd.DataFrame, coluna_habilidade: str) -> pd.DataFrame:
    """Count the most frequent critical skills for a given subject column."""

    contagem = df[coluna_habilidade].value_counts().reset_index()
    contagem.columns = ["Habilidade Crítica", "Nº de Turmas Afetadas"]
    return contagem


def filter_student_responses(
    df: pd.DataFrame,
    segmento: str = "Todos",
    unidade: str = "Todas",
    turma: str = "Todas",
) -> pd.DataFrame:
    """Return a filtered copy of the already-corrected response data."""

    df_filtrado = df.copy()
    if segmento != "Todos" and "segmento" in df_filtrado.columns:
        df_filtrado = df_filtrado[df_filtrado["segmento"].astype(str) == segmento]
    if unidade != "Todas":
        if "unidade" in df_filtrado.columns:
            df_filtrado = df_filtrado[df_filtrado["unidade"] == unidade]
        elif "class_name" in df_filtrado.columns:
            df_filtrado = df_filtrado[df_filtrado["class_name"] == unidade]
    if turma != "Todas":
        if "turma" in df_filtrado.columns:
            df_filtrado = df_filtrado[df_filtrado["turma"] == turma]
        elif "external_id" in df_filtrado.columns:
            df_filtrado = df_filtrado[df_filtrado["external_id"] == turma]
    return df_filtrado


def filter_questions_by_discipline(
    df: pd.DataFrame,
    answer_key_df: pd.DataFrame,
    disciplina: str = "Todas",
) -> pd.DataFrame:
    """Restrict Q-columns to those belonging to a specific discipline.

    When *disciplina* is ``"Todas"`` or empty the DataFrame is returned
    unchanged.  Otherwise only the Q-columns whose question number maps
    to *disciplina* in the answer key are kept, and ``num_correct``,
    ``num_questions`` and ``percent_correct`` are recalculated to reflect
    the subset.

    Args:
        df: Student response DataFrame (wide format with Q1..Qn columns).
        answer_key_df: Answer key DataFrame with ``question_number`` and
            ``disciplina`` columns.
        disciplina: Discipline name to keep, e.g. ``"Português"`` or
            ``"Matemática"``.  ``"Todas"`` or ``""`` means no filtering.

    Returns:
        A (possibly column-filtered) copy of *df*.
    """
    if not disciplina or disciplina == "Todas":
        return df

    if answer_key_df.empty or "disciplina" not in answer_key_df.columns:
        return df

    # Build question_number -> disciplina mapping
    disc_map = (
        answer_key_df[["question_number", "disciplina"]]
        .drop_duplicates(subset=["question_number"])
        .dropna(subset=["disciplina"])
    )
    keep_qnums = set(
        disc_map.loc[disc_map["disciplina"] == disciplina, "question_number"]
    )
    if not keep_qnums:
        return df

    all_q_cols = _question_columns(df)
    keep_cols = [col for col in all_q_cols if int(str(col)[1:]) in keep_qnums]
    drop_cols = [col for col in all_q_cols if col not in keep_cols]

    if not keep_cols or not drop_cols:
        return df

    result = df.drop(columns=drop_cols).copy()

    # Recalculate summary columns to reflect the Q-column subset
    q_values = result[keep_cols].apply(pd.to_numeric, errors="coerce")
    result["num_correct"] = q_values.sum(axis=1).astype(int)
    result["num_questions"] = len(keep_cols)
    result["percent_correct"] = result["num_correct"] / len(keep_cols) * 100

    return result


def build_response_dashboard_metrics(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute headline metrics for already-corrected student responses."""

    percent_series = _percent_correct_series(df)
    num_correct = pd.to_numeric(
        df.get("num_correct", pd.Series(dtype="float64")), errors="coerce"
    )

    return {
        "total_alunos": int(len(df)),
        "media_acertos": (
            float(percent_series.mean()) if not percent_series.empty else 0.0
        ),
        "mediana_acertos": (
            float(percent_series.median()) if not percent_series.empty else 0.0
        ),
        "media_questoes_certas": (
            float(num_correct.mean()) if not num_correct.empty else 0.0
        ),
        "acertos_totais": int(num_correct.sum()) if not num_correct.empty else 0,
    }


def build_question_accuracy_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Build a per-question accuracy summary from corrected responses."""

    question_columns = _question_columns(df)
    if not question_columns:
        return pd.DataFrame()

    id_columns = [
        column
        for column in [
            "quiz_name",
            "class_name",
            "segmento",
            "student_name",
            "percent_correct",
            "num_correct",
        ]
        if column in df.columns
    ]

    long_df = df.melt(
        id_vars=id_columns,
        value_vars=question_columns,
        var_name="question_code",
        value_name="acertou",
    )
    long_df["question_number"] = (
        long_df["question_code"].str.extract(r"(\d+)").astype("Int64")
    )
    long_df["acertou"] = pd.to_numeric(long_df["acertou"], errors="coerce").fillna(0)

    summary = (
        long_df.groupby("question_number", as_index=False)
        .agg(
            total_respostas=("acertou", "count"),
            total_acertos=("acertou", "sum"),
            taxa_acerto=("acertou", "mean"),
        )
        .sort_values("question_number")
    )
    summary["percentual_acerto"] = summary["taxa_acerto"] * 100
    return summary


def enrich_question_summary_with_answer_key(
    question_summary: pd.DataFrame,
    answer_key_df: pd.DataFrame,
) -> pd.DataFrame:
    """Merge question accuracy with answer-key metadata when available."""

    if question_summary.empty or answer_key_df.empty:
        return question_summary

    metadata_columns = [
        column
        for column in ["question_number", "disciplina", "tags"]
        if column in answer_key_df.columns
    ]
    if "question_number" not in metadata_columns:
        return question_summary

    return question_summary.merge(
        answer_key_df[metadata_columns].drop_duplicates(subset=["question_number"]),
        on="question_number",
        how="left",
    )


def build_gargalo_summary(
    question_summary: pd.DataFrame,
    n: int = 5,
) -> pd.DataFrame:
    """Return the N worst-performing questions as gargalos.

    Args:
        question_summary: Output of build_question_accuracy_summary(), optionally
            enriched with answer-key metadata (disciplina, tags).
        n: Number of bottom questions to flag as gargalos. Defaults to 5.

    Returns:
        DataFrame with the same columns as question_summary, sorted by
        percentual_acerto ascending (worst first), limited to n rows.
        Returns an empty DataFrame if question_summary is empty.
    """
    if question_summary.empty or "percentual_acerto" not in question_summary.columns:
        return pd.DataFrame()

    return (
        question_summary.sort_values("percentual_acerto", ascending=True)
        .head(n)
        .reset_index(drop=True)
    )


def build_class_performance_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize average performance by unidade for the dashboard."""

    group_col = "unidade" if "unidade" in df.columns else "class_name"
    if group_col not in df.columns:
        return pd.DataFrame()

    percent_series = _percent_correct_series(df)
    summary = df.copy()
    summary["percent_correct"] = percent_series
    return (
        summary.groupby(group_col, as_index=False)
        .agg(
            total_alunos=(group_col, "count"),
            media_acertos=("percent_correct", "mean"),
            mediana_acertos=("percent_correct", "median"),
        )
        .sort_values("media_acertos", ascending=False)
    )


def build_turma_performance_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize average performance by turma for the dashboard."""

    group_col = "turma" if "turma" in df.columns else "external_id"
    if group_col not in df.columns:
        return pd.DataFrame()

    percent_series = _percent_correct_series(df)
    summary = df.copy()
    summary["percent_correct"] = percent_series
    return (
        summary.groupby(group_col, as_index=False)
        .agg(
            total_alunos=(group_col, "count"),
            media_acertos=("percent_correct", "mean"),
            mediana_acertos=("percent_correct", "median"),
        )
        .sort_values("media_acertos", ascending=False)
    )


def build_discipline_comparison_by_turma(
    df: pd.DataFrame,
    answer_key_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute mean accuracy per turma split by disciplina.

    Args:
        df: Filtered student response DataFrame (wide format with Q1..Qn columns).
        answer_key_df: Answer key DataFrame with question_number and disciplina columns.

    Returns:
        DataFrame with columns: turma, disciplina, media_acerto.
        Returns an empty DataFrame when disciplina info is unavailable.
    """
    if df.empty or answer_key_df.empty:
        return pd.DataFrame()

    if "disciplina" not in answer_key_df.columns:
        return pd.DataFrame()

    q_cols = _question_columns(df)
    if not q_cols:
        return pd.DataFrame()

    turma_col = "turma" if "turma" in df.columns else "external_id"
    if turma_col not in df.columns:
        return pd.DataFrame()

    long = df.melt(
        id_vars=[turma_col],
        value_vars=q_cols,
        var_name="question_code",
        value_name="acertou",
    )
    long["question_number"] = (
        long["question_code"].str.extract(r"(\d+)").astype("Int64")
    )
    long["acertou"] = pd.to_numeric(long["acertou"], errors="coerce").fillna(0)

    # Join disciplina from answer key
    disc_map = (
        answer_key_df[["question_number", "disciplina"]]
        .drop_duplicates(subset=["question_number"])
        .dropna(subset=["disciplina"])
    )
    if disc_map.empty:
        return pd.DataFrame()

    long = long.merge(disc_map, on="question_number", how="inner")

    result = long.groupby([turma_col, "disciplina"], as_index=False).agg(
        media_acerto=("acertou", "mean")
    )
    result["media_acerto"] = result["media_acerto"] * 100
    result = result.rename(columns={turma_col: "turma"})

    return result.sort_values(["turma", "disciplina"]).reset_index(drop=True)


_PERFORMANCE_BANDS: list[tuple[str, float, float]] = [
    ("Crítico", 0.0, 50.0),
    ("Em desenvolvimento", 50.0, 70.0),
    ("Adequado", 70.0, 90.0),
    ("Avançado", 90.0, 100.01),
]


def build_performance_band_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Classify students into performance bands and count per turma.

    Args:
        df: Filtered student response DataFrame.

    Returns:
        DataFrame with columns: turma, faixa, quantidade, percentual.
        Sorted by turma then band order. Returns empty DataFrame when
        turma or percent_correct are unavailable.
    """
    if df.empty:
        return pd.DataFrame()

    turma_col = "turma" if "turma" in df.columns else "external_id"
    if turma_col not in df.columns:
        return pd.DataFrame()

    percent = _percent_correct_series(df)
    if percent.empty:
        return pd.DataFrame()

    work = pd.DataFrame(
        {"turma": df[turma_col].values, "percent_correct": percent.values}
    )

    def _classify(value: float) -> str:
        for label, low, high in _PERFORMANCE_BANDS:
            if low <= value < high:
                return label
        return _PERFORMANCE_BANDS[-1][0]

    work["faixa"] = work["percent_correct"].apply(_classify)

    # Count per turma + band, keeping all bands even if zero
    band_labels = [b[0] for b in _PERFORMANCE_BANDS]
    turmas = sorted(work["turma"].dropna().unique())

    rows: list[dict] = []
    for turma in turmas:
        turma_df = work[work["turma"] == turma]
        total = len(turma_df)
        for band in band_labels:
            count = int((turma_df["faixa"] == band).sum())
            rows.append(
                {
                    "turma": turma,
                    "faixa": band,
                    "quantidade": count,
                    "percentual": (count / total * 100) if total else 0.0,
                }
            )

    result = pd.DataFrame(rows)
    # Categorical ordering for consistent stacking
    result["faixa"] = pd.Categorical(
        result["faixa"], categories=band_labels, ordered=True
    )
    return result


CRITICAL_THRESHOLD: float = 50.0
"""Default threshold (%) below which a student is flagged as critical."""


def build_student_ranking(
    df: pd.DataFrame,
    threshold: float = CRITICAL_THRESHOLD,
) -> pd.DataFrame:
    """Build per-student ranking with performance relative to class mean.

    Args:
        df: Filtered student response DataFrame.
        threshold: Percent below which a student is flagged as critical.

    Returns:
        DataFrame with columns: student_name, turma, unidade, percent_correct,
        num_correct, num_questions, media_turma, desvio_da_media, status.
        Sorted by percent_correct ascending (weakest first).
    """
    if df.empty:
        return pd.DataFrame()

    turma_col = "turma" if "turma" in df.columns else "external_id"
    unidade_col = "unidade" if "unidade" in df.columns else "class_name"

    needed = {"student_name", turma_col}
    if not needed.issubset(df.columns):
        return pd.DataFrame()

    # Always compute percent from num_correct / num_questions for ranking
    # (the CSV percent_correct column may carry formatting artifacts).
    if {"num_correct", "num_questions"}.issubset(df.columns):
        num_c = pd.to_numeric(df["num_correct"], errors="coerce")
        num_q = pd.to_numeric(df["num_questions"], errors="coerce")
        percent = (num_c / num_q) * 100
    else:
        percent = _percent_correct_series(df)

    work = df[
        [
            c
            for c in [
                "student_name",
                turma_col,
                unidade_col,
                "num_correct",
                "num_questions",
            ]
            if c in df.columns
        ]
    ].copy()
    work["percent_correct"] = percent

    # Drop students without valid scoring data — they cannot be ranked.
    work = work.dropna(subset=["percent_correct"])
    if work.empty:
        return pd.DataFrame()

    # Mean per turma
    turma_means = work.groupby(turma_col)["percent_correct"].transform("mean")
    work["media_turma"] = turma_means
    work["desvio_da_media"] = work["percent_correct"] - work["media_turma"]

    def _classify_status(v: float) -> str:
        if v < threshold:
            return "Crítico"
        if v < 70.0:
            return "Atenção"
        return "Adequado"

    work["status"] = work["percent_correct"].apply(_classify_status)

    # Rename columns to canonical names if aliased
    work = work.rename(columns={turma_col: "turma", unidade_col: "unidade"})

    return work.sort_values("percent_correct", ascending=False).reset_index(drop=True)


_DISCIPLINA_TAGS: frozenset[str] = frozenset(
    {"português", "portugues", "matemática", "matematica"}
)


def build_descriptor_performance_summary(
    enriched_summary: pd.DataFrame,
) -> pd.DataFrame:
    """Map performance to each educational descriptor (habilidade/tag).

    Receives the output of ``build_question_accuracy_summary()`` enriched by
    ``enrich_question_summary_with_answer_key()``, which adds a ``tags`` column
    containing a ``list[str]`` per question.  Each tag may be:

    * A disciplina label (e.g. "Português", "Matemática") — skipped here since
      ``disciplina`` is already a dedicated column.
    * A short descriptor sentence (e.g. "Localização de informação explícita").
    * A BNCC skill code with description (e.g. "EM13LP02 – Identificar tema central").

    This function explodes the tags into individual rows, discards the
    disciplina-only tags, and groups by descriptor to produce per-descriptor
    performance metrics.

    Args:
        enriched_summary: DataFrame produced by ``enrich_question_summary_with_answer_key()``.
            Must contain ``percentual_acerto`` and ``tags`` columns. ``tags``
            must hold ``list[str]`` values.

    Returns:
        DataFrame with one row per descriptor tag and columns:

        * ``descritor``         — the descriptor text (tag)
        * ``num_questoes``      — number of questions linked to this descriptor
        * ``total_respostas``   — sum of total_respostas across those questions
                      (only when the input includes this column)
        * ``media_acerto``      — mean percentual_acerto for the descriptor (%)
        * ``pior_questao``      — question_number with the lowest percentual_acerto
                      (only when question_number is available)

        Sorted by ``media_acerto`` ascending (worst descriptors first).
        Returns an empty DataFrame when input is empty or has no ``tags`` column.
    """
    if enriched_summary.empty or "tags" not in enriched_summary.columns:
        return pd.DataFrame()

    if "percentual_acerto" not in enriched_summary.columns:
        return pd.DataFrame()

    work = enriched_summary.copy()

    # Ensure tags column contains lists.
    work["tags"] = work["tags"].apply(
        lambda value: value if isinstance(value, list) else []
    )

    # Explode: one row per (question, tag); drop null tags from empty tag lists.
    exploded = (
        work.explode("tags")
        .rename(columns={"tags": "descritor"})
        .reset_index(drop=True)
        .dropna(subset=["descritor"])
    )
    exploded["descritor"] = exploded["descritor"].astype(str).str.strip()

    # Drop empty strings and pure disciplina labels
    exploded = exploded[
        (exploded["descritor"].str.len() > 0)
        & ~exploded["descritor"].str.casefold().isin(_DISCIPLINA_TAGS)
    ]

    if exploded.empty:
        return pd.DataFrame()

    # Group by descriptor
    agg_columns: dict[str, object] = {
        "media_acerto": ("percentual_acerto", "mean"),
    }
    if "question_number" in exploded.columns:
        agg_columns["num_questoes"] = ("question_number", "nunique")
    else:
        agg_columns["num_questoes"] = ("descritor", "count")
    if "total_respostas" in exploded.columns:
        agg_columns["total_respostas"] = ("total_respostas", "sum")

    grouped = (
        exploded.groupby("descritor", as_index=False)
        .agg(**agg_columns)
        .sort_values("media_acerto", ascending=True)
        .reset_index(drop=True)
    )

    # Attach the worst question number per descriptor
    if (
        "question_number" in exploded.columns
        and "percentual_acerto" in exploded.columns
    ):
        worst_question = exploded.loc[
            exploded.groupby("descritor")["percentual_acerto"].idxmin(),
            ["descritor", "question_number"],
        ].rename(columns={"question_number": "pior_questao"})
        grouped = grouped.merge(worst_question, on="descritor", how="left")

    return grouped


# ---------------------------------------------------------------------------
# Discrimination index (point-biserial correlation)
# ---------------------------------------------------------------------------


def build_discrimination_index(df: pd.DataFrame) -> pd.DataFrame:
    """Compute a point-biserial discrimination index for each question.

    For each Q-column the index is the Pearson correlation between the binary
    item response (0/1) and the total score (``percent_correct``). Values
    close to 1 mean the question discriminates well between strong and weak
    students; values near 0 (or negative) indicate poor discrimination.

    Args:
        df: Filtered student response DataFrame (must include Q-columns and
            ``percent_correct``).

    Returns:
        DataFrame with columns: question_number, indice_discriminacao,
        classificacao. Sorted by question_number.
        Returns an empty DataFrame when no Q-columns are found.
    """
    if df.empty:
        return pd.DataFrame()

    q_cols = _question_columns(df)
    if not q_cols:
        return pd.DataFrame()

    percent = _percent_correct_series(df)
    if percent.empty or percent.std() == 0:
        return pd.DataFrame()

    rows: list[dict] = []
    for col in q_cols:
        item = pd.to_numeric(df[col], errors="coerce").fillna(0)
        if item.std() == 0:
            corr = 0.0
        else:
            corr = float(np.corrcoef(item, percent)[0, 1])
            if np.isnan(corr):
                corr = 0.0

        qnum = int(str(col)[1:])

        if corr >= 0.40:
            classificacao = "Excelente"
        elif corr >= 0.30:
            classificacao = "Bom"
        elif corr >= 0.20:
            classificacao = "Aceitavel"
        else:
            classificacao = "Fraco"

        rows.append(
            {
                "question_number": qnum,
                "indice_discriminacao": round(corr, 3),
                "classificacao": classificacao,
            }
        )

    return pd.DataFrame(rows).sort_values("question_number").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Student performance profile (individual report)
# ---------------------------------------------------------------------------


def build_student_performance_profile(
    df: pd.DataFrame,
    student_name: str,
) -> dict:
    """Build a performance profile for a single student.

    Args:
        df: DataFrame for the student's turma (all students).
        student_name: Name of the target student.

    Returns:
        Dict with keys: student_name, turma, unidade, percent_correct,
        num_correct, num_questions, media_turma, mediana_turma,
        desvio_da_media, status, responses (dict Q→0/1).
        Returns empty dict if student is not found.
    """
    if df.empty or "student_name" not in df.columns:
        return {}

    student_rows = df[df["student_name"] == student_name]
    if student_rows.empty:
        return {}

    row = student_rows.iloc[0]
    q_cols = _question_columns(df)

    percent = _percent_correct_series(df)
    student_pct = (
        float(_percent_correct_series(student_rows).iloc[0])
        if not _percent_correct_series(student_rows).empty
        else 0.0
    )

    media_turma = float(percent.mean()) if not percent.empty else 0.0
    mediana_turma = float(percent.median()) if not percent.empty else 0.0

    responses = {}
    for col in q_cols:
        val = pd.to_numeric(row.get(col, 0), errors="coerce")
        responses[col] = int(val) if pd.notna(val) else 0

    turma_col = "turma" if "turma" in df.columns else "external_id"
    unidade_col = "unidade" if "unidade" in df.columns else "class_name"

    return {
        "student_name": student_name,
        "turma": str(row.get(turma_col, "")),
        "unidade": str(row.get(unidade_col, "")),
        "percent_correct": round(student_pct, 1),
        "num_correct": int(row.get("num_correct", 0)),
        "num_questions": int(row.get("num_questions", len(q_cols))),
        "media_turma": round(media_turma, 1),
        "mediana_turma": round(mediana_turma, 1),
        "desvio_da_media": round(student_pct - media_turma, 1),
        "status": "Critico" if student_pct < CRITICAL_THRESHOLD else "Adequado",
        "responses": responses,
    }

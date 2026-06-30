"""Loader for already-corrected student response CSV exports.

The files handled here are not used for answer-key scoring. They already ship
with one column per question (Q1..Qn) containing whether the student got the
item right or wrong, plus summary columns such as Num Correct and Percent
Correct.
"""

from __future__ import annotations

from dataclasses import dataclass
import csv
import json
from pathlib import Path
import re
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_STUDENT_RESPONSES_SCHEMA_PATH = (
    PROJECT_ROOT / "data" / "anchors" / "student_responses_schema.json"
)
DEFAULT_STUDENT_RESPONSES_ROOT = PROJECT_ROOT / "data" / "samples" / "student_responses"
DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR = (
    PROJECT_ROOT / "data" / "uploads" / "student_responses"
)
MOCK_WARNING_TAG = "DADOS MOCKADOS"

_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "quiz_name": ("Quiz Name", "quiz name", "quiz_name"),
    "class_name": ("Class", "class", "turma", "class_name"),
    "zipgrade_id": ("ZipGrade ID", "zipgrade id", "zipgrade_id"),
    "external_id": ("External Id", "external id", "external_id"),
    "first_name": ("First Name", "first name", "first_name"),
    "last_name": ("Last Name", "last name", "last_name"),
    "num_questions": ("Num Questions", "num questions", "num_questions"),
    "num_correct": ("Num Correct", "num correct", "num_correct"),
    "percent_correct": ("Percent Correct", "percent correct", "percent_correct"),
    "key_version": ("Key Version", "key version", "key_version"),
}


@dataclass(frozen=True)
class StudentResponsesValidationResult:
    """Validation status for normalized student-response data."""

    is_valid: bool
    missing_required_columns: tuple[str, ...]
    question_columns: tuple[str, ...]
    detected_segment: str | None


@dataclass(frozen=True)
class StudentResponsesLoadResult:
    """Normalized student-response data and validation metadata."""

    dataframe: pd.DataFrame
    long_dataframe: pd.DataFrame
    source_label: str
    source_files: tuple[Path, ...]
    uses_mock_data: bool
    warning_tag: str | None
    validation: StudentResponsesValidationResult
    question_columns: tuple[str, ...]
    detected_segment: str | None


def _detect_delimiter(first_line: str) -> str:
    semicolon_count = first_line.count(";")
    comma_count = first_line.count(",")
    return ";" if semicolon_count > comma_count else ","


def _extract_segment_from_text(text: str) -> str | None:
    match = re.search(r"-\s*([23])\s*º?\s*Segmento", text, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def _read_csv(csv_path: str | Path) -> pd.DataFrame:
    path = Path(csv_path)
    if not path.exists():
        return pd.DataFrame()

    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines:
        return pd.DataFrame()

    delimiter = _detect_delimiter(lines[0])
    return pd.read_csv(path, sep=delimiter, encoding="utf-8-sig")


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map: dict[str, str] = {}
    normalized_by_alias = {
        alias.casefold(): canonical
        for canonical, aliases in _COLUMN_ALIASES.items()
        for alias in aliases
    }

    for column in df.columns:
        normalized_name = normalized_by_alias.get(str(column).strip().casefold())
        if normalized_name:
            rename_map[column] = normalized_name
        elif re.fullmatch(r"q\d+", str(column).strip().casefold()):
            rename_map[column] = str(column).strip().upper()

    normalized = df.rename(columns=rename_map)
    for column in ["quiz_name", "class_name", "first_name", "last_name"]:
        if column in normalized.columns:
            normalized[column] = normalized[column].astype(str).str.strip()

    numeric_columns = ["zipgrade_id", "num_questions", "num_correct", "percent_correct"]
    for column in numeric_columns:
        if column in normalized.columns:
            normalized[column] = pd.to_numeric(normalized[column], errors="coerce")

    if "key_version" in normalized.columns:
        normalized["key_version"] = normalized["key_version"].astype(str).str.strip()

    return normalized


def _question_columns(df: pd.DataFrame) -> tuple[str, ...]:
    return tuple(
        sorted(
            [column for column in df.columns if re.fullmatch(r"Q\d+", str(column))],
            key=lambda column: int(column[1:]),
        )
    )


def _build_student_name(df: pd.DataFrame) -> pd.Series:
    first_name = (
        df.get("first_name", pd.Series([""] * len(df), index=df.index))
        .astype(str)
        .str.strip()
    )
    last_name = (
        df.get("last_name", pd.Series([""] * len(df), index=df.index))
        .astype(str)
        .str.strip()
    )
    return (first_name + " " + last_name).str.strip()


def _normalize_values(
    df: pd.DataFrame, detected_segment: str | None = None
) -> pd.DataFrame:
    normalized = df.copy()
    question_columns = _question_columns(normalized)

    # Canonical educational hierarchy used in the dashboard:
    # unidade (from Class) > turma (from External Id).
    if "class_name" in normalized.columns:
        normalized["unidade"] = normalized["class_name"].astype(str).str.strip()
    elif "unidade" not in normalized.columns:
        normalized["unidade"] = ""

    if "external_id" in normalized.columns:
        normalized["turma"] = normalized["external_id"].astype(str).str.strip()
    elif "turma" not in normalized.columns:
        normalized["turma"] = ""

    if "quiz_name" in normalized.columns:
        row_segments = (
            normalized["quiz_name"].astype(str).apply(_extract_segment_from_text)
        )
        normalized["segmento"] = row_segments.fillna("")
    else:
        normalized["segmento"] = ""

    if "percent_correct" in normalized.columns:
        normalized["percent_correct"] = pd.to_numeric(
            normalized["percent_correct"], errors="coerce"
        )

    if "num_questions" in normalized.columns:
        normalized["num_questions"] = pd.to_numeric(
            normalized["num_questions"], errors="coerce"
        ).astype("Int64")

    if "num_correct" in normalized.columns:
        normalized["num_correct"] = pd.to_numeric(
            normalized["num_correct"], errors="coerce"
        ).astype("Int64")

    for question_column in question_columns:
        normalized[question_column] = (
            pd.to_numeric(normalized[question_column], errors="coerce")
            .fillna(0)
            .astype("Int64")
        )

    if "percent_correct" not in normalized.columns and {
        "num_correct",
        "num_questions",
    }.issubset(normalized.columns):
        normalized["percent_correct"] = (
            normalized["num_correct"] / normalized["num_questions"] * 100
        )

    if "student_name" not in normalized.columns:
        normalized["student_name"] = _build_student_name(normalized)

    if detected_segment is not None:
        normalized["segmento"] = normalized["segmento"].mask(
            normalized["segmento"] == "", detected_segment
        )

    return normalized


def _build_long_dataframe(
    df: pd.DataFrame, question_columns: tuple[str, ...]
) -> pd.DataFrame:
    if not question_columns:
        return pd.DataFrame()

    id_columns = [
        column
        for column in [
            "quiz_name",
            "unidade",
            "turma",
            "class_name",
            "zipgrade_id",
            "external_id",
            "first_name",
            "last_name",
            "student_name",
            "num_questions",
            "num_correct",
            "percent_correct",
            "key_version",
            "segmento",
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
    long_df["acertou"] = (
        pd.to_numeric(long_df["acertou"], errors="coerce").fillna(0).astype("Int64")
    )
    return long_df


def load_student_responses_schema(
    schema_path: str | Path = DEFAULT_STUDENT_RESPONSES_SCHEMA_PATH,
) -> dict[str, Any]:
    """Load the anchor schema for already-corrected student-response files."""

    path = Path(schema_path)
    if not path.exists():
        return {
            "required_columns": [
                "quiz_name",
                "class_name",
                "zipgrade_id",
                "external_id",
                "first_name",
                "last_name",
                "num_questions",
                "num_correct",
                "percent_correct",
            ],
            "minimum_question_columns": 1,
            "question_column_pattern": r"^Q\d+$",
        }

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_student_responses_schema(
    df: pd.DataFrame,
    schema: dict[str, Any],
) -> StudentResponsesValidationResult:
    """Validate normalized student-response dataframe against the anchor schema."""

    required_columns = tuple(schema.get("required_columns", []))
    missing_required_columns = tuple(
        column for column in required_columns if column not in df.columns
    )

    question_columns = _question_columns(df)
    minimum_question_columns = int(schema.get("minimum_question_columns", 1))
    if len(question_columns) < minimum_question_columns:
        missing_required_columns = missing_required_columns + ("question_columns",)

    detected_segment = None
    if "segmento" in df.columns:
        unique_segments = sorted(
            {
                value.strip()
                for value in df["segmento"].dropna().astype(str)
                if value.strip()
            }
        )
        if len(unique_segments) == 1:
            detected_segment = unique_segments[0]

    return StudentResponsesValidationResult(
        is_valid=not missing_required_columns,
        missing_required_columns=missing_required_columns,
        question_columns=question_columns,
        detected_segment=detected_segment,
    )


def _mock_student_responses_dataframe() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    classes = ["PDF1 2º seg", "PDF2 2º seg", "PDF4 3º seg", "CPP 3º seg"]
    segments = ["2º Segmento", "2º Segmento", "3º Segmento", "3º Segmento"]

    for index in range(12):
        class_name = classes[index % len(classes)]
        segmento = segments[index % len(segments)]
        question_values = {
            f"Q{question_number}": int((index + question_number) % 3 != 0)
            for question_number in range(1, 31)
        }
        num_correct = sum(question_values.values())
        rows.append(
            {
                "quiz_name": f"2026.1 - {segmento}",
                "class_name": class_name,
                "zipgrade_id": 90000 + index,
                "external_id": f"MOCK-{index:03d}",
                "first_name": f"Aluno {index + 1}",
                "last_name": "Mockado",
                "num_questions": 30,
                "num_correct": num_correct,
                "percent_correct": (num_correct / 30) * 100,
                "key_version": "",
                **question_values,
                "student_name": f"Aluno {index + 1} Mockado",
                "segmento": "2" if segmento.startswith("2") else "3",
            }
        )

    mock_df = pd.DataFrame(rows)
    return mock_df


def discover_student_response_files(
    upload_dir: str | Path = DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR,
) -> tuple[Path, ...]:
    """Return CSV files discovered in the student-responses upload directory."""

    upload_path = Path(upload_dir)
    if not upload_path.exists():
        return ()

    return tuple(
        sorted(
            (path for path in upload_path.glob("*.csv") if path.is_file()),
            key=lambda path: path.name.lower(),
        )
    )


def load_student_responses(
    csv_path: str | Path | None = None,
    upload_dir: str | Path = DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR,
    schema_path: str | Path = DEFAULT_STUDENT_RESPONSES_SCHEMA_PATH,
) -> StudentResponsesLoadResult:
    """Load one or more corrected student-response CSV files.

    When no CSV is available, the function returns a deterministic mock dataset
    so the dashboard can still be rendered during development.
    """

    if csv_path is not None:
        csv_path_object = Path(csv_path)
        csv_paths = (csv_path_object,) if csv_path_object.is_file() else ()
    else:
        csv_paths = discover_student_response_files(upload_dir)

    if not csv_paths:
        mock_df = _mock_student_responses_dataframe()
        question_columns = _question_columns(mock_df)
        long_df = _build_long_dataframe(mock_df, question_columns)
        validation = validate_student_responses_schema(
            mock_df, load_student_responses_schema(schema_path)
        )
        return StudentResponsesLoadResult(
            dataframe=mock_df,
            long_dataframe=long_df,
            source_label=MOCK_WARNING_TAG,
            source_files=(),
            uses_mock_data=True,
            warning_tag=MOCK_WARNING_TAG,
            validation=validation,
            question_columns=question_columns,
            detected_segment=validation.detected_segment,
        )

    frames = [_read_csv(csv_path_object) for csv_path_object in csv_paths]
    raw_df = pd.concat(frames, ignore_index=True)
    normalized_df = _normalize_values(_normalize_columns(raw_df))
    validation = validate_student_responses_schema(
        normalized_df, load_student_responses_schema(schema_path)
    )
    source_names = ", ".join(csv_path.name for csv_path in csv_paths)
    long_df = _build_long_dataframe(normalized_df, validation.question_columns)

    return StudentResponsesLoadResult(
        dataframe=normalized_df,
        long_dataframe=long_df,
        source_label=source_names,
        source_files=tuple(csv_paths),
        uses_mock_data=False,
        warning_tag=None,
        validation=validation,
        question_columns=validation.question_columns,
        detected_segment=validation.detected_segment,
    )


def load_student_responses_by_segment(
    root_path: str | Path = DEFAULT_STUDENT_RESPONSES_ROOT,
    schema_path: str | Path = DEFAULT_STUDENT_RESPONSES_SCHEMA_PATH,
) -> dict[str, list[StudentResponsesLoadResult]]:
    """Load all discovered student-response files grouped by segment."""

    root = Path(root_path)
    loaded: dict[str, list[StudentResponsesLoadResult]] = {"2": [], "3": []}

    for segment in loaded:
        segment_dir = root / f"{segment}_segmento"
        if not segment_dir.is_dir():
            continue

        for csv_path in sorted(segment_dir.glob("*.csv")):
            result = load_student_responses(csv_path, schema_path=schema_path)
            loaded[segment].append(result)

    return loaded

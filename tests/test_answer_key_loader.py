import pandas as pd
import pytest

from prisma_pedagogico.core.answer_key_loader import (
    load_answer_key,
    _extract_segment_from_filename,
    _extract_quiz_version_from_filename,
    discover_answer_keys,
    load_answer_keys_by_segment,
)


def test_load_answer_key_parses_semicolon_export(tmp_path):
    csv_path = tmp_path / "answer_key.csv"
    csv_path.write_text(
        (
            "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
            ";1;D;1;Identificacao do tema central,Português,EM13LP02\n"
            ";2;B;1;Matemática,EM13MAT09\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    assert result.validation.is_valid is True
    assert list(result.dataframe["question_number"].astype(int)) == [1, 2]
    assert list(result.dataframe["key_letter"]) == ["D", "B"]
    assert list(result.dataframe["point_value"].astype(int)) == [1, 1]
    assert result.dataframe.loc[0, "disciplina"] == "Português"
    assert result.dataframe.loc[1, "disciplina"] == "Matemática"


def test_load_answer_key_handles_comma_rows_with_extra_tag_columns(tmp_path):
    csv_path = tmp_path / "answer_key_malformed.csv"
    csv_path.write_text(
        (
            "Key Letter,Question Number,Response/Mapping,Point Value,Tags\n"
            ",1,D,1,Identificacao,Português,EM13LP02\n"
            ",2,C,1,Leitura de grafico,Matemática,EM13MAT09\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    assert result.validation.is_valid is True
    assert list(result.dataframe["question_number"].astype(int)) == [1, 2]
    assert list(result.dataframe["key_letter"]) == ["D", "C"]
    assert "Português" in result.dataframe.iloc[0]["tags"]
    assert "Matemática" in result.dataframe.iloc[1]["tags"]


def test_load_answer_key_sets_empty_disciplina_when_not_found(tmp_path):
    csv_path = tmp_path / "answer_key_no_subject.csv"
    pd.DataFrame(
        {
            "Key Letter": ["A"],
            "Question Number": [1],
            "Point Value": [1],
            "Tags": ["Habilidade X;Descritor Y"],
        }
    ).to_csv(csv_path, index=False, sep=";")

    result = load_answer_key(csv_path)

    assert result.validation.is_valid is True
    assert result.dataframe.loc[0, "disciplina"] == ""
    assert result.validation.rows_missing_disciplina == (1,)


def test_load_answer_key_collects_multiple_tag_columns_from_tags_onward(tmp_path):
    csv_path = tmp_path / "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv"
    csv_path.write_text(
        (
            "Key Letter,Question Number,Response/Mapping,Point Value,Tags,,\n"
            ",1,A,1,Matemática,Descritor XYZ,EM13MAT09\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    tags = result.dataframe.loc[0, "tags"]
    assert "Matemática" in tags
    assert "Descritor XYZ" in tags
    assert "EM13MAT09" in tags
    assert result.dataframe.loc[0, "disciplina"] == "Matemática"


def test_load_answer_key_flags_rows_missing_descriptor(tmp_path):
    csv_path = tmp_path / "answer_key_only_subject.csv"
    csv_path.write_text(
        (
            "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
            ";1;A;1;Português\n"
            ";2;B;1;Matemática\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    assert result.validation.is_valid is True
    assert result.validation.rows_missing_disciplina == ()
    assert result.validation.rows_missing_descritor == (1, 2)


def test_extract_segment_from_valid_filename():
    """Test segment extraction from standard filename pattern."""
    assert (
        _extract_segment_from_filename("quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv")
        == "2"
    )
    assert (
        _extract_segment_from_filename("quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv")
        == "3"
    )
    assert (
        _extract_segment_from_filename("quiz-2025.2 - 2 Segmento-AllAnswerKeys.csv")
        == "2"
    )
    assert (
        _extract_segment_from_filename("quiz-2025.2 - 3 Segmento-AllAnswerKeys.csv")
        == "3"
    )


def test_extract_segment_from_invalid_filename():
    """Test that None is returned for filenames not matching the pattern."""
    assert _extract_segment_from_filename("random_file.csv") is None
    assert _extract_segment_from_filename("quiz-2026.1.csv") is None
    assert _extract_segment_from_filename("gabarito.csv") is None


def test_load_answer_key_adds_segmento_from_filename(tmp_path):
    """Test that segmento is auto-extracted from filename and added to dataframe."""
    csv_path = tmp_path / "quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv"
    csv_path.write_text(
        (
            "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
            ";1;D;1;Identificacao do tema central,Português\n"
            ";2;B;1;Matemática,EM13MAT09\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    assert result.validation.is_valid is True
    assert all(result.dataframe["segmento"] == "3")


def test_load_answer_key_respects_explicit_segmento_override(tmp_path):
    """Test that explicit segmento parameter overrides filename extraction."""
    csv_path = tmp_path / "answer_key.csv"
    csv_path.write_text(
        (
            "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
            ";1;D;1;Português\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path, segmento="2")

    assert result.validation.is_valid is True
    assert result.dataframe.loc[0, "segmento"] == "2"


def test_discover_answer_keys_finds_csv_files(tmp_path):
    """Test that discover_answer_keys finds CSV files in segment directories."""
    # Create directory structure
    seg2_dir = tmp_path / "2_segmento"
    seg3_dir = tmp_path / "3_segmento"
    seg2_dir.mkdir()
    seg3_dir.mkdir()

    # Create some CSV files
    (seg2_dir / "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv").write_text("test")
    (seg2_dir / "quiz-2025.2 - 2 Segmento-AllAnswerKeys.csv").write_text("test")
    (seg3_dir / "quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv").write_text("test")

    discovery = discover_answer_keys(tmp_path)

    assert len(discovery["2"]) == 2
    assert len(discovery["3"]) == 1
    assert discovery["2"][0].name == "quiz-2025.2 - 2 Segmento-AllAnswerKeys.csv"
    assert discovery["2"][1].name == "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv"
    assert discovery["3"][0].name == "quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv"


def test_load_answer_keys_by_segment_loads_all_files(tmp_path):
    """Test that load_answer_keys_by_segment loads all discovered files by segment."""
    # Create directory structure and CSV files
    seg2_dir = tmp_path / "2_segmento"
    seg3_dir = tmp_path / "3_segmento"
    seg2_dir.mkdir()
    seg3_dir.mkdir()

    csv_content = (
        "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
        ";1;D;1;Português\n"
    )

    (seg2_dir / "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv").write_text(csv_content)
    (seg3_dir / "quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv").write_text(csv_content)

    # Create anchor schema for validation
    schema_path = tmp_path / "answer_key_schema.json"
    schema_path.write_text(
        (
            '{"required_columns": ["question_number", "key_letter", "point_value"], '
            '"optional_columns": ["tags", "disciplina", "segmento"]}'
        )
    )

    loaded = load_answer_keys_by_segment(tmp_path, schema_path)

    assert len(loaded["2"]) == 1
    assert len(loaded["3"]) == 1
    assert loaded["2"][0].validation.is_valid is True
    assert loaded["3"][0].validation.is_valid is True
    assert loaded["2"][0].dataframe.loc[0, "segmento"] == "2"
    assert loaded["3"][0].dataframe.loc[0, "segmento"] == "3"


def test_extract_quiz_version_from_valid_filenames():
    """Test quiz version extraction from standard filename patterns."""
    assert (
        _extract_quiz_version_from_filename(
            "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv"
        )
        == "2026.1"
    )
    assert (
        _extract_quiz_version_from_filename(
            "quiz-2025.2 - 3 Segmento-AllAnswerKeys.csv"
        )
        == "2025.2"
    )
    assert (
        _extract_quiz_version_from_filename(
            "quiz-2024.1 - 2 Segmento-AllAnswerKeys.csv"
        )
        == "2024.1"
    )


def test_extract_quiz_version_from_invalid_filenames():
    """Test that None is returned for filenames without a recognizable quiz version."""
    assert _extract_quiz_version_from_filename("random_file.csv") is None
    assert _extract_quiz_version_from_filename("gabarito.csv") is None
    assert _extract_quiz_version_from_filename("AllAnswerKeys.csv") is None


def test_load_answer_key_populates_source_filename_and_quiz_version(tmp_path):
    """Test that load_answer_key populates source_filename and quiz_version fields."""
    csv_path = tmp_path / "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv"
    csv_path.write_text(
        (
            "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
            ";1;A;1;Português\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    assert result.source_filename == "quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv"
    assert result.quiz_version == "2026.1"


def test_load_answer_key_quiz_version_is_none_for_non_standard_filename(tmp_path):
    """Test that quiz_version is None when filename does not follow the convention."""
    csv_path = tmp_path / "answer_key.csv"
    csv_path.write_text(
        (
            "Key Letter;Question Number;Response/Mapping;Point Value;Tags\n"
            ";1;A;1;Português\n"
        ),
        encoding="utf-8",
    )

    result = load_answer_key(csv_path)

    assert result.source_filename == "answer_key.csv"
    assert result.quiz_version is None

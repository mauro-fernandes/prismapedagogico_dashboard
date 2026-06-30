import pandas as pd

from prisma_pedagogico.core.analysis import (
    build_class_performance_summary,
    build_question_accuracy_summary,
    build_response_dashboard_metrics,
    build_turma_performance_summary,
)
from prisma_pedagogico.core.student_responses_loader import (
    discover_student_response_files,
    load_student_responses,
    load_student_responses_by_segment,
)


def test_load_student_responses_parses_standard_export(tmp_path):
    csv_path = tmp_path / "quiz-2026.1 - 3 Segmento-standard20180510.csv"
    pd.DataFrame(
        {
            "Quiz Name": ["2026.1 - 3º Segmento", "2026.1 - 3º Segmento"],
            "Class": ["PDF4 3º seg", "PDF4 3º seg"],
            "ZipGrade ID": [86712, 184484],
            "External Id": ["PDF4-001", "PDF4-002"],
            "First Name": ["Ana", "Bruno"],
            "Last Name": ["Silva", "Souza"],
            "Num Questions": [3, 3],
            "Num Correct": [2, 3],
            "Percent Correct": [66.6666666667, 100.0],
            "Key Version": ["", ""],
            "Q1": [1, 1],
            "Q2": [0, 1],
            "Q3": [1, 1],
        }
    ).to_csv(csv_path, index=False)

    result = load_student_responses(csv_path)

    assert result.uses_mock_data is False
    assert result.validation.is_valid is True
    assert result.detected_segment == "3"
    assert result.question_columns == ("Q1", "Q2", "Q3")
    assert result.dataframe.loc[0, "student_name"] == "Ana Silva"
    assert result.dataframe.loc[0, "unidade"] == "PDF4 3º seg"
    assert result.dataframe.loc[0, "turma"] == "PDF4-001"
    assert result.dataframe.loc[0, "segmento"] == "3"
    assert result.long_dataframe.shape[0] == 6


def test_load_student_responses_handles_semicolon_export(tmp_path):
    csv_path = tmp_path / "quiz-2026.1 - 2 Segmento-standard.csv"
    csv_path.write_text(
        (
            "Quiz Name;Class;ZipGrade ID;External Id;First Name;Last Name;Num Questions;Num Correct;Percent Correct;Key Version;Q1;Q2\n"
            "2026.1 - 2º Segmento;PDF1 2º seg;1;A1;Maria;Lima;2;1;50;;1;0\n"
        ),
        encoding="utf-8",
    )

    result = load_student_responses(csv_path)

    assert result.validation.is_valid is True
    assert result.detected_segment == "2"
    assert list(result.dataframe["Q1"]) == [1]
    assert list(result.dataframe["Q2"]) == [0]


def test_build_response_dashboard_metrics_and_summaries(tmp_path):
    csv_path = tmp_path / "quiz-2026.1 - 3 Segmento-standard20180510.csv"
    pd.DataFrame(
        {
            "Quiz Name": ["2026.1 - 3º Segmento", "2026.1 - 3º Segmento"],
            "Class": ["PDF4 3º seg", "PDF2 3º seg"],
            "ZipGrade ID": [86712, 184484],
            "External Id": ["PDF4-001", "PDF2-001"],
            "First Name": ["Ana", "Bruno"],
            "Last Name": ["Silva", "Souza"],
            "Num Questions": [3, 3],
            "Num Correct": [2, 1],
            "Percent Correct": [66.6666666667, 33.3333333333],
            "Key Version": ["", ""],
            "Q1": [1, 0],
            "Q2": [0, 1],
            "Q3": [1, 0],
        }
    ).to_csv(csv_path, index=False)

    result = load_student_responses(csv_path)
    metrics = build_response_dashboard_metrics(result.dataframe)
    question_summary = build_question_accuracy_summary(result.dataframe)
    unidade_summary = build_class_performance_summary(result.dataframe)
    turma_summary = build_turma_performance_summary(result.dataframe)

    assert metrics["total_alunos"] == 2
    assert metrics["media_questoes_certas"] == 1.5
    assert round(metrics["media_acertos"], 1) == 50.0
    assert list(question_summary["question_number"].astype(int)) == [1, 2, 3]
    assert round(question_summary.loc[0, "percentual_acerto"], 1) == 50.0
    assert set(unidade_summary["unidade"]) == {"PDF4 3º seg", "PDF2 3º seg"}
    assert set(turma_summary["turma"]) == {"PDF4-001", "PDF2-001"}


def test_discover_student_response_files_and_batch_loading(tmp_path):
    seg2_dir = tmp_path / "2_segmento"
    seg3_dir = tmp_path / "3_segmento"
    seg2_dir.mkdir()
    seg3_dir.mkdir()

    seg2_content = (
        "Quiz Name,Class,ZipGrade ID,External Id,First Name,Last Name,Num Questions,Num Correct,Percent Correct,Key Version,Q1\n"
        "2026.1 - 2º Segmento,PDF1 2º seg,1,A1,Maria,Lima,1,1,100,,1\n"
    )
    seg3_content = (
        "Quiz Name,Class,ZipGrade ID,External Id,First Name,Last Name,Num Questions,Num Correct,Percent Correct,Key Version,Q1\n"
        "2026.1 - 3º Segmento,PDF1 3º seg,1,A1,Maria,Lima,1,1,100,,1\n"
    )
    (seg2_dir / "quiz-2026.1 - 2 Segmento-standard.csv").write_text(
        seg2_content, encoding="utf-8"
    )
    (seg3_dir / "quiz-2026.1 - 3 Segmento-standard.csv").write_text(
        seg3_content, encoding="utf-8"
    )

    discovery = discover_student_response_files(tmp_path / "missing")
    assert discovery == ()

    batch = load_student_responses_by_segment(tmp_path)
    assert len(batch["2"]) == 1
    assert len(batch["3"]) == 1
    assert batch["2"][0].detected_segment == "2"
    assert batch["3"][0].detected_segment == "3"


def test_load_student_responses_from_upload_dir_with_both_segments(tmp_path):
    seg2_content = (
        "Quiz Name,Class,ZipGrade ID,External Id,First Name,Last Name,Num Questions,Num Correct,Percent Correct,Key Version,Q1\n"
        "2026.1 - 2º Segmento,PDF1 2º seg,1,A1,Maria,Lima,1,1,100,,1\n"
    )
    seg3_content = (
        "Quiz Name,Class,ZipGrade ID,External Id,First Name,Last Name,Num Questions,Num Correct,Percent Correct,Key Version,Q1\n"
        "2026.1 - 3º Segmento,PDF1 3º seg,2,B2,Joao,Souza,1,0,0,,0\n"
    )

    (tmp_path / "quiz-2026.1 - 2 Segmento-standard.csv").write_text(
        seg2_content, encoding="utf-8"
    )
    (tmp_path / "quiz-2026.1 - 3 Segmento-standard.csv").write_text(
        seg3_content, encoding="utf-8"
    )

    result = load_student_responses(upload_dir=tmp_path)

    assert result.validation.is_valid is True
    assert len(result.dataframe) == 2
    assert set(result.dataframe["segmento"].astype(str)) == {"2", "3"}
    # Mixed dataset should not report a single detected_segment value.
    assert result.detected_segment is None

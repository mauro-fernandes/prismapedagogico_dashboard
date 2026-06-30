import pandas as pd

from prisma_pedagogico.shared import (
    _build_filter_options,
    _select_answer_key_for_segment,
    make_report_context_key,
    should_open_upload_dialog,
)
from prisma_pedagogico.core.answer_key_loader import (
    AnswerKeyLoadResult,
    AnswerKeyValidationResult,
)


def test_should_open_upload_dialog_opens_when_there_is_no_csv():
    assert should_open_upload_dialog(False, False) is True


def test_should_open_upload_dialog_opens_when_button_is_clicked():
    assert should_open_upload_dialog(True, True) is True


def test_should_open_upload_dialog_stays_closed_when_csv_exists_and_button_is_not_clicked():
    assert should_open_upload_dialog(True, False) is False


def test_build_filter_options_scopes_unidades_and_turmas_to_segmento():
    df = pd.DataFrame(
        {
            "segmento": ["2", "2", "3", "3"],
            "unidade": ["U1", "U2", "U1", "U3"],
            "turma": ["T1", "T2", "T3", "T4"],
        }
    )

    unidades, turmas = _build_filter_options(df, "2")
    _, turmas_unidade = _build_filter_options(df, "2", "U1")

    assert unidades == ["Todas", "U1", "U2"]
    assert turmas == ["Todas", "T1", "T2"]
    assert turmas_unidade == ["Todas", "T1"]


def _make_answer_key_result(quiz_version: str | None) -> AnswerKeyLoadResult:
    return AnswerKeyLoadResult(
        dataframe=pd.DataFrame(),
        validation=AnswerKeyValidationResult(
            is_valid=True, missing_required_columns=()
        ),
        source_filename=(
            f"quiz-{quiz_version} - 2 Segmento-AllAnswerKeys.csv"
            if quiz_version
            else "answer_key.csv"
        ),
        quiz_version=quiz_version,
    )


def test_select_answer_key_returns_none_when_no_valid_keys():
    assert _select_answer_key_for_segment([], "2") is None


def test_select_answer_key_returns_single_key_without_ui():
    key = _make_answer_key_result("2026.1")
    result = _select_answer_key_for_segment([key], "2")
    assert result is key


def test_make_report_context_key_is_deterministic():
    assert make_report_context_key("2", "T1", "U1") == make_report_context_key(
        "2", "T1", "U1"
    )


def test_make_report_context_key_differs_on_different_parts():
    assert make_report_context_key("2", "T1") != make_report_context_key("3", "T1")


def test_make_report_context_key_strips_whitespace():
    assert make_report_context_key(" 2 ", "T1") == make_report_context_key("2", "T1")

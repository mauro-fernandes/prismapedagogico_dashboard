"""Reusable PDF section builders for report assembly.

Each function receives an ``fpdf.FPDF`` instance and draws directly onto it.
Functions do NOT create the FPDF object — that responsibility belongs to
``builder.py``, which orchestrates sections into a complete report.

All dimensions are in millimeters (fpdf2 default unit).
"""

from __future__ import annotations

from datetime import datetime
import io
from pathlib import Path
from typing import Any, Mapping

import pandas as pd
import plotly.graph_objects as go
from fpdf import FPDF

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_FONT = "Helvetica"
_REPORT_TITLE = "Relat\u00f3rio Diagn\u00f3stico de Desempenho"

_INTRO_TEXT = (
    "Este documento apresenta o diagn\u00f3stico de desempenho dos estudantes com base nos "
    "resultados da avalia\u00e7\u00e3o diagn\u00f3stica aplicada no per\u00edodo indicado. Os dados aqui "
    "apresentados t\u00eam como objetivo subsidiar o planejamento de interven\u00e7\u00f5es pedag\u00f3gicas "
    "focalizadas, identificando descritores e habilidades que demandam refor\u00e7o, bem como "
    "reconhecendo avan\u00e7os alcan\u00e7ados. Recomenda-se que este relat\u00f3rio seja utilizado como "
    "instrumento de trabalho nos conselhos de classe e reuni\u00f5es de coordena\u00e7\u00e3o, servindo "
    "de base para o registro das a\u00e7\u00f5es de interven\u00e7\u00e3o planejadas e realizadas."
)


# ---------------------------------------------------------------------------
# Header / Footer (called automatically by fpdf2 on each page)
# ---------------------------------------------------------------------------


class ReportPDF(FPDF):
    """FPDF subclass with automatic header/footer for Prisma reports."""

    def __init__(
        self,
        school_name: str = "CED 01 \u2014 Centro Educacional 01",
        report_title: str = _REPORT_TITLE,
        subtitle: str = "",
        logo_path: str | Path | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.core_fonts_encoding = "cp1252"
        self.school_name = school_name
        self.report_title = report_title
        self.subtitle = subtitle
        self.logo_path = Path(logo_path) if logo_path else None
        self._generation_ts = datetime.now().strftime("%d/%m/%Y às %H:%M")

    def header(self) -> None:  # noqa: D401 — fpdf2 hook
        # Logo (left-aligned, if available)
        if self.logo_path and self.logo_path.exists():
            self.image(str(self.logo_path), x=10, y=8, h=14)

        # School name + report title (centered)
        self.set_font(_DEFAULT_FONT, "B", 12)
        self.cell(0, 6, self.school_name, new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_font(_DEFAULT_FONT, "", 10)
        self.cell(0, 5, self.report_title, new_x="LMARGIN", new_y="NEXT", align="C")

        if self.subtitle:
            self.set_font(_DEFAULT_FONT, "I", 9)
            self.cell(0, 5, self.subtitle, new_x="LMARGIN", new_y="NEXT", align="C")

        # Generation timestamp (right-aligned, small)
        self.set_font(_DEFAULT_FONT, "I", 7)
        self.set_text_color(120, 120, 120)
        self.cell(
            0,
            4,
            f"Gerado em {self._generation_ts}",
            new_x="LMARGIN",
            new_y="NEXT",
            align="R",
        )
        self.set_text_color(0, 0, 0)

        # Thin line below header
        self.set_draw_color(180, 180, 180)
        self.line(10, self.get_y() + 1, self.w - 10, self.get_y() + 1)
        self.ln(6)

    def footer(self) -> None:  # noqa: D401 — fpdf2 hook
        self.set_y(-15)
        self.set_font(_DEFAULT_FONT, "I", 7)
        self.set_text_color(120, 120, 120)

        usable_w = self.w - self.l_margin - self.r_margin
        left_w = 78
        right_w = 52
        center_w = max(40, usable_w - left_w - right_w)

        self.set_x(self.l_margin)

        # Left: confidentiality
        self.cell(
            left_w,
            5,
            "Documento de uso interno — Coord. Pedagógica",
            align="L",
        )

        # Center: page number
        self.cell(
            center_w,
            5,
            f"P\u00e1gina {self.page_no()}/{{nb}}",
            align="C",
        )

        # Right: generation date
        self.cell(right_w, 5, f"Gerado em {self._generation_ts}", align="R")

        self.set_text_color(0, 0, 0)  # reset


# ---------------------------------------------------------------------------
# Document identification block (page 1)
# ---------------------------------------------------------------------------


def add_identification_block(
    pdf: FPDF,
    fields: Mapping[str, str],
) -> None:
    """Render the document identification table on the current page.

    Args:
        pdf: The FPDF instance to draw on.
        fields: Mapping of field labels to values, e.g.
            ``{"Segmento": "2º Segmento EJA", "Turma": "PDF1", ...}``.
    """
    pdf.set_font(_DEFAULT_FONT, "B", 10)
    pdf.cell(0, 7, "Identifica\u00e7\u00e3o", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font(_DEFAULT_FONT, "", 9)
    col_w = 45  # label column width
    val_w = pdf.w - pdf.l_margin - pdf.r_margin - col_w

    for label, value in fields.items():
        pdf.set_font(_DEFAULT_FONT, "B", 9)
        pdf.cell(col_w, 6, label, border="TB")
        pdf.set_font(_DEFAULT_FONT, "", 9)
        pdf.cell(val_w, 6, str(value), border="TB", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)


# ---------------------------------------------------------------------------
# Introductory text
# ---------------------------------------------------------------------------


def add_intro_text(pdf: FPDF, text: str = _INTRO_TEXT) -> None:
    """Render the introductory paragraph explaining the document purpose."""
    pdf.set_font(_DEFAULT_FONT, "I", 9)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(0, 5, text)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)


# ---------------------------------------------------------------------------
# Section heading
# ---------------------------------------------------------------------------


def add_section_heading(pdf: FPDF, title: str) -> None:
    """Render a section heading with a colored left bar."""
    pdf.set_fill_color(37, 99, 235)  # blue accent
    pdf.rect(pdf.l_margin, pdf.get_y(), 3, 7, style="F")
    pdf.set_x(pdf.l_margin + 5)
    pdf.set_font(_DEFAULT_FONT, "B", 11)
    pdf.cell(0, 7, title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


# ---------------------------------------------------------------------------
# KPI block
# ---------------------------------------------------------------------------


def add_kpi_block(
    pdf: FPDF,
    metricas: Mapping[str, float | int],
) -> None:
    """Render the headline KPI metrics as a horizontal card row.

    Args:
        pdf: The FPDF instance.
        metricas: Dict with keys: total_alunos, media_acertos,
            mediana_acertos, media_questoes_certas.
    """
    add_section_heading(pdf, "Indicadores Gerais")

    cards = [
        ("Total de Alunos", str(metricas.get("total_alunos", 0))),
        ("M\u00e9dia de Acertos", f"{metricas.get('media_acertos', 0):.1f}%"),
        ("Mediana de Acertos", f"{metricas.get('mediana_acertos', 0):.1f}%"),
        (
            "M\u00e9dia Quest\u00f5es Certas",
            f"{metricas.get('media_questoes_certas', 0):.1f}",
        ),
    ]

    card_w = (pdf.w - pdf.l_margin - pdf.r_margin) / len(cards)
    start_y = pdf.get_y()

    for i, (label, value) in enumerate(cards):
        x = pdf.l_margin + i * card_w

        # Card background
        pdf.set_fill_color(245, 245, 245)
        pdf.rect(x + 1, start_y, card_w - 2, 16, style="F")

        # Value (large)
        pdf.set_xy(x + 1, start_y + 1)
        pdf.set_font(_DEFAULT_FONT, "B", 14)
        pdf.cell(card_w - 2, 8, value, align="C")

        # Label (small)
        pdf.set_xy(x + 1, start_y + 9)
        pdf.set_font(_DEFAULT_FONT, "", 7)
        pdf.cell(card_w - 2, 5, label, align="C")

    pdf.set_y(start_y + 20)


# ---------------------------------------------------------------------------
# Chart image embedding
# ---------------------------------------------------------------------------


def add_chart_image(
    pdf: FPDF,
    fig: go.Figure,
    *,
    width: int = 900,
    height: int = 450,
    scale: int = 2,
    pdf_width: float | None = None,
    title: str | None = None,
    caption: str | None = None,
) -> None:
    """Export a Plotly figure to PNG via kaleido and embed it in the PDF.

    Args:
        pdf: The FPDF instance.
        fig: A Plotly Figure (from ``build_*_figure()``).
        width: Image width in pixels before scaling.
        height: Image height in pixels before scaling.
        scale: Kaleido scale factor for crispness (2 = retina).
        pdf_width: Width in mm to occupy in the PDF. Defaults to full
            printable width.
        title: Optional section heading above the chart.
        caption: Optional caption below the chart.
    """
    if title:
        add_section_heading(pdf, title)

    # Increase bottom margin for static export so axis titles don't overlap
    # tick labels. We work on a copy to avoid mutating the caller's figure.
    import copy

    export_fig = copy.deepcopy(fig)
    cur_margin = export_fig.layout.to_plotly_json().get("margin", {})
    export_fig.update_layout(
        margin=dict(
            l=cur_margin.get("l", 80),
            r=cur_margin.get("r", 80),
            t=cur_margin.get("t", 60),
            b=cur_margin.get("b", 80) + 40,
        )
    )

    png_bytes = export_fig.to_image(
        format="png",
        width=width,
        height=height,
        scale=scale,
    )

    usable_w = pdf_width or (pdf.w - pdf.l_margin - pdf.r_margin)
    # Compute height to maintain aspect ratio
    aspect = height / width
    img_h = usable_w * aspect

    # Check if we need a page break
    if pdf.get_y() + img_h + 10 > pdf.h - pdf.b_margin:
        pdf.add_page()

    img_stream = io.BytesIO(png_bytes)
    pdf.image(img_stream, x=pdf.l_margin, w=usable_w, h=img_h)
    pdf.ln(2)

    if caption:
        pdf.set_font(_DEFAULT_FONT, "I", 7)
        pdf.set_text_color(100, 100, 100)
        pdf.multi_cell(0, 4, caption)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)


# ---------------------------------------------------------------------------
# Data table (generic)
# ---------------------------------------------------------------------------


def add_data_table(
    pdf: FPDF,
    df: "pd.DataFrame",
    *,
    title: str | None = None,
    col_widths: list[float] | None = None,
    max_rows: int = 60,
    highlight_col: str | None = None,
    highlight_colors: dict[str, tuple[int, int, int]] | None = None,
) -> None:
    """Render a pandas DataFrame as a table in the PDF.

    Args:
        pdf: The FPDF instance.
        df: The DataFrame to render (all columns will be shown).
        title: Optional section heading above the table.
        col_widths: Custom column widths in mm. If None, distributes evenly.
        max_rows: Maximum number of data rows per page before adding a new page.
        highlight_col: Column name whose value drives row background color.
        highlight_colors: Mapping value → (R, G, B) for row fill.
    """
    import pandas as _pd  # lazy import to avoid top-level cost

    if df.empty:
        return

    if title:
        add_section_heading(pdf, title)

    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    cols = list(df.columns)
    if col_widths and len(col_widths) == len(cols):
        widths = col_widths
    else:
        widths = [usable_w / len(cols)] * len(cols)

    row_h = 5.5
    header_h = 6.5

    def _draw_header() -> None:
        pdf.set_font(_DEFAULT_FONT, "B", 7)
        pdf.set_fill_color(37, 99, 235)
        pdf.set_text_color(255, 255, 255)
        for i, col_name in enumerate(cols):
            pdf.cell(widths[i], header_h, str(col_name), border=1, fill=True, align="C")
        pdf.ln()
        pdf.set_text_color(0, 0, 0)

    _draw_header()
    pdf.set_font(_DEFAULT_FONT, "", 7)

    hl_colors = highlight_colors or {}

    for row_idx, (_, row) in enumerate(df.iterrows()):
        if row_idx > 0 and row_idx % max_rows == 0:
            pdf.add_page()
            _draw_header()
            pdf.set_font(_DEFAULT_FONT, "", 7)

        # Need a page break?
        if pdf.get_y() + row_h > pdf.h - pdf.b_margin:
            pdf.add_page()
            _draw_header()
            pdf.set_font(_DEFAULT_FONT, "", 7)

        # Row fill color
        fill = False
        if highlight_col and highlight_col in cols:
            val = str(row[highlight_col])
            if val in hl_colors:
                r, g, b = hl_colors[val]
                pdf.set_fill_color(r, g, b)
                fill = True
            else:
                # Alternate soft gray for readability
                if row_idx % 2 == 1:
                    pdf.set_fill_color(245, 245, 245)
                    fill = True
        elif row_idx % 2 == 1:
            pdf.set_fill_color(245, 245, 245)
            fill = True

        for i, col_name in enumerate(cols):
            cell_val = row[col_name]
            if isinstance(cell_val, float):
                text = f"{cell_val:.1f}"
            else:
                text = str(cell_val) if _pd.notna(cell_val) else ""
            pdf.cell(widths[i], row_h, text, border=1, fill=fill, align="C")
        pdf.ln()

    pdf.ln(3)


# ---------------------------------------------------------------------------
# Free-text paragraph block
# ---------------------------------------------------------------------------


def add_text_block(
    pdf: FPDF,
    text: str,
    *,
    title: str | None = None,
) -> None:
    """Render a free-text paragraph, optionally with a section heading."""
    if title:
        add_section_heading(pdf, title)
    pdf.set_font(_DEFAULT_FONT, "", 9)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 5, text)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)


# ---------------------------------------------------------------------------
# Lined blank area for handwritten notes
# ---------------------------------------------------------------------------


def add_lined_area(
    pdf: FPDF,
    *,
    title: str | None = None,
    num_lines: int = 8,
) -> None:
    """Add a section with horizontal lines for handwritten notes.

    Args:
        pdf: The FPDF instance.
        title: Optional heading.
        num_lines: Number of blank lines to draw.
    """
    if title:
        add_section_heading(pdf, title)

    line_spacing = 8
    x_start = pdf.l_margin
    x_end = pdf.w - pdf.r_margin

    for _ in range(num_lines):
        y = pdf.get_y()
        if y + line_spacing > pdf.h - pdf.b_margin:
            pdf.add_page()
            y = pdf.get_y()
        pdf.set_draw_color(200, 200, 200)
        pdf.line(x_start, y + line_spacing - 1, x_end, y + line_spacing - 1)
        pdf.set_y(y + line_spacing)

    pdf.ln(3)


# ---------------------------------------------------------------------------
# Signature block
# ---------------------------------------------------------------------------


def add_signature_block(
    pdf: FPDF,
    roles: list[str] | None = None,
) -> None:
    """Add signature lines at the end of the report.

    Args:
        pdf: The FPDF instance.
        roles: List of role labels (e.g. ["Coordenador(a)", "Professor(a)"]).
            Defaults to ["Coordenador(a) Pedagogico(a)", "Professor(a)"].
    """
    if roles is None:
        roles = ["Coordenador(a) Pedagogico(a)", "Professor(a)"]

    pdf.ln(10)

    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    sig_w = usable_w / len(roles)
    line_w = sig_w * 0.7
    start_y = pdf.get_y()

    if start_y + 30 > pdf.h - pdf.b_margin:
        pdf.add_page()
        start_y = pdf.get_y() + 10

    for i, role in enumerate(roles):
        center_x = pdf.l_margin + i * sig_w + sig_w / 2

        # Signature line
        pdf.set_draw_color(80, 80, 80)
        pdf.line(
            center_x - line_w / 2,
            start_y + 15,
            center_x + line_w / 2,
            start_y + 15,
        )

        # Role label
        pdf.set_font(_DEFAULT_FONT, "", 8)
        pdf.set_xy(center_x - sig_w / 2, start_y + 17)
        pdf.cell(sig_w, 5, role, align="C")

    pdf.set_y(start_y + 25)

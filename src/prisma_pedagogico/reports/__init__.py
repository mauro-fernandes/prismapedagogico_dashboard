"""PDF report generation for Prisma Pedagógico.

This package produces PDF reports (by turma, unidade, or aluno) for
supervisors and coordinators.  It imports from ``core/`` for data logic
and from ``components/charts.py`` for pure ``build_*_figure()`` functions,
but **never** imports Streamlit.
"""

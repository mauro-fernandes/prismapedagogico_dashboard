"""Secondary navigation navbar component with anchor links and dynamic positioning."""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components


# CSS & JS assets for the secondary navbar
_NAVBAR_STYLES = """
<style>
:root {
    --pp-nav-left: 1rem;
    --pp-nav-width: calc(100vw - 2rem);
}
.secondary-navbar {
    position: fixed;
    top: 2.875rem;
    left: var(--pp-nav-left);
    width: var(--pp-nav-width);
    box-sizing: border-box;
    overflow: hidden;
    background: rgba(255, 255, 255, 0.92);
    backdrop-filter: blur(4px);
    border-bottom: 1px solid #E7EBF2;
    padding: 0.5rem 1.25rem;
    z-index: 999990;        /* acima do toolbar nativo do Streamlit */
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 0.4rem;
}
.nav-item {
    text-decoration: none !important;
    color: var(--text-color, #31333F) !important;
    background: #F0F2F6;
    border: 1px solid #E6EAF1;
    border-radius: 0.5rem;
    padding: 0.35rem 0.7rem;
    font-size: 0.9rem;
    line-height: 1.1;
    transition: all 120ms ease;
}
.nav-item:hover {
    background: #E7EEF9;
    border-color: #B8C9E6;
    color: #153B73 !important;
}
.main-content {
    margin-top: 5.5rem;     /* toolbar nativo (~2.875rem) + navbar (~2.5rem) */
}
/* Aplica no elemento que realmente recebe o id da âncora no Streamlit */
#unidades,
#turmas,
#faixas,
#disciplinas,
#acuracia,
#gargalos,
#ranking,
#descritores {
    scroll-margin-top: 7rem;
}
</style>
"""

_NAVBAR_SCRIPT = """
<script>
(function () {
    const parentWindow = window.parent;
    const parentDoc = parentWindow.document;
    const rootStyle = parentDoc.documentElement.style;
    const MAX_WIDTH_PX = 1152; // 72rem

    function getBlockContainer() {
        return (
            parentDoc.querySelector('[data-testid="stAppViewContainer"] [data-testid="stAppViewBlockContainer"]') ||
            parentDoc.querySelector('[data-testid="stAppViewContainer"] .block-container')
        );
    }

    function syncNavbarPosition() {
        const block = getBlockContainer();
        if (!block) return;

        const rect = block.getBoundingClientRect();
        const width = Math.min(MAX_WIDTH_PX, Math.max(320, rect.width));
        const left = Math.max(0, rect.left + (rect.width - width) / 2);

        rootStyle.setProperty('--pp-nav-left', `${left}px`);
        rootStyle.setProperty('--pp-nav-width', `${Math.max(0, width)}px`);
    }

    syncNavbarPosition();
    parentWindow.addEventListener('resize', syncNavbarPosition, { passive: true });

    const resizeObserver = new parentWindow.ResizeObserver(syncNavbarPosition);
    const block = getBlockContainer();
    if (block) resizeObserver.observe(block);

    const sidebar = parentDoc.querySelector('[data-testid="stSidebar"]');
    if (sidebar) resizeObserver.observe(sidebar);

    const mutationObserver = new parentWindow.MutationObserver(syncNavbarPosition);
    mutationObserver.observe(parentDoc.body, {
        subtree: true,
        attributes: true,
        attributeFilter: ['class', 'style', 'aria-expanded'],
    });

    parentWindow.setTimeout(syncNavbarPosition, 120);
    parentWindow.setTimeout(syncNavbarPosition, 400);
})();
</script>
"""

_NAVBAR_HTML = """
<div class="secondary-navbar">
    <a class="nav-item" href="#painel-de-inteligencia-pedagogica-ced-01">🏠 Início</a>
    <a class="nav-item" href="#unidades">📐 Unidades</a>
    <a class="nav-item" href="#turmas">🏫 Turmas</a>
    <a class="nav-item" href="#faixas">📶 Faixas</a>
    <a class="nav-item" href="#disciplinas">📊 Disciplinas</a>
    <a class="nav-item" href="#acuracia">🎯 Acurácia</a>
    <a class="nav-item" href="#gargalos">🚨 Gargalos</a>
    <a class="nav-item" href="#ranking">🏁 Ranking</a>
    <a class="nav-item" href="#descritores">📚 Descritores</a>
</div>
"""


def render_anchor_navbar() -> None:
    """Render a fixed secondary navbar positioned below Streamlit's header.

    The navbar is dynamically positioned to align with the main content container,
    and automatically resynchronizes when the sidebar is toggled or the window is resized.

    Features:
    - Fixed position relative to main content (follows sidebar toggle)
    - Anchor links to all major chart sections
    - Responsive design with proper spacing
    - Auto-sync via ResizeObserver and MutationObserver
    """
    st.markdown(_NAVBAR_STYLES, unsafe_allow_html=True)
    st.markdown(_NAVBAR_HTML, unsafe_allow_html=True)

    components.html(_NAVBAR_SCRIPT, height=0)

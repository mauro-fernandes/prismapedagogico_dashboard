# Plano de Melhorias — Prisma Pedagógico (CED 01 - EJA)

> **Última atualização:** 2026-05-15  
> **Auditoria de código:** realizada via Copilot (GitHub Copilot / Claude Sonnet 4.6)

---

## Legenda de Status

| Ícone | Significado                                       |
| ----- | ------------------------------------------------- |
| ✅    | Implementado e verificado via código              |
| 🧪    | Implementado, verificado via testes automatizados |
| 👁️    | Requer verificação manual                         |
| ❌    | Não implementado                                  |
| 📋    | Planejado / backlog                               |

---

## Fase 1 — Fundação ✅

> Infraestrutura de carregamento de dados, gabarito, scoring e navegação multipágina.

| Item                                                      | Status | Arquivo(s) principal(is)                |
| --------------------------------------------------------- | ------ | --------------------------------------- |
| Carregamento de respostas dos alunos (CSV multi-segmento) | ✅     | `core/student_responses_loader.py`      |
| Carregamento do gabarito com tags/descritores             | ✅     | `core/answer_key_loader.py`             |
| Scoring: acertos por questão                              | ✅     | `core/scorer.py`                        |
| Detecção automática de segmento (2º/3º)                   | ✅     | `core/answer_key_loader.py` `shared.py` |
| Navegação multipágina (`st.navigation`)                   | ✅     | `app.py`                                |
| CLI (`prisma-pedagogico`)                                 | ✅     | `cli.py`                                |
| Seleção de gabarito por versão do quiz                    | ✅     | `shared.py`                             |

---

## Fase 1.5 — Integração no App ✅

> Dashboard funcional com filtros, métricas e charts básicos.

| Item                                             | Status | Arquivo(s) principal(is)                                           |
| ------------------------------------------------ | ------ | ------------------------------------------------------------------ |
| Filtros: Segmento, Unidade, Turma, Disciplina    | ✅     | `pages/turma.py` `shared.py`                                       |
| KPIs de turma (total alunos, taxa acertos, etc.) | ✅     | `components/metrics.py` `core/analysis.py`                         |
| Gráfico de desempenho por unidade                | ✅     | `components/charts.py` → `render_unidade_performance_bar()`        |
| Gráfico de desempenho por turma (barras)         | ✅     | `components/charts.py` → `render_turma_performance_bar()`          |
| Gráfico boxplot por turma                        | ✅     | `components/charts.py` → `render_turma_performance_box()`          |
| Gráfico de acurácia por questão                  | ✅     | `components/charts.py` → `render_question_accuracy_bar()`          |
| Gráfico de gargalos pedagógicos                  | ✅     | `components/charts.py` → `render_gargalo_bar()`                    |
| Gráfico de faixas de desempenho                  | ✅     | `components/charts.py` → `render_performance_bands_bar()`          |
| Gráfico comparativo por disciplina/turma         | ✅     | `components/charts.py` → `render_discipline_comparison_by_turma()` |
| Gráfico de descritores                           | ✅     | `components/charts.py` → `render_descriptor_performance_bar()`     |
| Navbar secundária com âncoras                    | ✅     | `components/navbar.py`                                             |
| Sidebar retrátil sem sobreposição da navbar      | ✅     | `components/navbar.py` (JS ResizeObserver)                         |

---

## Fase 2 — Analytics Avançados ✅

> Heatmap aluno × questão, índice de discriminação, ranking completo.

| Item                                                           | Status | Arquivo(s) principal(is)                                     |
| -------------------------------------------------------------- | ------ | ------------------------------------------------------------ |
| Heatmap aluno × questão (verde/vermelho)                       | ✅     | `components/charts.py` → `build_student_question_heatmap()`  |
| Heatmap incluído no relatório PDF                              | ✅     | `reports/builder.py` linha 211–218                           |
| Índice de discriminação por questão                            | ✅     | `core/analysis.py` → `build_discrimination_index()`          |
| Índice de discriminação no PDF                                 | ✅     | `reports/builder.py` → `build_discrimination_index_figure()` |
| Ranking de alunos (tabela interativa)                          | ✅     | `components/charts.py` → `render_student_ranking_table()`    |
| Ranking com indicadores visuais (barra texto, status colorido) | ✅     | `components/charts.py` linhas 576–640                        |
| Layout/paginação do ranking no dashboard                       | 👁️     | **Verificação manual necessária** (ver Checklist Manual §1)  |

---

## Fase 3 — Relatório Inteligente ✅

> Resumo interpretativo, recomendações, espaço de intervenção, assinaturas.

| Item                                                              | Status | Arquivo(s) principal(is)                                    |
| ----------------------------------------------------------------- | ------ | ----------------------------------------------------------- |
| Resumo interpretativo automático (Fase 3A)                        | ✅     | `reports/builder.py` linhas 280, 351                        |
| Recomendações pedagógicas por faixa (Fase 3B)                     | ✅     | `reports/builder.py` linhas 434, 453–501                    |
| Espaço de intervenção (linhas para anotação)                      | ✅     | `reports/sections.py` → `add_lined_area()`                  |
| Bloco de assinaturas (turma e aluno)                              | ✅     | `reports/sections.py` → `add_signature_block()`             |
| Assinatura diferenciada: relatório aluno tem papel "Professor(a)" | ✅     | `reports/builder.py` linha 760                              |
| Qualidade do conteúdo do resumo interpretativo                    | 👁️     | **Verificação manual necessária** (ver Checklist Manual §2) |

---

## Fase 4 — Relatórios por Escopo ✅

> PDF por unidade (Turma), por aluno e geração em lote (ZIP).

| Item                                      | Status | Arquivo(s) principal(is)                                    |
| ----------------------------------------- | ------ | ----------------------------------------------------------- |
| Relatório PDF por Turma/Unidade (Fase 4A) | ✅     | `reports/builder.py` → `generate_turma_report()`            |
| Relatório PDF por Aluno (Fase 4B)         | ✅     | `reports/builder.py` → `generate_student_report()`          |
| Geração em lote ZIP (Fase 4C)             | ✅     | `reports/builder.py` → `generate_batch_turmas_zip()`        |
| Página "Lote" com geração assíncrona ZIP  | ✅     | `pages/batch.py`                                            |
| Página "Aluno" com geração assíncrona PDF | ✅     | `pages/aluno.py`                                            |
| PDF turma — geração assíncrona na sidebar | ✅     | `pages/turma.py` → `_render_pdf_sidebar()`                  |
| Download do PDF/ZIP no app                | 👁️     | **Verificação manual necessária** (ver Checklist Manual §3) |

---

## Fase 5a — Testes Automatizados 🧪

> Cobertura de testes por módulo.

| Módulo                                   | Testes existentes                             | Status                 |
| ---------------------------------------- | --------------------------------------------- | ---------------------- |
| `core/analysis.py`                       | `test_analysis.py` — 21 funções testadas      | 🧪                     |
| `core/answer_key_loader.py`              | `test_answer_key_loader.py` — 14 testes       | 🧪                     |
| `core/student_responses_loader.py`       | `test_student_responses_loader.py` — 4 testes | 🧪                     |
| `core/data_loader.py`                    | `test_data_loader.py` — 3 testes              | 🧪                     |
| `core/schema_probe.py`                   | `test_schema_probe.py` — 2 testes             | 🧪                     |
| `components/charts.py`                   | `test_charts.py` — 4 testes                   | 🧪 (cobertura parcial) |
| `reports/builder.py` + `sections.py`     | `test_reports.py` — 13 testes                 | 🧪                     |
| `app.py` / `shared.py`                   | `test_app.py` — 6 testes                      | 🧪                     |
| `cli.py`                                 | `test_cli.py` — 3 testes                      | 🧪                     |
| `components/navbar.py`                   | **sem testes**                                | ❌                     |
| `pages/turma.py`, `aluno.py`, `batch.py` | sem testes de integração                      | ❌                     |

**Rodar suíte:**

```bash
pytest tests/ -v
```

| O que verificar                   | Resultado esperado |
| --------------------------------- | ------------------ |
| Todos os testes passam            | 0 falhas, 0 erros  |
| Cobertura de `analysis.py`        | ≥ 80%              |
| Cobertura de `reports/builder.py` | ≥ 70%              |

> Para cobertura detalhada: `pytest tests/ --cov=src/prisma_pedagogico --cov-report=term-missing`

---

## Fase 5b — Verificação Manual: Navegação 👁️

> Não verificável via código — requer execução do app.

### Checklist Manual §0 — Setup

- [X] `prisma-pedagogico` ou `streamlit run src/prisma_pedagogico/app.py` inicia sem erro
- [x] App carrega dados das pastas `data/uploads/student_responses/`
- [x] Sidebar abre/fecha sem causar erro de estado

### Checklist Manual §1 — Dashboard Turma

- [x] Todas as seções aparecem na página (Unidades, Turmas, Faixas, Disciplinas, Acurácia, Gargalos, Ranking, Descritores)
- [x] Navbar secundária aparece visualmente (não como texto literal)
- [x] Clique nas âncoras da navbar rola até a seção correta sem passar do ponto
- [x] Navbar não fica atrás do menu lateral ao abrir/fechar sidebar
- [x] Scrollbar do navegador não fica coberta pela navbar
- [ ] Filtros de Segmento, Unidade, Turma e Disciplina funcionam corretamente
- [x] Ranking: tabela exibe indicadores visuais (barra de texto + status colorido)
- [ ] Ranking: paginação funciona se houver > N alunos (verificar limite padrão)

### Checklist Manual §2 — Dashboard Aluno

- [x] Página Aluno carrega sem tela em branco
- [x] Seleção de aluno por nome funciona
- [ ] Perfil do aluno exibe: acertos, faixa, desvio da média
- [ ] Botão "Gerar PDF do Aluno" inicia geração assíncrona
- [ ] Indicador "Gerando PDF..." aparece durante processamento

### Checklist Manual §3 — Dashboard Lote (Batch)

- [ ] Página Lote carrega sem tela em branco
- [ ] Botão "Gerar ZIP" inicia geração assíncrona
- [ ] Indicador de progresso aparece durante geração
- [ ] ZIP baixado contém um PDF por turma
- [ ] Nomes dos PDFs no ZIP incluem turma/segmento

---

## Fase 5c — Verificação Manual: Qualidade dos PDFs 👁️

### Checklist Manual §4 — PDF Turma

- [ ] PDF gerado abre sem erros
- [ ] Cabeçalho com logo (se disponível) ou sem logo
- [ ] Bloco de identificação: segmento, turma, unidade, data, versão da avaliação
- [ ] KPIs: total de alunos, taxa de acertos, turma, unidade aparecem
- [ ] Seção Fase 2: heatmap renderizado (ou ausente com dados insuficientes)
- [ ] Seção Fase 2: índice de discriminação com gráfico
- [ ] Seção Fase 2: ranking completo de alunos
- [ ] Seção Fase 3: resumo interpretativo com texto coerente (não vazio)
- [ ] Seção Fase 3: recomendações pedagógicas por faixa de desempenho
- [ ] Seção Fase 3: espaço de intervenção com linhas para anotação
- [ ] Assinatura no final do documento

### Checklist Manual §5 — PDF Aluno

- [ ] PDF gerado abre sem erros
- [ ] Identificação do aluno: nome, turma, segmento
- [ ] Perfil de desempenho: acertos, percentual, faixa
- [ ] Questões respondidas e gabarito (se disponível)
- [ ] Assinatura com papel "Professor(a)"

---

## Fase 6 — Evolução Temporal (Backlog) 📋

> Comparação de desempenho entre diferentes versões/datas de avaliação.

| Item                                          | Status | Notas                                                            |
| --------------------------------------------- | ------ | ---------------------------------------------------------------- |
| Infraestrutura de `quiz_version` nos loaders  | ✅     | `answer_key_loader.py` → `_extract_quiz_version_from_filename()` |
| Carregamento de múltiplos CSVs simultâneos    | 👁️     | Verificar se `load_data()` agrega múltiplos arquivos por upload  |
| Gráfico de linha: evolução por versão do quiz | ❌     | **Não implementado**                                             |
| Cruzamento por turma e versão                 | ❌     | **Não implementado**                                             |
| UI para seleção de intervalo de datas/versões | ❌     | **Não implementado**                                             |

### Especificação para implementação futura

**Objetivo:** Gráfico de linha mostrando `Media_Acertos` (eixo Y) por `quiz_version` (eixo X), filtrado por turma/segmento.

**Lógica:**

1. `load_data()` agrega todos os CSVs disponíveis em `data/uploads/`
2. `build_temporal_evolution(df)` → `pd.DataFrame` com colunas `[quiz_version, turma, media_acertos]`
3. `render_temporal_evolution_line(df_temporal)` → gráfico Plotly `go.Scatter`

**Arquivos a criar/modificar:**

- `core/analysis.py` → adicionar `build_temporal_evolution()`
- `components/charts.py` → adicionar `render_temporal_evolution_line()`
- `pages/turma.py` → inserir seção com âncora `#evolucao`
- `components/navbar.py` → adicionar link `📈 Evolução`
- `tests/test_analysis.py` → testes para `build_temporal_evolution()`

---

## Fase 7 — Backlog Operacional (origem: `docs/plans/TODO.md`) 📋

> Tarefas sistematizadas para priorização incremental de execução.

| ID   | Melhoria                                                                                               | Área temática                  | Status | Prioridade sugerida | Notas de implementação                                                                                                 |
| ---- | ------------------------------------------------------------------------------------------------------ | ------------------------------ | ------ | ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| B01  | Criar filtro por etapa (série) em cada segmento sem impactar os demais filtros                        | Filtros / Navegação            | 📋     | Alta                | Seguir hierarquia de filtros em cascata já adotada (`Segmento -> Unidade -> Turma -> Etapa`).                        |
| B02  | Criar teste/checagem para contagem de questões e percentuais de acertos por matéria e no geral        | Qualidade de dados / Testes    | 📋     | Alta                | Cobrir `Num Questions`, `Num Correct` e `Percent Correct` com testes unitários em `core/`.                           |
| B03  | Manter estado dos filtros ao trocar de tela, sem perder seleção quando aplicável                      | UX / Estado de interface       | 📋     | Alta                | Reutilizar chaves estáveis e minimizar estado mutável; preservar comportamento esperado entre páginas.                |
| B04  | Permitir exportação dos resultados em múltiplos formatos (PDF, Excel, CSV)                            | Exportação                     | 👁️     | Média               | PDF já existe em fluxos de relatório; consolidar cobertura para exportação analítica em Excel/CSV e validar UX.      |
| B05  | Tornar nome do aluno clicável para abrir visão detalhada com gráficos e análises comparativas         | Navegação aluno / Drill-down   | 📋     | Média               | Item consolidado (remove duplicidade do TODO). Integrar com a página `Aluno` e contexto de filtros ativos.           |
| B06  | Exibir gráficos de desempenho ao longo do tempo para acompanhar evolução por matéria                   | Analytics temporal             | 📋     | Média               | Alinhado à Fase 6 (Evolução Temporal); pode compartilhar infraestrutura de `quiz_version`.                            |
| B07  | Fazer a sidebar recolher automaticamente após período de inatividade                                   | UX / Layout                    | 📋     | Baixa               | Definir timeout explícito e validar que não interfere na navegação por âncoras ou nos fluxos de geração de relatório. |

---

## Resumo Executivo de Status

```
Fase 1   — Fundação                    ✅ COMPLETO
Fase 1.5 — Integração no App           ✅ COMPLETO
Fase 2   — Analytics Avançados         ✅ COMPLETO (verificação manual: Checklist §1)
Fase 3   — Relatório Inteligente       ✅ COMPLETO (verificação manual: Checklist §2, §4-5)
Fase 4   — PDFs por Escopo             ✅ COMPLETO (verificação manual: Checklist §3-5)
Fase 5a  — Testes Automatizados        🧪 PARCIAL (navbar e pages sem cobertura)
Fase 5b  — Verificação Nav Manual      👁️ PENDENTE (Checklist §0-3)
Fase 5c  — Verificação PDF Manual      👁️ PENDENTE (Checklist §4-5)
Fase 6   — Evolução Temporal           ❌ NÃO INICIADO
Fase 7   — Backlog Operacional         📋 PLANEJADO (itens B01–B07)
```

---

## Próximas Ações Recomendadas

1. **Imediato:** Executar `pytest tests/ -v` e confirmar 0 falhas
2. **Curto prazo:** Percorrer Checklist Manual §0–§5 com app em execução
3. **Médio prazo:** Adicionar testes para `components/navbar.py`
4. **Médio prazo:** Implementar Fase 6 (Evolução Temporal) conforme especificação acima
5. **Longo prazo:** Cobertura de integração para `pages/turma.py`, `aluno.py`, `batch.py`
6. **Backlog operacional:** Priorizar itens B01–B07 da Fase 7 conforme impacto pedagógico e esforço técnico

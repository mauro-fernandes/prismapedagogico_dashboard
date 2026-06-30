# Prisma Pedagógico 📊

O **Prisma Pedagógico** é uma plataforma de inteligência de dados construída em Python (Streamlit, Pandas, Plotly) para analisar as avaliações diagnósticas da Educação de Jovens e Adultos (EJA) do CED 01.

O sistema consolida dados psicométricos, identifica gargalos de aprendizagem e automatiza a visualização do desempenho em Língua Portuguesa e Matemática, com suporte nativo para o 2º e 3º Segmentos.

## 📂 Estrutura do Pacote

O projeto adota o layout `src/` e é empacotado via `pyproject.toml`:

````text
prisma-pedagogico/
├── data/
│   ├── anchors/                 # Arquivos âncora (esquemas CSV reais)
│   │   ├── avaliacoes_schema.json
│   │   ├── answer_key_schema.json
│   │   ├── student_responses_schema.json
│   │   └── platform_profiles.json
│   ├── samples/
│   │   ├── answer_keys/         # Gabaritos importados da plataforma (POR SEGMENTO)
│   │   │   ├── 2_segmento/      # Gabaritos do 2º Segmento
│   │   │   │   └── quiz-{YYYY.S} - 2 Segmento-AllAnswerKeys.csv
│   │   │   └── 3_segmento/      # Gabaritos do 3º Segmento
│   │   │       └── quiz-{YYYY.S} - 3 Segmento-AllAnswerKeys.csv
│   │   ├── student_responses/   # Respostas corrigidas (POR SEGMENTO)
│   │   │   ├── 2_segmento/      # Respostas do 2º Segmento
│   │   │   └── 3_segmento/      # Respostas do 3º Segmento
│   │   ├── platform_exports/    # Exportações de plataforma (sondagem)
│   │   └── empty_templates/     # Templates de cabeçalho vazio
│   └── uploads/                 # Arquivos CSV enviados via UI (runtime)
│       └── student_responses/   # Uploads de respostas já corrigidas
├── src/
│   └── prisma_pedagogico/
│       ├── app.py               # Interface principal (Streamlit)
│       ├── cli.py               # Entrypoint de linha de comando
│       ├── core/                # Regras de negócio, ETL e processamento
│       │   ├── answer_key_loader.py      # Ingestão de gabarito
│       │   ├── student_responses_loader.py  # Ingestão de respostas corrigidas
│       │   ├── scorer.py                  # Correção futura (desativada por padrão)
│       │   ├── data_loader.py            # Ingestão legada de avaliações agregadas
│       │   └── analysis.py               # Lógica de filtro e agregação
│       └── components/          # Módulos de visualização (Plotly)
├── tests/                       # Testes unitários (pytest)
├── pyproject.toml               # Configuração do pacote e dependências
├── .github/
│   └── copilot-instructions.md  # Diretrizes de arquitetura para a IA
└── .copilot-ignore              # Exclusão de arquivos pesados/sensíveis

## Como usar

1. Crie e ative um ambiente virtual.
2. Instale em modo editavel:

```bash
pip install -e .
````

3. Desenvolvimento (auto-reload):

```bash
streamlit run src/prisma_pedagogico/app.py
```

4. Produção (entrypoint do pacote):

```bash
prisma-pedagogico
```

## Fluxo Atual

- Coloque os arquivos CSV de desempenho em `data/uploads/student_responses/`.
- Se houver CSVs nessa pasta, o painel os usa como fonte principal e mostra os nomes na interface.
- Se não houver arquivos, o painel abre um diálogo para envio de CSV e, enquanto isso, usa os dados mockados com aviso explícito.
- O contrato de ingestão fica em `data/anchors/student_responses_schema.json`.
- O formato esperado é o das respostas já corrigidas, com colunas `Q1..Qn` para acerto/erro por questão.
- O módulo de cálculo de score permanece desativado por padrão.

## Fluxo Legado

- `data/anchors/avaliacoes_schema.json` continua documentando o esquema agregado antigo por turma/unidade.
- Esse contrato foi preservado para compatibilidade, mas não é o caminho principal do dashboard atual.

### Respostas já corrigidas

O arquivo de avaliações agora é tratado como exportação de desempenho já corrigido. O formato esperado segue o padrão:

```
quiz-{YYYY.S} - {N} Segmento-{origem-exportacao}.csv
```

**Exemplo real atualmente suportado:** `quiz-2026.1 - 3 Segmento-standard20180510.csv`

**Estrutura esperada no CSV:**

- `Quiz Name`
- `Class`
- `ZipGrade ID`
- `External Id`
- `First Name`
- `Last Name`
- `Num Questions`
- `Num Correct`
- `Percent Correct`
- `Key Version` (opcional)
- `Q1..Qn` com `1` para acerto e `0` para erro

**Mapeamento pedagógico na aplicação:**

- `Class` é tratado como **Unidade** (agrupamento maior).
- `External Id` é tratado como **Turma** (categoria interna da unidade).
- O painel permite análise por **Unidade** e por **Turma** simultaneamente.

**Hierarquia e diretriz de desenvolvimento:**

- Quando uma categoria for subconjunto de outra, o filtro da categoria pai deve restringir as opções da categoria filha.
- A categoria filha nunca deve ampliar o conjunto já delimitado pelo pai.
- A renderização da UI deve usar sempre o mesmo dataframe já filtrado em cascata.
- Para novas categorias hierárquicas, siga este padrão: `Segmento -> Unidade -> Turma` ou qualquer outra cadeia pai > filho equivalente.
- Se uma nova categoria for criada, derive suas opções a partir do subconjunto vigente no nível imediatamente acima, e não do dataset bruto completo.

O sistema **não faz batimento de gabarito neste momento**. Essa etapa ficou isolada em `src/prisma_pedagogico/core/scorer.py` e permanece desativada por padrão.

## Sondagem de CSV externo

- Use `data/samples/platform_exports/` para colocar exportações reais (ou anonimizadas) e alimentar o contexto de descoberta.
- Use `data/samples/student_responses/` para arquivar os CSVs de desempenho já corrigidos por segmento.
- Use `data/uploads/student_responses/` apenas para testar a execução do app.
- Templates de referência ficam em `data/samples/empty_templates/`.
- Regras de adaptação por plataforma começam em `data/anchors/platform_profiles.json`.

### Gabaritos (Answer Keys)

Os arquivos de gabarito/mapa de questões são organizados **por segmento EJA** sob `data/samples/answer_keys/`:

**Convenção de nomenclatura:**

```
quiz-{YYYY.S} - {N} Segmento-AllAnswerKeys.csv
```

Exemplo:

- `quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv` → 2º Segmento
- `quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv` → 3º Segmento

**Estrutura esperada no CSV:**

- `Question Number`: Número da questão (int)
- `Key Letter`: Gabarito (letra A–E)
- `Point Value`: Pontuação (float)
- `Tags`: Habilidades e descritor (separados por `;` ou `,`)

**Delimitadores suportados:** `;` (ponto-e-vírgula) e `,` (vírgula) — o sistema detecta automaticamente.

**Processamento automático:**

- ✅ Extração de disciplina ("Português" ou "Matemática") a partir das tags
- ✅ Normalização de colunas (aliases e delimitadores flexíveis)
- ✅ Validação contra `data/anchors/answer_key_schema.json`
- ✅ Adição de coluna `segmento` ao resultado final

Para mais detalhes, consulte `data/samples/answer_keys/README.md`.

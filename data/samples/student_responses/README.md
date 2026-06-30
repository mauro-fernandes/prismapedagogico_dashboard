# Student Responses (Provas Corrigidas)

Arquivos de desempenho já corrigidos importados da plataforma. Cada linha representa um aluno, e cada coluna `Q1..Qn` indica se a questão foi acertada (`1`) ou errada (`0`).

## Estrutura de Pastas

```
student_responses/
├── 2_segmento/     # Respostas corrigidas do 2º Segmento (EJA)
│   └── quiz-{YYYY.S} - 2 Segmento-<export>.csv
├── 3_segmento/     # Respostas corrigidas do 3º Segmento (EJA)
│   └── quiz-{YYYY.S} - 3 Segmento-<export>.csv
└── README.md       # Este arquivo
```

## Convenção de Nomenclatura

Arquivos de resposta corrigida **DEVEM** seguir o padrão:

```
quiz-{YYYY.S} - {N} Segmento-{origem-exportacao}.csv
```

**Parâmetros:**

- `{YYYY.S}`: Identificador do período/edição (ex: `2026.1`, `2025.2`)
- `{N}`: Número do segmento EJA (`2` ou `3`)
- `{origem-exportacao}`: Sufixo livre que identifique a exportação da plataforma

**Exemplos válidos:**

- `quiz-2026.1 - 3 Segmento-standard20180510.csv`
- `quiz-2026.1 - 2 Segmento-standard20180510.csv`
- `quiz-2025.2 - 3 Segmento-export.csv`

## Estrutura do CSV

Colunas esperadas após normalização:

- `quiz_name`
- `class_name`
- `zipgrade_id`
- `external_id`
- `first_name`
- `last_name`
- `num_questions`
- `num_correct`
- `percent_correct`
- `key_version` (opcional)
- `Q1..Qn` (uma coluna por questão)
- `segmento` (extraído automaticamente)
- `student_name` (derivado)

## Regras de Uso

- Estes arquivos **não** devem ser usados para correção de prova.
- O sistema assume que os acertos por questão já vieram calculados pela plataforma.
- O módulo de score fica guardado em `core/scorer.py` e permanece desativado por padrão.

## Delimitadores

- `,` (vírgula)
- `;` (ponto-e-vírgula)

O loader detecta o delimitador automaticamente.

**Última atualização:** 2026-04-06

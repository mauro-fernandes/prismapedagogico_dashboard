# Answer Key Loader — Documentação Técnica

Este documento descreve como usar o módulo `answer_key_loader.py` para descobrir e carregar arquivos de gabarito organizados por segmento EJA.

## Público

Desenvolvedores que desejam integrar dados de gabarito à análise de desempenho.

## Funções Principais

### 1. `load_answer_key(csv_path, schema_path=..., segmento=None)`

**Propósito:** Carrega e normaliza um arquivo individual de gabarito.

**Parâmetros:**

- `csv_path` (Path | str): Caminho absoluto do arquivo CSV
- `schema_path` (Path | str): Caminho do JSON de validação (padrão: `data/anchors/answer_key_schema.json`)
- `segmento` (str | None): Segmento EJA ("2" ou "3"). Se None, é extraído do nome do arquivo.

**Retorno:**

```python
AnswerKeyLoadResult(
    dataframe: pd.DataFrame,        # Colunas normalizadas
    validation: AnswerKeyValidationResult  # Status de validação
)
```

**Colunas do dataframe:**

- `question_number` (int): Número da questão
- `key_letter` (str): Letra gabarito (A–E)
- `point_value` (float): Pontuação
- `tags` (list[str]): Tags/habilidades (após normalização)
- `disciplina` (str): Disciplina detectada ("Português" ou "Matemática")
- `segmento` (str): Segmento ("2" ou "3")

**Exemplo:**

```python
from prisma_pedagogico.core.answer_key_loader import load_answer_key
from pathlib import Path

result = load_answer_key(Path("data/samples/answer_keys/3_segmento/quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv"))

if result.validation.is_valid:
    print(f"Carregadas {len(result.dataframe)} questões do {result.dataframe['segmento'].iloc[0]}º Segmento")
    for idx, row in result.dataframe.iterrows():
        print(f"Q{row['question_number']}: {row['key_letter']} ({row['point_value']}pts) — {row['disciplina']}")
else:
    print(f"Erro: colunas faltando: {result.validation.missing_required_columns}")
```

---

### 2. `discover_answer_keys(root_path=DEFAULT_ANSWER_KEYS_ROOT)`

**Propósito:** Descobre todos os arquivos CSV de gabarito, organizados por segmento.

**Parâmetros:**

- `root_path` (Path | str): Raiz onde estão os diretórios `2_segmento/` e `3_segmento/` (padrão: `data/samples/answer_keys/`)

**Retorno:**

```python
dict[str, list[Path]]  # {"2": [Path(...), ...], "3": [Path(...), ...]}
```

**Exemplo:**

```python
from prisma_pedagogico.core.answer_key_loader import discover_answer_keys

discovery = discover_answer_keys()
for seg, csv_files in discovery.items():
    print(f"\n{seg}º Segmento: {len(csv_files)} arquivo(s)")
    for csv_path in csv_files:
        print(f"  - {csv_path.name}")
```

**Saída esperada:**

```
2º Segmento: 1 arquivo(s)
  - quiz-2025.2 - 2 Segmento-AllAnswerKeys.csv
  - quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv

3º Segmento: 1 arquivo(s)
  - quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv
```

---

### 3. `load_answer_keys_by_segment(root_path=..., schema_path=...)`

**Propósito:** Descobre E carrega todos os gabaritos em uma única chamada, retornando um dicionário de resultados por segmento.

**Parâmetros:**

- `root_path` (Path | str): Raiz de busca (padrão: `data/samples/answer_keys/`)
- `schema_path` (Path | str): Caminho do JSON de validação

**Retorno:**

```python
dict[str, list[AnswerKeyLoadResult]]
# {"2": [AnswerKeyLoadResult(...), ...], "3": [AnswerKeyLoadResult(...), ...]}
```

**Exemplo completo:**

```python
from prisma_pedagogico.core.answer_key_loader import load_answer_keys_by_segment

results = load_answer_keys_by_segment()

for segment, answer_keys in results.items():
    print(f"\n=== {segment}º Segmento ===")
    for i, ak_result in enumerate(answer_keys):
        if not ak_result.validation.is_valid:
            print(f"  ⚠️  Arquivo {i+1}: INVÁLIDO")
            print(f"      Colunas faltando: {ak_result.validation.missing_required_columns}")
            continue

        df = ak_result.dataframe
        print(f"  ✓ Arquivo {i+1}: {len(df)} questões")

        # Exemplos de análise
        disc_counts = df["disciplina"].value_counts()
        print(f"      Disciplinas: {dict(disc_counts)}")

        # Questões por faixa de pontuação
        print(f"      Pontuação média: {df['point_value'].mean():.2f}")
```

---

## Extração de Segmento

A função `_extract_segment_from_filename(filename: str) -> str | None` usa regex para extrair o segmento:

**Pattern:** `-\s*([23])\s+[Ss]egmento`

**Exemplos de match:**

- `quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv` → `"2"`
- `quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv` → `"3"`
- `quiz-2025.2-2 Segmento-AllAnswerKeys.csv` → `"2"` (espaços flexíveis)

**Exemplos de NO-match:**

- `gabarito.csv` → `None`
- `quiz-2026.csv` → `None`

---

## Integração com a Aplicação

### Cenário 1: Carregar um arquivo único por segmento

```python
from prisma_pedagogico.core.answer_key_loader import load_answer_key

# Usar segmento auto-detectado do filename
ak_2seg = load_answer_key("data/samples/answer_keys/2_segmento/quiz-2026.1 - 2 Segmento.csv")
ak_3seg = load_answer_key("data/samples/answer_keys/3_segmento/quiz-2026.1 - 3 Segmento.csv")

if ak_2seg.validation.is_valid and ak_3seg.validation.is_valid:
    combined = pd.concat([ak_2seg.dataframe, ak_3seg.dataframe], ignore_index=True)
    # ... usar para pairing com respostas de alunos
```

### Cenário 2: Descobrir e carregar todos

```python
from prisma_pedagogico.core.answer_key_loader import load_answer_keys_by_segment
import pandas as pd

results = load_answer_keys_by_segment()

# Consolidar em um único dataframe (se houver múltiplos arquivos por segmento, concatenar)
all_answer_keys = {}
for segment, ak_list in results.items():
    valid_dfs = [ak.dataframe for ak in ak_list if ak.validation.is_valid]
    if valid_dfs:
        all_answer_keys[segment] = pd.concat(valid_dfs, ignore_index=True)

# Usar para cálculo de escores
if "3" in all_answer_keys:
    gabarito_3seg = all_answer_keys["3"]
    # ... comparar respostas de alunos contra este gabarito
```

### Cenário 3: Ignorar arquivos inválidos com logging

```python
from prisma_pedagogico.core.answer_key_loader import load_answer_keys_by_segment

results = load_answer_keys_by_segment()

for segment, ak_list in results.items():
    print(f"\n{segment}º Segmento:")
    for i, ak in enumerate(ak_list):
        if ak.validation.is_valid:
            print(f"  {i+1}. ✓ Carregado: {len(ak.dataframe)} linhas")
        else:
            print(f"  {i+1}. ✗ FALHOU: {ak.validation.missing_required_columns}")
```

---

## Normas de Nomenclatura

**Obrigatório para auto-detecção:**

```
quiz-{YYYY.S} - {N} Segmento-AllAnswerKeys.csv
```

Onde:

- `{YYYY.S}` = identificador de turma/semestre (ex: `2026.1`, `2025.2`)
- `{N}` = número do segmento (`2` ou `3`)
- `AllAnswerKeys.csv` = sufixo fixo (pode variar, mas padrão é este)

**Exemplos válidos:**

- `quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv`
- `quiz-2025.2 - 3 Segmento-AllAnswerKeys.csv`
- `gabarito-2026.1-2 Segmento.csv` (sufixo diferente OK)

**Exemplos inválidos (sem detecção):**

- `Gabarito 2026.csv` (falta padrão)
- `quiz-2026.1 - segmento-2.csv` (ordem diferente)

---

## Validação

Cada `AnswerKeyLoadResult` inclui um `AnswerKeyValidationResult` com:

```python
@dataclass(frozen=True)
class AnswerKeyValidationResult:
    is_valid: bool                          # Se passou na validação
    missing_required_columns: tuple[str,..] # Quais colunas faltam
```

**Colunas obrigatórias (do schema):**

- `question_number`
- `key_letter`
- `point_value`

**Colunas adicionadas automaticamente:**

- `tags` (normalizado)
- `disciplina` (extracted)
- `segmento` (extracted)

---

## Tratamento de Erros

| Cenário                     | Comportamento                        | Ação                                 |
| --------------------------- | ------------------------------------ | ------------------------------------ |
| Arquivo não existe          | `FileNotFoundError`                  | Verificar path                       |
| CSV com delimitador ambíguo | Auto-detecta (heurística `;` vs `,`) | OK—sem erro                          |
| Coluna obrigatória falta    | `validation.is_valid = False`        | Listar em `missing_required_columns` |
| Segmento não detectável     | Coluna `segmento = ""`               | Aviso (não bloqueia)                 |
| Disciplina não detectável   | `disciplina = ""`                    | Aviso (não bloqueia)                 |
| Tag malformada              | Normalizada via split/dedupe         | OK—sem erro                          |

---

## Referência Rápida

```python
# Importar
from prisma_pedagogico.core.answer_key_loader import (
    load_answer_key,
    discover_answer_keys,
    load_answer_keys_by_segment,
    _extract_segment_from_filename,
)

# Uma função, use load_answer_key
load_answer_key(csv_path)

# Múltiplos arquivos, segmentado, use load_answer_keys_by_segment
results = load_answer_keys_by_segment()

# Apenas descobrir (sem carregar), use discover_answer_keys
discovery = discover_answer_keys()

# Extrair segmento de um nome, use _extract_segment_from_filename
seg = _extract_segment_from_filename("quiz-2026.1 - 3 Segmento.csv")  # returns "3"
```

---

**Última atualização:** 2026-04-05

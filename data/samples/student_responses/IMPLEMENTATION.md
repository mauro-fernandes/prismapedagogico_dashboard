# Student Responses Loader - Implementação

Este documento descreve como o módulo `student_responses_loader.py` processa CSVs de provas já corrigidas.

## Funções Principais

### `load_student_responses(csv_path=None, upload_dir=..., schema_path=...)`

Carrega um ou mais CSVs de desempenho já corrigidos.

**Retorno:**

- `dataframe`: dados normalizados em formato wide
- `long_dataframe`: versão tabular por questão
- `validation`: status de validação do schema
- `question_columns`: lista de colunas `Q1..Qn`
- `detected_segment`: segmento detectado automaticamente

### `discover_student_response_files(upload_dir=...)`

Lista arquivos CSV encontrados em `data/uploads/student_responses/`.

### `load_student_responses_by_segment(root_path=...)`

Carrega arquivos organizados por segmento em `2_segmento/` e `3_segmento/`.

## Fluxo de Normalização

1. Detecta o delimitador do arquivo
2. Normaliza as colunas de metadados para snake_case
3. Identifica as colunas `Q1..Qn`
4. Converte valores das questões para `0/1`
5. Extrai `segmento` do campo `Quiz Name`
6. Gera `student_name` para uso em filtros e ferramentas de análise
7. Produz `long_dataframe` para análises por questão

## Observação sobre Score

O batimento de gabarito não faz parte do fluxo atual.

O módulo `core/scorer.py` existe apenas como reserva técnica para um futuro ciclo de correção, mas fica desativado por padrão.

**Última atualização:** 2026-04-06

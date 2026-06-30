# Answer Keys (Gabaritos)

Arquivos de gabarito/mapa de questões importados da plataforma, organizados por segmento da modalidade EJA.

## Estrutura de Pastas

```
answer_keys/
├── 2_segmento/     # Gabaritos do 2º Segmento (EJA)
│   └── quiz-{YYYY.S} - 2 Segmento-AllAnswerKeys.csv
├── 3_segmento/     # Gabaritos do 3º Segmento (EJA)
│   └── quiz-{YYYY.S} - 3 Segmento-AllAnswerKeys.csv
└── README.md       # Este arquivo
```

## Convenção de Nomenclatura

Arquivos de gabarito **DEVEM** seguir o padrão:

```
quiz-{YYYY.S} - {N} Segmento-AllAnswerKeys.csv
```

**Parâmetros:**

- `{YYYY.S}` : Identificador da disciplina/semestre (ex: `2026.1`, `2025.2`)
- `{N}`: Número do segmento EJA (`2` ou `3`)

**Exemplos válidos:**

- `quiz-2026.1 - 2 Segmento-AllAnswerKeys.csv` → 2º Segmento, ano/semestre 2026.1
- `quiz-2026.1 - 3 Segmento-AllAnswerKeys.csv` → 3º Segmento, ano/semestre 2026.1
- `quiz-2025.2 - 2 Segmento-AllAnswerKeys.csv` → 2º Segmento, ano/semestre 2025.2

## Estrutura do CSV

Colunas obrigatórias após normalização:

- `question_number`: Número da questão (int)
- `key_letter`: Gabarito (letra A–E, após normalização)
- `point_value`: Pontuação da questão (float)
- `tags`: Tags/habilidades (lista após split)
- `disciplina`: Disciplina extraída (auto-detectada: "Português" ou "Matemática")
- `segmento`: Segmento EJA (auto-extraído do nome do arquivo: 2 ou 3)

**Colunas opcionais no arquivo original:**

- `Response/Mapping`: Alternativa ao `Key Letter`
- Qualquer coluna adicional de metadata é aceita e normalizada

## Suporte de Delimitadores

- `;` (ponto-e-vírgula) — Microsoft Excel PT-BR export
- `,` (vírgula) — Export genérico

O loader detecta automaticamente e processa ambos.

## Fluxo de Integração

1. **Exportar da plataforma:** Salvar gabarito como `{pattern}.csv`
2. **Validar nome:** Confirmar que segue `quiz-{YYYY.S} - {N} Segmento-AllAnswerKeys.csv`
3. **Colocar no diretório:**
   - Se `{N}` = 2 → `/2_segmento/`
   - Se `{N}` = 3 → `/3_segmento/`
4. **Sistema carrega automaticamente:**
   - `load_answer_keys_by_segment()` descobre todos os arquivos
   - `load_answer_key()` processa cada um individualmente
   - Coluna `segmento` é adicionada baseada no nome do arquivo

## Tratamento de Erros

Se um arquivo não corresponder ao padrão esperado:

- Nome inválido → Tentativa de extração falha, arquivo ignorado com aviso
- Colunas faltando → Validação relata `missing_required_columns`
- Delimitador ambíguo → Auto-detecta; se ambíguo, usa `;` por padrão

---

**Última atualização:** 2026-04-05

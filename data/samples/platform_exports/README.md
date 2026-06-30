# Amostras de Exportacao de Plataforma

Coloque aqui os CSVs reais (ou anonimizados) usados apenas para sondagem de schema.


Objetivo:

- mapear nomes de colunas da plataforma origem;
- entender tipos e valores por coluna;
- evoluir `data/anchors/platform_profiles.json` sem impactar o runtime.

Recomendado manter pelo menos:

- `export_vazio_ancora.csv` (somente cabecalho);
- `export_2_segmento.csv`;
- `export_3_segmento.csv` ou `export_combinado.csv`.

Importante:

- Esses arquivos nao sao ingeridos automaticamente pelo app.
- O app continua lendo apenas `data/uploads/`.

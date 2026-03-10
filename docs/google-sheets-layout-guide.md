# Google Sheets Layout Guide

CSV sozinho nao preserva layout visual. Para deixar a aba `consultas` mais bonita e profissional, use este fluxo:

1. Crie uma planilha nova no Google Sheets.
2. Renomeie a aba para `consultas`.
3. Importe o arquivo [google-sheets-template.csv](google-sheets-template.csv).
4. Abra `Extensoes -> Apps Script`.
5. Cole o conteudo de [google-sheets-format.gs](google-sheets-format.gs).
6. Execute a funcao `setupConsultaSheet`.

## Resultado esperado

- cabecalho escuro com texto branco;
- primeira linha congelada;
- filtro ativo na tabela;
- larguras de coluna ajustadas;
- coluna de link destacada;
- formato de data padronizado;
- visual limpo para apresentacao tecnica;
- aba extra `dashboard` com metricas executivas;
- cards de KPI com identidade visual mais forte;
- bloco de status com cores semaforicas.

## Abas geradas

- `consultas`: tabela operacional usada pelo workflow do bonus.
- `dashboard`: painel visual para demonstracao, com total de consultas, arquivos com link, pendencias, taxa de arquivamento, ultima consulta, ultimo registro processado e status do fluxo.

## Colunas mantidas

As colunas continuam exatamente como o workflow precisa:

```text
identificador_unico | nome | cpf | data_hora_consulta | link_drive
```

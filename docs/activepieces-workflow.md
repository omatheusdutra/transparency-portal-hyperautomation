# Activepieces Workflow

## Objetivo

Automatizar a Parte 2 do desafio com um fluxo visual que:

1. chama a API `POST /consultar`;
2. recebe o JSON final do robô;
3. monta o nome do arquivo `[IDENTIFICADOR_UNICO]_[DATA_HORA].json`;
4. faz upload do JSON no Google Drive;
5. adiciona uma linha índice no Google Sheets.

## Por Que Activepieces

- gratuito e suficiente para demo;
- interface clara para explicar o fluxo em poucos minutos;
- conectores nativos para HTTP, Google Drive e Google Sheets;
- execução simples via `Manual Trigger`, `Webhook` ou `Schedule`;
- mais prático que Zapier no free tier para este caso.

## Pré-requisitos

Antes de montar o fluxo:

- API do robô disponível, por exemplo `http://localhost:8000/consultar`;
- conta Google conectada no Activepieces com acesso ao Drive e à planilha;
- pasta destino criada no Google Drive;
- planilha criada com a aba `consultas`;
- colunas da planilha:

```text
A: identificador_unico
B: nome
C: cpf
D: data_hora_consulta
E: link_drive
```

## Estrutura do Fluxo

```text
Manual Trigger
    |
    v
HTTP Request -> POST /consultar
    |
    v
Branch -> success == true ?
    |
    v
Code Step -> gera identifier, timestamp, filename e json_string
    |
    v
Google Drive -> Upload file
    |
    v
Google Sheets -> Append row
```

## Passo a Passo

### 1. Trigger

Use `Manual Trigger` para demo.

Para produção leve, troque por:

- `Webhook` se outro sistema disparar a consulta;
- `Schedule` se quiser execução em lote.

### 2. HTTP Request

Configure um step `HTTP Request`:

- Method: `POST`
- URL: `http://localhost:8000/consultar`
- Headers:
  - `Content-Type: application/json`
- Body:

```json
{
  "nis": "SEU_NIS_DE_TESTE",
  "headless": true
}
```

Exemplos alternativos:

```json
{
  "name": "PESSOA EXEMPLO",
  "headless": true
}
```

```json
{
  "name": "SOUZA",
  "social_program_beneficiary_only": true,
  "headless": true
}
```

### 3. Branch de Sucesso

Adicione um `Branch` logo após a chamada HTTP.

Condição:

```text
{{ steps.http_request.body.success == true }}
```

Se `false`, finalize com um step de notificação ou log.

### 4. Code Step

Adicione um `Code` step em JavaScript para normalizar o payload e gerar o nome do arquivo.

```javascript
const response = steps.http_request.body;
const request = response.data?.request ?? {};
const summary = response.data?.person_summary ?? {};

const now = new Date();
const timestamp = now.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');

const numericSearchValue = String(request.search_value ?? '').replace(/\D/g, '');
const requestId = String(response.metadata?.request_id ?? 'consulta').replace(/[^a-zA-Z0-9_-]/g, '');
const identifier = numericSearchValue || requestId;
const filename = `${identifier}_${timestamp}.json`;

return {
  identifier,
  filename,
  consulted_at: now.toISOString(),
  person_name: summary.resolved_name ?? '',
  cpf: summary.cpf ?? '',
  json_string: JSON.stringify(response, null, 2)
};
```

Saída esperada:

```json
{
  "identifier": "SEU_IDENTIFICADOR",
  "filename": "SEU_IDENTIFICADOR_20260307T041530Z.json",
  "consulted_at": "2026-03-07T04:15:30.000Z",
  "person_name": "PESSOA EXEMPLO",
  "cpf": "***.000.000-**",
  "json_string": "{ ... }"
}
```

### 5. Google Drive

Adicione um step `Google Drive -> Upload File`.

Configuração recomendada:

- Folder: pasta de destino da consulta
- File name:

```text
{{ steps.code.filename }}
```

- File content:

```text
{{ steps.code.json_string }}
```

- Mime type:

```text
application/json
```

### 6. Google Sheets

Adicione um step `Google Sheets -> Append Row`.

Mapeie:

- `identificador_unico` -> `{{ steps.code.identifier }}`
- `nome` -> `{{ steps.code.person_name }}`
- `cpf` -> `{{ steps.code.cpf }}`
- `data_hora_consulta` -> `{{ steps.code.consulted_at }}`
- `link_drive` -> `{{ steps.google_drive.webViewLink || steps.google_drive.alternateLink }}`

## Modo Produção Com Service Account

Se quiser mover a integração Google para o backend Python:

1. instale dependências opcionais:

```bash
pip install .[bonus]
```

2. configure:

```env
GOOGLE_SERVICE_ACCOUNT_FILE=credentials/google-service-account.json
GOOGLE_DRIVE_FOLDER_ID=seu_folder_id
GOOGLE_SHEETS_SPREADSHEET_ID=seu_spreadsheet_id
GOOGLE_SHEETS_WORKSHEET_NAME=consultas
```

3. use o adapter [`google_workspace.py`](../src/transparency_portal/adapters/google_workspace.py) para arquivar o payload retornado pela API.

Esse modo é melhor para produção porque:

- credenciais ficam fora do workflow visual;
- o nome do arquivo e a indexação ficam padronizados no backend;
- reduz lógica de transformação no Activepieces;
- facilita auditoria e retentativa centralizada.

## Boas Práticas de Segurança

- não coloque client secret no step de código;
- prefira OAuth do próprio Activepieces para demo;
- em produção, prefira `service account` no backend;
- limite o compartilhamento da pasta do Drive;
- conceda à planilha apenas o acesso necessário.

## Melhorias Recomendadas

- step de notificação no Slack ou e-mail quando `success == false`;
- branch de retentativa para erros `retryable == true`;
- aba extra no Sheets para falhas;
- inclusão do `correlation_id` como coluna adicional;
- dashboard com contagem diária e tempo médio de execução.

## Roteiro de Demo

1. Mostrar o trigger manual no Activepieces.
2. Executar a chamada ao `POST /consultar`.
3. Mostrar o JSON retornado pelo robô.
4. Mostrar o upload automático no Google Drive.
5. Mostrar a nova linha criada no Google Sheets.
6. Finalizar destacando rastreabilidade por `identifier`, `request_id` e `correlation_id`.

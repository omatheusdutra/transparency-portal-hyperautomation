# Bônus de Hiperautomação

## Ferramenta Recomendada

`Activepieces`

### Motivos

- Gratuito e prático para demonstração.
- UI clara para explicar o fluxo ao avaliador.
- Integração nativa com HTTP, Google Drive e Google Sheets.
- Fácil de evoluir com retentativa, notificações e auditoria.

## Fluxo Recomendado

```text
Manual Trigger / Webhook / Schedule
        |
        v
HTTP Request -> POST /consultar
        |
        v
Code Step -> monta nome do arquivo [IDENTIFICADOR]_[DATA_HORA].json
        |
        v
Google Drive -> upload do JSON
        |
        v
Google Sheets -> append na planilha índice
```

## Estrutura da Linha no Google Sheets

- `identificador_unico`
- `nome`
- `cpf`
- `data_hora_consulta`
- `link_drive`

## Nome do Arquivo no Drive

```text
[IDENTIFICADOR_UNICO]_[DATA_HORA].json
```

Exemplo:

```text
12345678901_20260306T191530Z.json
```

## Segurança

### Opção recomendada

- Backend Python usando `service account` para upload e indexação, via adapter [`google_workspace.py`](../src/transparency_portal/adapters/google_workspace.py).

### Opção prática para demo

- Conexão OAuth do próprio Activepieces com Drive e Sheets.

## Melhorias Sugeridas

- Notificação por e-mail/Slack quando a consulta falhar.
- Retentativa automática para erros temporários do portal.
- Auditoria com log do payload resumido e status do workflow.
- Dashboard operacional com volume por dia, taxa de falha e tempo médio.
- Persistência de hash do arquivo para rastreabilidade.

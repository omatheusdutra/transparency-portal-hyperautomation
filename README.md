# Transparency Portal Hyperautomation 🚀

![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/api-fastapi-009688)
![Playwright](https://img.shields.io/badge/automation-playwright-2EAD33)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC)
![OpenAPI](https://img.shields.io/badge/docs-openapi-6BA539)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64)
![Black](https://img.shields.io/badge/code%20style-black-000000)
![Headless](https://img.shields.io/badge/runtime-headless%20ready-1F2937)
![Concurrency](https://img.shields.io/badge/execution-concurrency%20friendly-7C3AED)
![Bonus](https://img.shields.io/badge/bonus-google%20drive%20%2B%20sheets-4285F4)

Robô em Python para consulta de Pessoas Físicas no Portal da Transparência, com captura de evidência, extração de benefícios, API FastAPI, suporte a headless, execução concorrente e proposta de hiperautomação com Google Drive e Google Sheets.

✨ Do clique manual à API observável.  
🤖 Da navegação automatizada à rastreabilidade operacional.  
📂 Do resultado bruto à indexação em Drive e Sheets.

## 🔎 Visão Geral

Esta solução foi desenhada para demonstrar maturidade de engenharia e aderência ao desafio:

- Automação web em `Playwright` com `browser factory` e isolamento por `BrowserContext`.
- API `FastAPI` com contrato validado, `OpenAPI`, `Swagger`, `healthcheck` e `correlation_id`.
- Parsing desacoplado da navegação, reduzindo fragilidade a mudanças pequenas de DOM.
- Evidência em screenshot + serialização Base64 em serviço dedicado.
- Logging estruturado, timeouts por etapa e metadados de execução.
- Base preparada para execuções simultâneas e extensão para hiperautomação.

## 🏗️ Arquitetura

### 🎯 Decisão central

`Playwright` foi escolhido em vez de Selenium por quatro razões práticas:

1. Melhor estabilidade com waits automáticos e APIs assíncronas.
2. Melhor isolamento para concorrência via múltiplos contexts no mesmo browser.
3. Melhor ergonomia para headless moderno e troubleshooting.
4. Integração mais natural com fluxo assíncrono do `FastAPI`.

### 🧭 Diagrama visual

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'background': '#ffffff', 'primaryColor': '#f3f4f6', 'primaryTextColor': '#111827', 'primaryBorderColor': '#a78bfa', 'lineColor': '#3f3f46', 'fontFamily': 'Arial' }}}%%
flowchart LR
    client["Cliente / Postman / Activepieces"]
    api["FastAPI /consultar"]
    usecase["ConsultPersonUseCase"]
    automation["TransparencyPortalAutomationClient"]
    browser["BrowserFactory + BrowserContext"]
    evidence["EvidenceService"]
    portal["Portal da Transparência"]
    parser["Page Objects + HTML Snapshot Parser"]
    logs["Structured Logs + timings_ms"]
    result["Domain Result / API Response"]
    artifact["Screenshot -> Base64"]

    client --> api --> usecase --> automation
    automation --> browser
    automation --> evidence
    automation --> logs
    browser --> portal
    portal --> parser
    parser --> result
    evidence --> artifact --> result

    classDef node fill:#f3f4f6,stroke:#a78bfa,stroke-width:1px,color:#111827;
    class client,api,usecase,automation,browser,evidence,portal,parser,logs,result,artifact node;
```

### 🧱 Estratégia arquitetural

- `api/`: borda HTTP, middleware, rotas e dependências.
- `application/`: orquestração de casos de uso e mapeamento de saída.
- `domain/`: entidades, erros e contratos.
- `infrastructure/`: configuração, logging e browser factory.
- `automation/`: page objects, navegação e parser HTML resiliente.
- `schemas/`: validação de request/response com Pydantic.
- `services/`: normalização, retry, evidência e medição de tempo.
- `adapters/`: integrações opcionais, incluindo Google Workspace.
- `tests/`: unitários e integração.
- `docs/`: relatório técnico, bônus e roteiro de apresentação.

## 📁 Estrutura de Pastas

```text
.
├── docs/
│   ├── bonus-hyperautomation.md
│   ├── presentation-guide.md
│   └── technical-report.md
├── src/transparency_portal/
│   ├── adapters/
│   ├── api/
│   ├── application/
│   ├── automation/
│   │   └── pages/
│   ├── domain/
│   ├── infrastructure/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
│   ├── integration/
│   └── unit/
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── README.md
```

## 🛠️ Plano de Implementação

1. Criar o contrato da API e as entidades de domínio.
2. Implementar browser factory com contexts isolados e limite de concorrência.
3. Implementar page objects e parser HTML orientado a heurísticas.
4. Orquestrar a consulta via caso de uso com timeouts e erros padronizados.
5. Adicionar serviço de evidência, logging estruturado e metadados.
6. Validar com testes unitários e de integração.
7. Embalar com Docker e documentar demo, riscos e bônus.

## 🧰 Stack

| Camada | Tecnologia | Papel |
| --- | --- | --- |
| Linguagem | Python 3.12 | Base da solução |
| Automação | Playwright | Navegação headless e captura |
| API | FastAPI | Endpoint `/consultar` e docs |
| Validação | Pydantic v2 | Request/response rigorosos |
| Servidor | Uvicorn | Execução local e container |
| Testes | Pytest | Unitário e integração |
| Qualidade | Ruff + Black | Lint e formatação |
| Parsing | BeautifulSoup | Extração desacoplada da navegação |
| Bonus | Google APIs / Activepieces | Drive + Sheets |

## Como Funciona

Fluxo principal do robô:

1. Recebe `name`, `cpf` ou `nis`.
2. Abre a busca de pessoa física no Portal da Transparência.
3. Aplica opcionalmente o filtro `BENEFICIÁRIO DE PROGRAMA SOCIAL`.
4. Executa a pesquisa e captura a resposta oficial do endpoint público de busca do portal.
5. Seleciona o primeiro resultado equivalente quando necessário.
6. Coleta a tela `Pessoa Física - Panorama da relação da pessoa com o Governo Federal`.
7. Captura screenshot da evidência.
8. Converte a imagem para Base64.
9. Navega nos detalhes dos benefícios encontrados:
   - `Auxílio Brasil`
   - `Auxílio Emergencial`
   - `Bolsa Família`
10. Consolida o JSON final com metadados e erros.

## Instalação Local

### Pré-requisitos

- Python 3.12+
- `pip`
- Navegador do Playwright

### Setup

```bash
python -m venv .venv
. .venv/Scripts/activate
python -m pip install -e .
python -m playwright install chromium
copy .env.example .env
```

## Execução Local

```bash
uvicorn transparency_portal.main:app --host 0.0.0.0 --port 8000 --reload
```

Swagger:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

## Execução com Docker

### Build

```bash
docker build -t transparency-portal-hyperautomation .
```

### Run

```bash
docker run --rm -p 8000:8000 --env-file .env transparency-portal-hyperautomation
```

### Docker Compose

```bash
docker compose up --build
```

## Variáveis de Ambiente

| Variável | Obrigatória | Descrição |
| --- | --- | --- |
| `DEFAULT_HEADLESS` | Não | Liga/desliga headless por padrão |
| `PORTAL_BASE_URL` | Não | URL base do Portal da Transparência |
| `PORTAL_SEARCH_URL` | Não | URL inicial da busca de pessoa física |
| `NAVIGATION_TIMEOUT_MS` | Não | Timeout de navegação |
| `OPERATION_TIMEOUT_MS` | Não | Timeout de operação/interação |
| `CONSULTATION_TIMEOUT_SECONDS` | Não | Timeout total por consulta |
| `MAX_CONCURRENT_CONTEXTS` | Não | Limite de contexts simultâneos |
| `SAVE_ARTIFACTS` | Não | Persiste screenshots localmente |
| `ARTIFACTS_DIR` | Não | Diretório de artefatos |
| `GOOGLE_SERVICE_ACCOUNT_FILE` | Bônus | Chave da service account |
| `GOOGLE_DRIVE_FOLDER_ID` | Bônus | Pasta destino no Drive |
| `GOOGLE_SHEETS_SPREADSHEET_ID` | Bônus | Planilha índice |
| `GOOGLE_SHEETS_WORKSHEET_NAME` | Bônus | Aba da planilha |

## API

### `GET /health`

Resposta:

```json
{
  "status": "ok",
  "browser": {
    "playwright_started": false,
    "browser_instances": 0,
    "max_concurrent_contexts": 4
  }
}
```

### `POST /consultar`

Request body:

```json
{
  "cpf": "12345678901",
  "social_program_beneficiary_only": false,
  "headless": true
}
```

Alternativas válidas:

```json
{
  "name": "Maria de Souza Silva",
  "social_program_beneficiary_only": true
}
```

```json
{
  "nis": "12345678901"
}
```

### Resposta de sucesso

```json
{
  "success": true,
  "data": {
    "request": {
      "search_mode": "cpf",
      "search_value": "12345678901",
      "social_program_beneficiary_only": false
    },
    "person_summary": {
      "resolved_name": "Maria de Souza Silva",
      "cpf": "123.456.789-01",
      "nis": "12345678901",
      "source_url": "https://portaldatransparencia.gov.br/pessoa-fisica/...",
      "attributes": {}
    },
    "government_relationship_overview": {
      "page_title": "Pessoa Física - Panorama da relação da pessoa com o Governo Federal",
      "sections": []
    },
    "benefits": [],
    "evidence": {
      "filename": "cpf_12345678901_20260306T190000Z.png",
      "media_type": "image/png",
      "captured_at": "2026-03-06T19:00:00Z",
      "sha256": "..."
    },
    "execution_metadata": {
      "request_id": "req-...",
      "correlation_id": "corr-...",
      "started_at": "2026-03-06T19:00:00Z",
      "finished_at": "2026-03-06T19:00:08Z",
      "total_duration_ms": 8000,
      "timings_ms": {
        "portal_open": 820,
        "search_submission": 1450,
        "detail_page": 1180,
        "evidence_capture": 410,
        "benefits": 2230
      },
      "headless": true,
      "browser_name": "chromium",
      "portal_url": "https://portaldatransparencia.gov.br/pessoa-fisica/..."
    },
    "errors": []
  },
  "evidence_base64": "iVBORw0KGgoAAA...",
  "metadata": {
    "request_id": "req-...",
    "correlation_id": "corr-...",
    "timestamp": "2026-03-06T19:00:08Z",
    "version": "1.0.0"
  },
  "error": null
}
```

### Resposta de erro controlado

```json
{
  "success": false,
  "data": null,
  "evidence_base64": null,
  "metadata": {
    "request_id": "req-...",
    "correlation_id": "corr-...",
    "timestamp": "2026-03-06T19:00:08Z",
    "version": "1.0.0"
  },
  "error": {
    "code": "portal.search.no_results",
    "message": "Foram encontrados 0 resultados para o termo Inexistente",
    "retryable": false,
    "details": {
      "search_mode": "name"
    }
  }
}
```

## Cenários Obrigatórios

Implementação coberta no fluxo:

- `CPF/NIS válido`: retorno padronizado com dados, metadados e `evidence_base64`.
- `CPF/NIS inexistente`: mensagem `Não foi possível retornar os dados no tempo de resposta solicitado`.
- `Nome completo`: usa o primeiro resultado equivalente retornado pela busca oficial do portal.
- `Nome inexistente`: mensagem `Foram encontrados 0 resultados para o termo ...`.
- `Sobrenome + filtro social`: o filtro `BENEFICIÁRIO DE PROGRAMA SOCIAL` é aplicado de forma obrigatória; se o checkbox não puder ser marcado, a automação falha explicitamente.

Validação desta entrega:

- Testes unitários e de integração cobrem contrato, mensagens de erro, parsing e seleção do primeiro resultado.
- Smoke live no DOM atual, validado em `2026-03-07`, confirmou busca por NIS, resolução da página de pessoa e coleta dos detalhes de benefícios por links reais `/beneficios/...`.
- O teste E2E opcional [`tests/e2e/test_live_portal.py`](tests/e2e/test_live_portal.py) pode ser habilitado com `RUN_PORTAL_LIVE_TESTS=1`.

## ⚡ Concorrência

O desenho foi feito para execução simultânea:

- Browser reaproveitado por processo.
- `BrowserContext` isolado por requisição.
- Sem compartilhamento de cookies, storage ou páginas.
- `Semaphore` para limitar contexts ativos.
- Suporte natural a várias chamadas HTTP em paralelo.

Exemplo com Python:

```python
import asyncio
import httpx

payloads = [
    {"cpf": "12345678901"},
    {"name": "Maria de Souza Silva"},
    {"nis": "12345678901"},
]

async def run():
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=120) as client:
        tasks = [client.post("/consultar", json=payload) for payload in payloads]
        responses = await asyncio.gather(*tasks)
        for response in responses:
            print(response.status_code, response.json()["success"])

asyncio.run(run())
```

## ✅ Testes

```bash
python -m pytest
python -m ruff check src tests
python -m black --check src tests
```

Status atual nesta entrega:

- `15 passed, 1 skipped` em `pytest`
- `ruff check` sem erros
- `black --check` sem alterações pendentes
- `RUN_PORTAL_LIVE_TESTS=1 python -m pytest tests/e2e/test_live_portal.py -q` validado com `1 passed` em `2026-03-07`

## 🔐 Segurança

- Segredos fora do código, via `.env`.
- Log estruturado com mascaramento para identificadores sensíveis.
- Timeouts explícitos por navegação e por consulta.
- Validação de entrada rígida com Pydantic.
- Adapter Google preparado para `service account`.

## 📊 Observabilidade

- `correlation_id` por requisição.
- `request_id` em headers e payload.
- Logging estruturado em JSON.
- `timings_ms` por etapa no JSON final.
- `healthcheck` de infraestrutura do browser.

## ⚠️ Limitações Conhecidas

- O Portal da Transparência pode alterar DOM, rotas ou comportamento anti-bot sem aviso.
- A solução usa heurísticas resilientes, mas continua dependente da estrutura pública da página.
- O smoke live completo pode variar de ambiente para ambiente por restrições locais de Playwright/rede; para apresentação, recomenda-se uma passagem final no host da demo.
- Benefícios além do escopo original do desafio, como `Novo Bolsa Família`, são coletados quando o portal os expõe.
- O bônus Google não é obrigatório para o core e foi deixado como integração opcional.

## 🌱 Melhorias Futuras

- Persistência opcional do JSON final em banco ou object storage.
- Fila assíncrona para execução desacoplada de consultas mais longas.
- Cache idempotente por chave de busca.
- Circuit breaker por indisponibilidade do portal.
- Métricas Prometheus e tracing distribuído.
- Captura de HAR/console/network logs por execução.

## 🎁 Parte Bônus

A proposta recomendada para o fluxo bônus está em:

- [bonus-hyperautomation.md](docs/bonus-hyperautomation.md)

O relatório técnico está em:

- [technical-report.md](docs/technical-report.md)

O roteiro de apresentação está em:

- [presentation-guide.md](docs/presentation-guide.md)

## 📌 Arquivos Principais

- [app.py](src/transparency_portal/api/app.py)
- [routes.py](src/transparency_portal/api/routes.py)
- [use_cases.py](src/transparency_portal/application/use_cases.py)
- [portal_client.py](src/transparency_portal/automation/portal_client.py)
- [search_page.py](src/transparency_portal/automation/pages/search_page.py)
- [detail_page.py](src/transparency_portal/automation/pages/detail_page.py)
- [parsers.py](src/transparency_portal/automation/parsers.py)
- [browser.py](src/transparency_portal/infrastructure/browser.py)
- [requests.py](src/transparency_portal/schemas/requests.py)
- [responses.py](src/transparency_portal/schemas/responses.py)

## 👨‍💻 Autor

Desenvolvido por **Matheus**, com foco em transformar um processo público burocrático em uma solução mais elegante, auditável e pronta para automação.

🧠 Engenharia para reduzir atrito.  
⚙️ Automação para ganhar escala.  
📎 Documentação para deixar a entrega defendável.

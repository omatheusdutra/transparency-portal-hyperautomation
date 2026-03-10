# Relatório Técnico Resumido

## Decisões Técnicas

- `Playwright` como engine principal para maximizar robustez em headless, auto-waits e concorrência.
- `FastAPI` para entregar API moderna, tipada, documentada e pronta para demonstração via Swagger.
- Arquitetura em camadas com separação pragmática: domínio, aplicação, infraestrutura, automação e adapters.
- Parsing por snapshot HTML com `BeautifulSoup`, reduzindo acoplamento da extração aos seletores do navegador.
- `BrowserFactory` com browser compartilhado e `BrowserContext` isolado por execução.

## Desafios Enfrentados

- O Portal da Transparência possui estrutura pública sujeita a variação de DOM e tempo de resposta.
- Nem toda navegação do portal é amigável a um único seletor fixo.
- O desafio exige combinar automação visual, captura de evidência, serialização e resposta de API consistente.

## Mitigações

- Locators com fallback por texto, label, placeholder e botões.
- Parser independente da navegação e calibrado no `#main-content` real do portal.
- Timeouts por etapa + timeout global da consulta.
- Erros de negócio padronizados com as mensagens esperadas pelo desafio.
- Logging estruturado com `correlation_id`.

## Riscos Residuais

- Mudanças substanciais de layout podem exigir ajuste fino de heurísticas.
- Restrições anti-bot ou instabilidade do portal podem afetar o tempo de resposta.
- O detalhe de benefícios pode variar conforme o vínculo encontrado.
- Em alguns ambientes, o smoke E2E live pode exigir ajuste fino do runtime do Playwright antes da demo final.

## Plataforma Escolhida para a Parte 2

`Activepieces` foi escolhido como melhor opção para o bônus porque:

- possui plano/uso gratuito viável e boa ergonomia para demo;
- integra HTTP, Google Drive e Google Sheets sem fricção;
- permite orquestração visual simples para avaliador técnico e de negócio;
- é mais leve e objetivo para este caso do que uma plataforma enterprise mais pesada.

## Diferenciais Implementados

- `POST /consultar` com resposta padronizada.
- `GET /health`.
- `correlation_id` e `request_id`.
- Logging estruturado em JSON.
- `timings_ms` por etapa.
- Headless configurável.
- Concurrency-friendly com contexts isolados.
- Adapter opcional para Google Workspace.
- Busca orientada pela resposta oficial do endpoint público do portal.
- Documentação de arquitetura, bônus e apresentação.
- Smoke live validado contra o portal público em `2026-03-07`.

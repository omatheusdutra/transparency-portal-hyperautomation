# Roteiro de Apresentação

## Narrativa Recomendada

### Etapa 1. Arquitetura, decisões e desafios

Tempo sugerido: 4 a 6 minutos

Fale nesta ordem:

1. O desafio exige automação web robusta, API apresentável e suporte a concorrência.
2. A solução foi desenhada como produto: API, observabilidade, evidência e extensibilidade.
3. `Playwright` foi escolhido por estabilidade, headless moderno e contexts independentes.
4. O parser foi desacoplado da navegação para reduzir fragilidade.
5. A camada bônus foi pensada como hiperautomação de verdade, não apenas um script auxiliar.

### Etapa 2. Demonstração prática

Tempo sugerido: 5 a 7 minutos

Ordem da demo:

1. Abrir `Swagger` e mostrar `GET /health`.
2. Executar `POST /consultar` com CPF ou nome válido.
3. Mostrar o JSON retornado, com `evidence_base64`, `benefits` e `execution_metadata`.
4. Mostrar a screenshot salva quando `SAVE_ARTIFACTS=true`.
5. Rodar 2 ou 3 consultas em paralelo para provar isolamento.
6. Mostrar o fluxo bônus registrando Drive + Sheets.

## Como Demonstrar Concorrência

- Dispare múltiplas requisições em paralelo com `httpx.AsyncClient`.
- Destaque que o browser é reaproveitado, mas cada requisição usa um `BrowserContext` isolado.
- Mostre no payload final `request_id`, `correlation_id` e `timings_ms`.

## Como Provar Armazenamento Correto

- Mostrar o arquivo `.json` no Google Drive com nome padronizado.
- Mostrar a nova linha criada no Google Sheets com link do arquivo.
- Confirmar que o identificador do arquivo bate com a consulta executada.

## Estrutura de PPT Curto

Sugestão de 6 slides:

1. Problema e objetivo.
2. Arquitetura da solução.
3. Decisões técnicas e trade-offs.
4. Fluxo do robô e JSON final.
5. Bônus de hiperautomação.
6. Demo e próximos passos.

## Pontos para Enfatizar

- Robustez acima de automação frágil por seletor único.
- Qualidade de engenharia e não apenas funcionamento pontual.
- Segurança e observabilidade desde o desenho.
- Clareza para produção e para apresentação executiva.


from __future__ import annotations

from transparency_portal.automation.parsers import (
    build_person_detail_url,
    detect_no_result_message,
    extract_first_result_link,
    page_looks_like_detail,
    parse_benefit_detail_page,
    parse_person_detail_page,
    parse_search_results_payload,
)


def test_detect_no_results_message_for_name() -> None:
    html = "<html><body><main><p>Foram encontrados 0 resultados para o termo Joao</p></main></body></html>"

    assert (
        detect_no_result_message(html, "Joao") == "Foram encontrados 0 resultados para o termo Joao"
    )


def test_extract_first_result_link() -> None:
    html = """
    <html>
      <body>
        <main>
          <table>
            <tr><td><a href="/pessoa-fisica/12345678901-fulano">Fulano</a></td></tr>
          </table>
        </main>
      </body>
    </html>
    """

    assert (
        extract_first_result_link(html, "https://portaldatransparencia.gov.br")
        == "https://portaldatransparencia.gov.br/pessoa-fisica/12345678901-fulano"
    )


def test_parse_search_results_payload_and_build_detail_url() -> None:
    payload = parse_search_results_payload(
        {
            "registros": [
                {
                    "skPessoa": "12025530",
                    "nome": "PESSOA EXEMPLO",
                    "cpfNis": "CPF ***.430.835-**",
                    "descricaoRelacoesGovernoFederal": "Beneficiário de Programa Social",
                }
            ],
            "totalRegistros": 1,
        }
    )

    assert payload.total_registros == 1
    assert payload.registros[0].nome == "PESSOA EXEMPLO"
    assert (
        build_person_detail_url("https://portaldatransparencia.gov.br", payload.registros[0])
        == "https://portaldatransparencia.gov.br/busca/pessoa-fisica/12025530-pessoa-exemplo"
    )


def test_parse_person_detail_page_extracts_summary_sections_and_benefits() -> None:
    html = """
    <html>
      <body>
        <div id="main-content">
          <div class="container">
            <section class="dados-tabelados">
              <div class="row">
                <div class="col-xs-12 col-sm-4">
                  <strong>Nome</strong>
                  <span>PESSOA EXEMPLO</span>
                </div>
                <div class="col-xs-12 col-sm-3">
                  <strong>CPF</strong>
                  <span>***.430.835-**</span>
                </div>
                <div class="col-xs-12 col-sm-3">
                  <strong>Localidade</strong>
                  <span>MONTE SANTO - BA</span>
                </div>
              </div>
            </section>
            <h4>Panorama da relação da pessoa com o Governo Federal</h4>
            <div id="accordion1" class="br-accordion mt-4">
              <div id="accordion-recebimentos-recursos" class="content pt-0 px-3">
                <div class="box-ficha__resultados">
                  <div class="form-group">
                    <div class="br-table">
                      <div class="responsive">
                        <strong>Auxílio Brasil</strong>
                        <table>
                          <thead>
                            <tr>
                              <th>Detalhar</th>
                              <th>NIS</th>
                              <th>Nome</th>
                              <th>Valor Recebido</th>
                            </tr>
                          </thead>
                          <tbody>
                            <tr>
                              <td><a href="/beneficios/auxilio-brasil/123">Detalhar</a></td>
                              <td>1.645.884.805-7</td>
                              <td>PESSOA EXEMPLO</td>
                              <td>R$ 5.688,00</td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </div>
                    <div class="br-table">
                      <div class="responsive">
                        <strong>Beneficiário de Bolsa Família</strong>
                        <table>
                          <thead>
                            <tr>
                              <th>Detalhar</th>
                              <th>NIS</th>
                              <th>Nome</th>
                              <th>Valor Recebido</th>
                            </tr>
                          </thead>
                          <tbody>
                            <tr>
                              <td><a href="/beneficios/bolsa-familia/456">Detalhar</a></td>
                              <td>1.645.884.805-7</td>
                              <td>PESSOA EXEMPLO</td>
                              <td>R$ 20.824,00</td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </body>
    </html>
    """

    page_title, person_summary, sections, benefits = parse_person_detail_page(
        html,
        "https://portaldatransparencia.gov.br/busca/pessoa-fisica/12025530-maria-de-souza-silva-e-souza",
    )

    assert page_looks_like_detail(html) is True
    assert page_title == "Pessoa Física - Panorama da relação da pessoa com o Governo Federal"
    assert person_summary["resolved_name"] == "PESSOA EXEMPLO"
    assert person_summary["cpf"] == "***.430.835-**"
    assert person_summary["location"] == "MONTE SANTO - BA"
    assert {section.title for section in sections} >= {
        "Auxílio Brasil",
        "Beneficiário de Bolsa Família",
    }
    assert {benefit.benefit_name for benefit in benefits} == {"Auxílio Brasil", "Bolsa Família"}
    assert benefits[0].inline_summary


def test_parse_benefit_detail_page_extracts_summary_and_tables() -> None:
    html = """
    <html>
      <body>
        <div id="main-content">
          <div class="container">
            <section class="dados-tabelados">
              <div class="row">
                <div class="col-xs-12 col-sm-5">
                  <b>Nome</b>
                  <span>PESSOA EXEMPLO</span>
                </div>
                <div class="col-xs-12 col-sm-4">
                  <b>CPF</b>
                  <a id="cpfBeneficiario">***.430.835-**</a>
                </div>
                <div class="col-xs-12 col-sm-3">
                  <b>NIS</b>
                  <span>1.645.884.805-7</span>
                </div>
              </div>
            </section>
            <section class="dados-detalhados">
              <div id="accordion1" class="br-accordion">
                <div id="detalhe-valores-sacados" class="content px-1">
                  <div class="br-table">
                    <div class="responsive">
                      <strong>Total de recursos disponibilizados a partir de 2021</strong>
                      <table>
                        <thead>
                          <tr>
                            <th>Mês Folha</th>
                            <th>Mês Referência</th>
                            <th>UF</th>
                            <th>MUNICÍPIO</th>
                            <th>Valor Parcela</th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr>
                            <td>02/2023</td>
                            <td>02/2023</td>
                            <td>BA</td>
                            <td>MONTE SANTO</td>
                            <td>400,00</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </div>
            </section>
          </div>
        </div>
      </body>
    </html>
    """

    detail = parse_benefit_detail_page(
        html,
        "Auxílio Brasil",
        "https://portaldatransparencia.gov.br/beneficios/auxilio-brasil/123",
    )

    assert detail.summary["Nome"] == "PESSOA EXEMPLO"
    assert detail.summary["CPF"] == "***.430.835-**"
    assert detail.summary["NIS"] == "1.645.884.805-7"
    assert detail.sections
    assert detail.sections[0].tables[0].rows[0]["UF"] == "BA"

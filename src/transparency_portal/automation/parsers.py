from __future__ import annotations

from collections import OrderedDict
from collections.abc import Iterable
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString, Tag

from transparency_portal.domain.entities import (
    BenefitDetail,
    BenefitTarget,
    PageSection,
    SearchResultRecord,
    SearchResultsPayload,
    TableData,
)
from transparency_portal.services.normalization import coerce_summary_keys, normalize_label, slugify

BENEFIT_HREF_FRAGMENT = "/beneficios/"
SKIP_BENEFIT_HREFS = ("/beneficios/lista-consultas",)


def _clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\xa0", " ").split()).strip()


def _select_content_root(soup: BeautifulSoup) -> Tag:
    return soup.select_one("#main-content") or soup.select_one("main") or soup.body or soup


def _extract_inline_value(container: Tag, label_node: Tag) -> str:
    parts: list[str] = []
    for sibling in label_node.next_siblings:
        if isinstance(sibling, NavigableString):
            text = _clean_text(str(sibling))
        elif isinstance(sibling, Tag):
            text = _clean_text(sibling.get_text(" ", strip=True))
        else:
            text = ""
        if text:
            parts.append(text)
    return _clean_text(" ".join(parts))


def _extract_tables(container: Tag) -> list[TableData]:
    tables: list[TableData] = []
    for table in container.select("table"):
        headers = [
            _clean_text(header.get_text(" ", strip=True)) for header in table.select("thead th")
        ]
        if not headers:
            first_row = table.select_one("tr")
            if first_row:
                headers = [
                    _clean_text(cell.get_text(" ", strip=True))
                    for cell in first_row.select("th, td")
                ]

        rows: list[dict[str, str]] = []
        for row in table.select("tbody tr") or table.select("tr")[1:]:
            cells = [_clean_text(cell.get_text(" ", strip=True)) for cell in row.select("td, th")]
            if not any(cells):
                continue
            if headers and len(headers) == len(cells):
                rows.append(dict(zip(headers, cells, strict=False)))
            else:
                rows.append({f"column_{index + 1}": value for index, value in enumerate(cells)})

        if not rows:
            continue

        caption = table.find("caption")
        table_title = _clean_text(caption.get_text(" ", strip=True)) if caption else None
        if not table_title:
            title_candidate = table.find_previous(["h2", "h3", "h4", "strong", "b"])
            if (
                title_candidate
                and title_candidate.parent is not None
                and table.parent is not None
                and title_candidate.parent == table.parent
            ):
                table_title = _clean_text(title_candidate.get_text(" ", strip=True))
        tables.append(TableData(title=table_title, columns=headers, rows=rows))
    return tables


def _extract_key_values(container: Tag) -> dict[str, str]:
    data: OrderedDict[str, str] = OrderedDict()

    for dl in container.select("dl"):
        terms = dl.select("dt")
        descriptions = dl.select("dd")
        for term, description in zip(terms, descriptions, strict=False):
            key = _clean_text(term.get_text(" ", strip=True))
            value = _clean_text(description.get_text(" ", strip=True))
            if key and value and key not in data:
                data[key] = value

    for row in container.select("tr"):
        cells = row.select("th, td")
        if len(cells) != 2:
            continue
        key = _clean_text(cells[0].get_text(" ", strip=True))
        value = _clean_text(cells[1].get_text(" ", strip=True))
        if key and value and key not in data:
            data[key] = value

    for item in container.select("li"):
        strong = item.find(["strong", "b"])
        if strong is None:
            continue
        label = _clean_text(strong.get_text(" ", strip=True)).rstrip(":")
        text = _clean_text(item.get_text(" ", strip=True))
        if not label or label not in text:
            continue
        value = _clean_text(text.replace(label, "", 1)).lstrip(":").strip()
        if label and value and label not in data:
            data[label] = value

    for block in container.select(
        ".dados-tabelados .row > div, "
        ".dados-tabelados [class*='col-'], "
        ".dados-tabelados .campo, "
        ".dados-tabelados .form-group"
    ):
        label_node = block.find(["strong", "b"])
        if label_node is None:
            continue
        key = _clean_text(label_node.get_text(" ", strip=True)).rstrip(":")
        value = _extract_inline_value(block, label_node)
        if key and value and key not in data:
            data[key] = value

    return dict(data)


def _extract_notes(container: Tag) -> list[str]:
    notes: list[str] = []
    for element in container.select("p, li"):
        text = _clean_text(element.get_text(" ", strip=True))
        if len(text) < 12:
            continue
        if text not in notes:
            notes.append(text)
        if len(notes) >= 8:
            break
    return notes


def _select_section_nodes(main: Tag) -> list[Tag]:
    selectors = (
        "section",
        "article",
        ".content",
        ".item",
        ".br-table",
        ".br-card",
        ".card",
        ".panel",
        ".box",
        ".content-card",
    )
    nodes: list[Tag] = []
    for selector in selectors:
        for node in main.select(selector):
            if node not in nodes:
                nodes.append(node)
    if not nodes:
        nodes.append(main)
    return nodes


def _build_sections(nodes: Iterable[Tag]) -> list[PageSection]:
    sections: list[PageSection] = []
    seen_signatures: set[tuple[str, tuple[tuple[str, str], ...], int]] = set()
    for node in nodes:
        heading = node.find(["h2", "h3", "h4", "strong", "b"])
        title = _clean_text(heading.get_text(" ", strip=True)) if heading else ""
        summary = _extract_key_values(node)
        tables = _extract_tables(node)
        notes = _extract_notes(node)

        if not title and summary:
            title = next(iter(summary.keys()))
        if not title and tables:
            title = tables[0].title or "Tabela"
        if not title:
            continue

        signature = (title, tuple(summary.items()), len(tables))
        if signature in seen_signatures:
            continue
        seen_signatures.add(signature)
        sections.append(PageSection(title=title, summary=summary, tables=tables, notes=notes))
    return sections


def detect_no_result_message(html: str, search_value: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    text = _clean_text(soup.get_text(" ", strip=True))
    if "Não foi possível retornar os dados no tempo de resposta solicitado" in text:
        return "Não foi possível retornar os dados no tempo de resposta solicitado"
    if "Foram encontrados 0 resultados para o termo" in text:
        return f"Foram encontrados 0 resultados para o termo {search_value}"
    return None


def page_looks_like_detail(html: str) -> bool:
    text = _clean_text(BeautifulSoup(html, "html.parser").get_text(" ", strip=True))
    return "Panorama da relação da pessoa com o Governo Federal" in text


def extract_first_result_link(html: str, base_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    anchors = soup.select("main a[href], a[href]")
    candidates: list[str] = []
    for anchor in anchors:
        href = anchor.get("href")
        if not href:
            continue
        text = _clean_text(anchor.get_text(" ", strip=True))
        absolute = urljoin(base_url, href)
        label = absolute.lower()
        if "pessoa-fisica" not in label:
            continue
        if label.endswith("/pessoa-fisica/busca/lista") or "/pessoa-fisica/busca/lista?" in label:
            continue
        if not text:
            continue
        candidates.append(absolute)
    return candidates[0] if candidates else None


def parse_search_results_payload(payload: dict) -> SearchResultsPayload:
    registros = [
        SearchResultRecord(
            sk_pessoa=str(item.get("skPessoa", "")),
            nome=item.get("nome", ""),
            cpf_nis=item.get("cpfNis"),
            descricao_relacoes_governo_federal=item.get("descricaoRelacoesGovernoFederal"),
        )
        for item in payload.get("registros", [])
        if item.get("skPessoa") and item.get("nome")
    ]
    return SearchResultsPayload(
        total_registros=int(payload.get("totalRegistros", 0)),
        registros=registros,
        first_result_url=None,
    )


def build_person_detail_url(base_url: str, search_result: SearchResultRecord) -> str:
    return urljoin(
        base_url,
        f"/busca/pessoa-fisica/{search_result.sk_pessoa}-{slugify(search_result.nome)}",
    )


def _canonicalize_benefit_name(label: str, href: str | None = None) -> str | None:
    candidates = [normalize_label(label)]
    if href:
        candidates.append(normalize_label(href))

    for candidate in candidates:
        if "auxilio_brasil" in candidate:
            return "Auxílio Brasil"
        if "auxilio_emergencial" in candidate:
            return "Auxílio Emergencial"
        if "novo_bolsa_familia" in candidate:
            return "Novo Bolsa Família"
        if "bolsa_familia" in candidate or "beneficiario_de_bolsa_familia" in candidate:
            return "Bolsa Família"
    return None


def _collect_benefit_targets(main: Tag, base_url: str) -> list[BenefitTarget]:
    targets: list[BenefitTarget] = []

    for card in main.select("#accordion-recebimentos-recursos .br-table, .br-table"):
        anchor = card.select_one(f"a[href*='{BENEFIT_HREF_FRAGMENT}']")
        if anchor is None:
            continue

        href = anchor.get("href")
        if not href or any(skip_href in href for skip_href in SKIP_BENEFIT_HREFS):
            continue

        title_node = card.find(["strong", "h2", "h3", "h4", "b"])
        raw_title = _clean_text(title_node.get_text(" ", strip=True)) if title_node else ""
        benefit_name = _canonicalize_benefit_name(raw_title, href)
        if benefit_name is None:
            continue

        tables = _extract_tables(card)
        inline_summary = tables[0].rows[0] if tables and tables[0].rows else {}
        targets.append(
            BenefitTarget(
                benefit_name=benefit_name,
                url=urljoin(base_url, href),
                inline_summary=inline_summary,
                inline_notes=_extract_notes(card),
            )
        )

    if not targets:
        for anchor in main.select(f"a[href*='{BENEFIT_HREF_FRAGMENT}']"):
            href = anchor.get("href")
            if not href or any(skip_href in href for skip_href in SKIP_BENEFIT_HREFS):
                continue

            benefit_name = _canonicalize_benefit_name(
                _clean_text(anchor.get_text(" ", strip=True)),
                href,
            )
            if benefit_name is None:
                continue
            targets.append(BenefitTarget(benefit_name=benefit_name, url=urljoin(base_url, href)))

    unique: dict[tuple[str, str | None], BenefitTarget] = {}
    for target in targets:
        unique[(target.benefit_name, target.url)] = target
    return list(unique.values())


def parse_person_detail_page(
    html: str, current_url: str
) -> tuple[str, dict[str, str], list[PageSection], list[BenefitTarget]]:
    soup = BeautifulSoup(html, "html.parser")
    main = _select_content_root(soup)
    page_summary_container = main.select_one("section.dados-tabelados") or main
    page_summary = _extract_key_values(page_summary_container)

    overview_heading = main.find(["h4", "h3", "h2"])
    overview_title = (
        _clean_text(overview_heading.get_text(" ", strip=True)) if overview_heading else ""
    )
    page_title = (
        f"Pessoa Física - {overview_title}"
        if overview_title and "Panorama" in overview_title
        else "Pessoa Física"
    )

    overview_root = main.select_one("#accordion-recebimentos-recursos") or main
    sections = _build_sections(_select_section_nodes(overview_root))
    benefit_targets = _collect_benefit_targets(overview_root, current_url)

    resolved_name = page_summary.get("Nome") or page_summary.get("Nome civil")
    if not resolved_name:
        for heading in main.find_all(["h1", "h2", "h3", "h4"]):
            heading_text = _clean_text(heading.get_text(" ", strip=True))
            if "Pessoa Física" not in heading_text and len(heading_text) > 5:
                resolved_name = heading_text
                break

    person_summary = {
        "resolved_name": resolved_name,
        "cpf": page_summary.get("CPF"),
        "nis": page_summary.get("NIS"),
        "location": page_summary.get("Localidade"),
        "source_url": current_url,
        "attributes": coerce_summary_keys(page_summary),
    }
    return page_title, person_summary, sections, benefit_targets


def parse_benefit_detail_page(html: str, benefit_name: str, current_url: str) -> BenefitDetail:
    soup = BeautifulSoup(html, "html.parser")
    main = _select_content_root(soup)
    summary_container = main.select_one("section.dados-tabelados") or main
    detail_container = main.select_one("section.dados-detalhados") or main
    summary = _extract_key_values(summary_container)
    sections = _build_sections(_select_section_nodes(detail_container))
    return BenefitDetail(
        benefit_name=benefit_name,
        source_url=current_url,
        summary=summary,
        sections=sections,
    )

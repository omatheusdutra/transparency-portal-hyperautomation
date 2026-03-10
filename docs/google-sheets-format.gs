function setupConsultaSheet() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  const consultaSheet = refreshWorkbookFormatting_(spreadsheet);
  spreadsheet.setActiveSheet(consultaSheet);
}

function setupHyperautomationWorkbook() {
  setupConsultaSheet();
}

function setupConsultaAutomation() {
  const spreadsheet = SpreadsheetApp.getActiveSpreadsheet();
  refreshWorkbookFormatting_(spreadsheet);
  installAutomationTriggers_(spreadsheet);
}

function refreshWorkbookAutomation() {
  refreshWorkbookFormatting_(SpreadsheetApp.getActiveSpreadsheet());
}

function handleSpreadsheetEdit(e) {
  refreshWorkbookFormatting_(e && e.source ? e.source : SpreadsheetApp.getActiveSpreadsheet());
}

function handleSpreadsheetChange(e) {
  refreshWorkbookFormatting_(e && e.source ? e.source : SpreadsheetApp.getActiveSpreadsheet());
}

function refreshWorkbookFormatting_(spreadsheet) {
  const consultaSheet = ensureConsultaSheet_(spreadsheet);
  setupDashboardSheet_(spreadsheet);
  return consultaSheet;
}

function ensureConsultaSheet_(spreadsheet) {
  const sheetName = 'consultas';
  const headers = [
    'identificador_unico',
    'nome',
    'cpf',
    'data_hora_consulta',
    'link_drive',
  ];

  let sheet = spreadsheet.getSheetByName(sheetName);
  if (!sheet) {
    sheet = spreadsheet.insertSheet(sheetName);
  }

  sheet.clearConditionalFormatRules();
  sheet.clearFormats();
  sheet.getBandings().forEach((banding) => banding.remove());
  sheet.setHiddenGridlines(true);

  const headerRange = sheet.getRange(1, 1, 1, headers.length);
  headerRange.setValues([headers]);
  headerRange
    .setFontFamily('Arial')
    .setFontSize(11)
    .setFontWeight('bold')
    .setFontColor('#FFFFFF')
    .setBackground('#16324F')
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle');

  sheet.setFrozenRows(1);
  sheet.setRowHeight(1, 38);
  sheet.setColumnWidths(1, 1, 190);
  sheet.setColumnWidths(2, 1, 320);
  sheet.setColumnWidths(3, 1, 170);
  sheet.setColumnWidths(4, 1, 210);
  sheet.setColumnWidths(5, 1, 340);

  const maxRows = Math.max(sheet.getMaxRows(), 1000);
  const dataRange = sheet.getRange(2, 1, maxRows - 1, headers.length);
  dataRange
    .setFontFamily('Arial')
    .setFontSize(10)
    .setFontColor('#1F2937')
    .setBackground('#FFFFFF')
    .setVerticalAlignment('middle')
    .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);

  sheet.getRange(2, 1, maxRows - 1, 1).setHorizontalAlignment('center');
  sheet.getRange(2, 2, maxRows - 1, 1).setHorizontalAlignment('center');
  sheet
    .getRange(2, 3, maxRows - 1, 1)
    .setHorizontalAlignment('center')
    .setFontFamily('Courier New');
  sheet.getRange(2, 4, maxRows - 1, 1).setHorizontalAlignment('center');
  sheet.getRange(2, 4, maxRows - 1, 1).setNumberFormat('dd/mm/yyyy hh:mm:ss');

  const linkRange = sheet.getRange(2, 5, maxRows - 1, 1);
  linkRange.setFontColor('#0B57D0');
  linkRange.setFontLine('underline');
  linkRange.setHorizontalAlignment('center');

  const fullRange = sheet.getRange(1, 1, maxRows, headers.length);
  fullRange.setBorder(
    true,
    true,
    true,
    true,
    true,
    true,
    '#D0D7DE',
    SpreadsheetApp.BorderStyle.SOLID
  );

  const existingFilter = sheet.getFilter();
  if (existingFilter) {
    existingFilter.remove();
  }
  sheet.getDataRange().createFilter();

  const banding = sheet.getRange(1, 1, maxRows, headers.length).applyRowBanding(
    SpreadsheetApp.BandingTheme.LIGHT_GREY
  );
  banding.setHeaderRowColor('#16324F');
  banding.setFirstRowColor('#F8FAFC');
  banding.setSecondRowColor('#FFFFFF');

  const rules = [
    SpreadsheetApp.newConditionalFormatRule()
      .whenFormulaSatisfied('=LEN($E2)>0')
      .setBackground('#ECFDF3')
      .setRanges([sheet.getRange(2, 5, maxRows - 1, 1)])
      .build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenFormulaSatisfied('=AND(LEN($A2)>0,LEN($E2)=0)')
      .setBackground('#FEF3C7')
      .setRanges([sheet.getRange(2, 1, maxRows - 1, headers.length)])
      .build(),
  ];
  sheet.setConditionalFormatRules(rules);
  formatDriveLinks_(sheet);

  sheet.setTabColor('#1D4ED8');
  return sheet;
}

function setupDashboardSheet_(spreadsheet) {
  const dashboardData = getDashboardData_(spreadsheet);
  const sheetName = 'dashboard';
  let sheet = spreadsheet.getSheetByName(sheetName);
  if (!sheet) {
    sheet = spreadsheet.insertSheet(sheetName);
  }

  sheet.getRange(1, 1, 20, 10).breakApart();
  sheet.clear();
  sheet.clearFormats();
  sheet.clearConditionalFormatRules();
  sheet.getBandings().forEach((banding) => banding.remove());
  sheet.setHiddenGridlines(true);
  sheet.getRange('A1:J22').setBackground('#F5F7FA');

  sheet.setColumnWidth(1, 42);
  sheet.setColumnWidths(2, 8, 126);
  sheet.setColumnWidth(10, 28);
  sheet.setRowHeights(1, 22, 34);

  const titleRange = sheet.getRange('A1:G2');
  titleRange.merge();
  titleRange
    .setValue('CENTRO EXECUTIVO DE CONSULTAS JSON')
    .setFontFamily('Arial')
    .setFontSize(22)
    .setFontWeight('bold')
    .setFontColor('#FFFFFF')
    .setBackground('#0B1F33')
    .setHorizontalAlignment('left')
    .setVerticalAlignment('middle');

  const refreshTitle = sheet.getRange('H1:J1');
  refreshTitle.merge();
  refreshTitle
    .setValue('ULTIMA ATUALIZACAO')
    .setFontFamily('Arial')
    .setFontSize(9)
    .setFontWeight('bold')
    .setFontColor('#C6D4E1')
    .setBackground('#0B1F33')
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle');

  const refreshValue = sheet.getRange('H2:J2');
  refreshValue.merge();
  refreshValue
    .setValue(dashboardData.lastConsultationAt)
    .setFontFamily('Arial')
    .setFontSize(12)
    .setFontWeight('bold')
    .setFontColor('#FFFFFF')
    .setBackground('#0B1F33')
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle');

  const subtitleRange = sheet.getRange('A3:J3');
  subtitleRange.merge();
  subtitleRange
    .setValue('Monitoramento executivo da hiperautomacao do Portal da Transparencia com Google Drive e Google Sheets')
    .setFontFamily('Arial')
    .setFontSize(10)
    .setFontColor('#D8E1EA')
    .setBackground('#16324F')
    .setHorizontalAlignment('left')
    .setVerticalAlignment('middle');

  buildMetricCard_(
    sheet,
    'B5:C5',
    'B6:C8',
    'TOTAL DE CONSULTAS',
    dashboardData.totalConsultations,
    '#DBEAFE',
    '#1D4ED8',
    '#FFFFFF'
  );
  buildMetricCard_(
    sheet,
    'D5:E5',
    'D6:E8',
    'ARQUIVOS NO DRIVE',
    dashboardData.driveLinks,
    '#DCFCE7',
    '#15803D',
    '#FFFFFF'
  );
  buildMetricCard_(
    sheet,
    'F5:G5',
    'F6:G8',
    'PENDENCIAS',
    dashboardData.pendingCount,
    '#FEF3C7',
    '#B45309',
    '#FFFFFF'
  );
  buildMetricCard_(
    sheet,
    'H5:I5',
    'H6:I8',
    'TAXA DE ARQUIVAMENTO',
    dashboardData.archiveRate,
    '#EDE9FE',
    '#6D28D9',
    '#FFFFFF'
  );

  buildInfoPanel_(
    sheet,
    'B10:E10',
    'B11:E14',
    'ULTIMA CONSULTA',
    dashboardData.lastConsultationAt,
    '#EAF2FF',
    '#FFFFFF'
  );

  buildInfoPanel_(
    sheet,
    'F10:I10',
    'F11:I14',
    'ULTIMO REGISTRO',
    dashboardData.lastRecordText,
    '#EAF2FF',
    '#FFFFFF'
  );

  const statusTitle = sheet.getRange('B16:D16');
  statusTitle.merge();
  statusTitle
    .setValue('STATUS DO FLUXO')
    .setFontFamily('Arial')
    .setFontSize(11)
    .setFontWeight('bold')
    .setFontColor('#16324F')
    .setBackground('#EAF2FF')
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle');

  const statusValue = sheet.getRange('B17:D20');
  statusValue.merge();
  statusValue
    .setValue(dashboardData.status)
    .setFontFamily('Arial')
    .setFontSize(16)
    .setFontWeight('bold')
    .setFontColor('#16324F')
    .setBackground('#FFFFFF')
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle')
    .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);

  buildInfoPanel_(
    sheet,
    'E16:I16',
    'E17:I20',
    'RESUMO EXECUTIVO',
    dashboardData.executiveSummary,
    '#EAF2FF',
    '#FFFFFF'
  );

  const identityBlock = sheet.getRange('A5:A20');
  identityBlock.merge();
  identityBlock
    .setValue('HYPERAUTOMATION')
    .setFontFamily('Arial')
    .setFontSize(12)
    .setFontWeight('bold')
    .setFontColor('#FFFFFF')
    .setBackground('#0F766E')
    .setVerticalText(true)
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle');

  const dashboardRules = [
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo('SINCRONIZADO')
      .setBackground('#DCFCE7')
      .setRanges([statusValue])
      .build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo('COM PENDENCIAS')
      .setBackground('#FEF3C7')
      .setRanges([statusValue])
      .build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo('SEM DADOS')
      .setBackground('#E5E7EB')
      .setRanges([statusValue])
      .build(),
  ];
  sheet.setConditionalFormatRules(dashboardRules);

  sheet.getRange('B5:I20').setBorder(
    true,
    true,
    true,
    true,
    true,
    true,
    '#CBD5E1',
    SpreadsheetApp.BorderStyle.SOLID
  );
  sheet.setTabColor('#0F766E');
}

function buildMetricCard_(sheet, titleA1, valueA1, title, value, titleBackground, accentColor, valueBackground) {
  const titleRange = sheet.getRange(titleA1);
  titleRange.merge();
  titleRange
    .setValue(title)
    .setFontFamily('Arial')
    .setFontSize(9)
    .setFontWeight('bold')
    .setFontColor('#475467')
    .setBackground(titleBackground)
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle');

  const valueRange = sheet.getRange(valueA1);
  valueRange.merge();
  valueRange
    .setValue(value)
    .setFontFamily('Arial')
    .setFontSize(18)
    .setFontWeight('bold')
    .setFontColor('#16324F')
    .setBackground(valueBackground)
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle')
    .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);

  titleRange.setBorder(
    true,
    true,
    false,
    true,
    true,
    true,
    accentColor,
    SpreadsheetApp.BorderStyle.SOLID_MEDIUM
  );
  valueRange.setBorder(
    false,
    true,
    true,
    true,
    true,
    true,
    accentColor,
    SpreadsheetApp.BorderStyle.SOLID_MEDIUM
  );
}

function buildInfoPanel_(sheet, titleA1, bodyA1, title, value, titleBackground, bodyBackground) {
  const titleRange = sheet.getRange(titleA1);
  titleRange.merge();
  titleRange
    .setValue(title)
    .setFontFamily('Arial')
    .setFontSize(10)
    .setFontWeight('bold')
    .setFontColor('#16324F')
    .setBackground(titleBackground)
    .setHorizontalAlignment('center')
    .setVerticalAlignment('middle')
    .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);

  const bodyRange = sheet.getRange(bodyA1);
  bodyRange.merge();
  bodyRange
    .setValue(value)
    .setFontFamily('Arial')
    .setFontSize(10)
    .setFontColor('#1F2937')
    .setBackground(bodyBackground)
    .setHorizontalAlignment('left')
    .setVerticalAlignment('top')
    .setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);

  titleRange.setBorder(
    true,
    true,
    false,
    true,
    true,
    true,
    '#CBD5E1',
    SpreadsheetApp.BorderStyle.SOLID
  );
  bodyRange.setBorder(
    false,
    true,
    true,
    true,
    true,
    true,
    '#CBD5E1',
    SpreadsheetApp.BorderStyle.SOLID
  );
}

function getDashboardData_(spreadsheet) {
  const consultaSheet = spreadsheet.getSheetByName('consultas');
  const timezone = spreadsheet.getSpreadsheetTimeZone() || Session.getScriptTimeZone() || 'America/Sao_Paulo';
  if (!consultaSheet) {
    return {
      totalConsultations: 0,
      driveLinks: 0,
      pendingCount: 0,
      archiveRate: '0,0%',
      lastConsultationAt: 'Sem dados',
      lastRecordText: 'Sem dados ainda',
      status: 'SEM DADOS',
      executiveSummary: 'Aguardando primeira consulta',
    };
  }

  const lastRow = consultaSheet.getLastRow();
  if (lastRow < 2) {
    return {
      totalConsultations: 0,
      driveLinks: 0,
      pendingCount: 0,
      archiveRate: '0,0%',
      lastConsultationAt: 'Sem dados',
      lastRecordText: 'Sem dados ainda',
      status: 'SEM DADOS',
      executiveSummary: 'Aguardando primeira consulta',
    };
  }

  const values = consultaSheet.getRange(2, 1, lastRow - 1, 5).getValues();
  const richLinks = consultaSheet.getRange(2, 5, lastRow - 1, 1).getRichTextValues();
  const rows = values
    .map((row, index) => ({
      values: row,
      linkUrl: richLinks[index][0] ? richLinks[index][0].getLinkUrl() || '' : '',
    }))
    .filter((row) => row.values.some((cell) => String(cell).trim() !== '') || row.linkUrl);

  const totalConsultations = rows.length;
  const driveLinks = rows.filter((row) => row.linkUrl || String(row.values[4] || '').trim() !== '').length;
  const pendingCount = Math.max(totalConsultations - driveLinks, 0);
  const archiveRate =
    totalConsultations === 0
      ? '0,0%'
      : `${((driveLinks / totalConsultations) * 100).toLocaleString('pt-BR', {
          minimumFractionDigits: 1,
          maximumFractionDigits: 1,
        })}%`;

  const lastRowEntry = totalConsultations > 0 ? rows[rows.length - 1] : { values: ['', '', '', '', ''], linkUrl: '' };
  const lastRowData = lastRowEntry.values;
  const lastDateValue = lastRowData[3];
  const lastConsultationAt = formatDashboardDate_(lastDateValue, timezone);
  const lastRecordText =
    totalConsultations === 0
      ? 'Sem dados ainda'
      : `Nome: ${String(lastRowData[1] || 'N/A')}\nCPF: ${String(lastRowData[2] || 'N/A')}\nIdentificador: ${String(lastRowData[0] || 'N/A')}`;
  const lastDriveLink = lastRowEntry.linkUrl || String(lastRowData[4] || '').trim() || 'Sem link';
  const status =
    totalConsultations === 0
      ? 'SEM DADOS'
      : pendingCount === 0
        ? 'SINCRONIZADO'
        : 'COM PENDENCIAS';
  const executiveSummary =
    totalConsultations === 0
      ? 'Aguardando primeira consulta'
      : `Links no Drive: ${driveLinks}\nPendencias: ${pendingCount}\nUltimo link: ${lastDriveLink}`;

  return {
    totalConsultations,
    driveLinks,
    pendingCount,
    archiveRate,
    lastConsultationAt,
    lastRecordText,
    status,
    executiveSummary,
  };
}

function formatDashboardDate_(value, timezone) {
  if (!value) {
    return 'Sem dados';
  }
  if (Object.prototype.toString.call(value) === '[object Date]' && !isNaN(value)) {
    return Utilities.formatDate(value, timezone, 'dd/MM/yyyy HH:mm:ss');
  }

  if (typeof value === 'string' && /^\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}:\d{2}$/.test(value)) {
    return value;
  }

  const parsed = new Date(value);
  if (!isNaN(parsed)) {
    return Utilities.formatDate(parsed, timezone, 'dd/MM/yyyy HH:mm:ss');
  }

  return String(value);
}

function formatDriveLinks_(sheet) {
  const lastRow = sheet.getLastRow();
  if (lastRow < 2) {
    return;
  }

  const range = sheet.getRange(2, 5, lastRow - 1, 1);
  const values = range.getValues();
  const richTextValues = range.getRichTextValues();
  const formatted = values.map((row, index) => {
    const rawValue = String(row[0] || '').trim();
    const existingRichText = richTextValues[index][0];
    const existingLink = existingRichText ? existingRichText.getLinkUrl() || '' : '';
    const url = rawValue.startsWith('http') ? rawValue : existingLink;

    if (!url) {
      return [SpreadsheetApp.newRichTextValue().setText(rawValue).build()];
    }

    return [
      SpreadsheetApp.newRichTextValue()
        .setText('Abrir JSON')
        .setLinkUrl(url)
        .build(),
    ];
  });

  range.setRichTextValues(formatted);
}

function installAutomationTriggers_(spreadsheet) {
  const spreadsheetId = spreadsheet.getId();
  const targetHandlers = ['handleSpreadsheetEdit', 'handleSpreadsheetChange', 'refreshWorkbookAutomation'];

  ScriptApp.getProjectTriggers().forEach((trigger) => {
    const handler = trigger.getHandlerFunction();
    if (!targetHandlers.includes(handler)) {
      return;
    }

    const sourceId =
      trigger.getTriggerSourceId && typeof trigger.getTriggerSourceId === 'function'
        ? trigger.getTriggerSourceId()
        : null;

    if (!sourceId || sourceId === spreadsheetId || handler === 'refreshWorkbookAutomation') {
      ScriptApp.deleteTrigger(trigger);
    }
  });

  ScriptApp.newTrigger('handleSpreadsheetEdit').forSpreadsheet(spreadsheet).onEdit().create();
  ScriptApp.newTrigger('handleSpreadsheetChange').forSpreadsheet(spreadsheet).onChange().create();
  ScriptApp.newTrigger('refreshWorkbookAutomation').timeBased().everyMinutes(5).create();
}

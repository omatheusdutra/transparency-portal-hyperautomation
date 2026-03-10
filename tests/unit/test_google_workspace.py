from __future__ import annotations

from transparency_portal.adapters.google_workspace import GoogleWorkspaceArchiver
from transparency_portal.infrastructure.config import Settings


class _DriveCreateRequest:
    def __init__(self, response: dict) -> None:
        self._response = response

    def execute(self) -> dict:
        return self._response


class _FakeDriveFiles:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, *, body: dict, media_body: object, fields: str) -> _DriveCreateRequest:
        self.calls.append({"body": body, "media_body": media_body, "fields": fields})
        return _DriveCreateRequest(
            {
                "id": "drive-file-123",
                "name": body["name"],
                "webViewLink": "https://drive.google.com/file/d/drive-file-123/view",
            }
        )


class _FakeDriveService:
    def __init__(self) -> None:
        self.files_api = _FakeDriveFiles()

    def files(self) -> _FakeDriveFiles:
        return self.files_api


class _SheetsAppendRequest:
    def execute(self) -> dict:
        return {"updates": {"updatedRows": 1}}


class _FakeSheetsValues:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def append(self, **kwargs: dict) -> _SheetsAppendRequest:
        self.calls.append(kwargs)
        return _SheetsAppendRequest()


class _FakeSheetsSpreadsheets:
    def __init__(self) -> None:
        self.values_api = _FakeSheetsValues()

    def values(self) -> _FakeSheetsValues:
        return self.values_api


class _FakeSheetsService:
    def __init__(self) -> None:
        self.spreadsheets_api = _FakeSheetsSpreadsheets()

    def spreadsheets(self) -> _FakeSheetsSpreadsheets:
        return self.spreadsheets_api


def _build_settings(**overrides: object) -> Settings:
    values = {
        "google_drive_folder_id": "drive-folder-id",
        "google_sheets_spreadsheet_id": "spreadsheet-id",
        "google_sheets_worksheet_name": "consultas",
    }
    values.update(overrides)
    return Settings.model_construct(
        **values,
    )


def test_resolve_identifier_prefers_numeric_search_value_for_nis() -> None:
    archiver = GoogleWorkspaceArchiver(_build_settings())
    payload = {
        "data": {
            "request": {"search_mode": "nis", "search_value": "123.456.789-01"},
            "person_summary": {"cpf": "***.123.456-**", "resolved_name": "Pessoa Exemplo"},
        },
        "metadata": {"request_id": "req-123"},
    }

    identifier = archiver._resolve_identifier(payload)

    assert identifier == "12345678901"


def test_archive_consultation_uploads_json_and_appends_sheet_row(monkeypatch) -> None:
    drive_service = _FakeDriveService()
    sheets_service = _FakeSheetsService()
    archiver = GoogleWorkspaceArchiver(_build_settings())

    monkeypatch.setattr(
        archiver,
        "_build_clients",
        lambda: (drive_service, sheets_service),
    )
    monkeypatch.setattr(archiver, "_build_upload_media", lambda payload: "media-upload")

    payload = {
        "data": {
            "request": {"search_mode": "nis", "search_value": "12345678901"},
            "person_summary": {
                "resolved_name": "PESSOA EXEMPLO",
                "cpf": "***.123.456-**",
            },
        },
        "metadata": {"request_id": "req-123"},
    }

    result = archiver.archive_consultation(payload)

    assert result["identifier"] == "12345678901"
    assert result["file_name"].startswith("12345678901_")
    assert result["file_name"].endswith(".json")
    assert result["file_link"] == "https://drive.google.com/file/d/drive-file-123/view"

    drive_call = drive_service.files_api.calls[0]
    assert drive_call["body"]["parents"] == ["drive-folder-id"]
    assert drive_call["media_body"] == "media-upload"

    sheet_call = sheets_service.spreadsheets_api.values_api.calls[0]
    assert sheet_call["spreadsheetId"] == "spreadsheet-id"
    assert sheet_call["range"] == "consultas!A:E"
    row = sheet_call["body"]["values"][0]
    assert row[0] == "12345678901"
    assert row[1] == "PESSOA EXEMPLO"
    assert row[2] == "***.123.456-**"
    assert row[4] == "https://drive.google.com/file/d/drive-file-123/view"


def test_archive_consultation_requires_drive_folder_id() -> None:
    archiver = GoogleWorkspaceArchiver(_build_settings(google_drive_folder_id=None))

    try:
        archiver.archive_consultation({})
    except RuntimeError as exc:
        assert str(exc) == "GOOGLE_DRIVE_FOLDER_ID não configurado."
    else:  # pragma: no cover
        raise AssertionError("Expected RuntimeError when Google Drive folder id is missing.")

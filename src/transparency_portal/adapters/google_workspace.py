from __future__ import annotations

import json
import re
import unicodedata
from datetime import UTC, datetime
from io import BytesIO

from transparency_portal.infrastructure.config import Settings


class GoogleWorkspaceArchiver:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def archive_consultation(self, payload: dict) -> dict:
        self._validate_required_settings()
        drive_service, sheets_service = self._build_clients()
        archived_at = datetime.now(UTC)
        identifier = self._resolve_identifier(payload)
        filename = f"{identifier}_{archived_at.strftime('%Y%m%dT%H%M%SZ')}.json"

        metadata = {"name": filename, "parents": [self._settings.google_drive_folder_id]}
        media = self._build_upload_media(payload)

        uploaded_file = (
            drive_service.files()
            .create(
                body=metadata,
                media_body=media,
                fields="id, webViewLink, name",
            )
            .execute()
        )

        row = [
            identifier,
            payload.get("data", {}).get("person_summary", {}).get("resolved_name"),
            payload.get("data", {}).get("person_summary", {}).get("cpf"),
            archived_at.isoformat(),
            uploaded_file.get("webViewLink"),
        ]
        sheets_service.spreadsheets().values().append(
            spreadsheetId=self._settings.google_sheets_spreadsheet_id,
            range=f"{self._settings.google_sheets_worksheet_name}!A:E",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [row]},
        ).execute()

        return {
            "identifier": identifier,
            "file_id": uploaded_file.get("id"),
            "file_name": uploaded_file.get("name"),
            "file_link": uploaded_file.get("webViewLink"),
        }

    def _validate_required_settings(self) -> None:
        if not self._settings.google_drive_folder_id:
            raise RuntimeError("GOOGLE_DRIVE_FOLDER_ID não configurado.")
        if not self._settings.google_sheets_spreadsheet_id:
            raise RuntimeError("GOOGLE_SHEETS_SPREADSHEET_ID não configurado.")

    def _build_clients(self):
        try:
            from google.oauth2.service_account import Credentials
            from googleapiclient.discovery import build
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "Dependências opcionais do bônus não instaladas. Use: pip install .[bonus]"
            ) from exc

        if not self._settings.google_service_account_file:
            raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_FILE não configurado.")

        scopes = [
            "https://www.googleapis.com/auth/drive.file",
            "https://www.googleapis.com/auth/spreadsheets",
        ]
        credentials = Credentials.from_service_account_file(
            self._settings.google_service_account_file,
            scopes=scopes,
        )
        drive_service = build("drive", "v3", credentials=credentials, cache_discovery=False)
        sheets_service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        return drive_service, sheets_service

    def _build_upload_media(self, payload: dict):
        from googleapiclient.http import MediaIoBaseUpload

        buffer = BytesIO(json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"))
        return MediaIoBaseUpload(buffer, mimetype="application/json", resumable=False)

    def _resolve_identifier(self, payload: dict) -> str:
        request = payload.get("data", {}).get("request", {})
        summary = payload.get("data", {}).get("person_summary", {})
        search_mode = str(request.get("search_mode") or "").lower()
        search_value = str(request.get("search_value") or "")

        if search_mode in {"cpf", "nis"}:
            digits = re.sub(r"\D", "", search_value)
            if digits:
                return digits

        for value in (
            summary.get("cpf"),
            summary.get("nis"),
            payload.get("metadata", {}).get("request_id"),
            payload.get("data", {}).get("execution_metadata", {}).get("request_id"),
            summary.get("resolved_name"),
            search_value,
        ):
            normalized = self._normalize_identifier(value)
            if normalized:
                return normalized

        return "consulta"

    def _normalize_identifier(self, value: object) -> str | None:
        if value is None:
            return None

        text = str(value).strip()
        if not text:
            return None

        digits = re.sub(r"\D", "", text)
        if digits:
            return digits

        ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
        slug = re.sub(r"[^A-Za-z0-9]+", "-", ascii_text).strip("-").lower()
        if not slug:
            return None
        return slug[:80]

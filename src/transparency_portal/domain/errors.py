from __future__ import annotations

from typing import Any


class TransparencyPortalError(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: str,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.retryable = retryable
        self.details = details or {}


class PortalSearchNoResultsError(TransparencyPortalError):
    pass


class PortalResponseTimeoutError(TransparencyPortalError):
    pass


class PortalNavigationError(TransparencyPortalError):
    pass


class PortalParsingError(TransparencyPortalError):
    pass


class PortalAutomationError(TransparencyPortalError):
    pass

"""Errors raised by the MakerWorld client. Messages are user-facing (translated with i18n.tr)."""


class MwError(Exception):
    status = 502

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        if status:
            self.status = status


class MwAuthError(MwError):
    status = 401


class MwCooloff(MwError):
    """HTTP 418 (captcha bound to our IP): do not call the API for 6 hours."""
    status = 429


class MwLimit(MwError):
    """Daily download limit (HTTP 400, code -1)."""
    status = 429

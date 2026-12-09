"""Log redaction: tokens, codes, passwords, e-mails and signed URL queries never reach the log."""
import logging
import re

_EMAIL = re.compile(r"([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
_BEARER = re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]+")
_KEYED = re.compile(
    r"(?i)(\"?(?:authorization|access_?token|refresh_?token|token|password|passwd|verify_?code|"
    r"code|tfa_?key|supervisor_token|signature|x-amz-signature)\"?\s*[:=]\s*\"?)(?:bearer\s+)?[^\s\",&}]+"
)
_URL_QUERY = re.compile(r"(https?://[^\s?\"'#]+)\?[^\s\"'#]*")


def mask_email(email: str) -> str:
    return _EMAIL.sub(lambda m: f"{m.group(1)}***@{m.group(2)}", email or "")


def redact(text: str) -> str:
    text = _BEARER.sub("Bearer ***", text)
    text = _KEYED.sub(r"\1***", text)
    text = _URL_QUERY.sub(r"\1?...", text)
    return mask_email(text)


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            record.msg = redact(record.getMessage())
            record.args = ()
        except Exception:  # never break logging
            pass
        return True


class RedactFormatter(logging.Formatter):
    """Redacts the finished line, tracebacks included."""

    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


def install(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(RedactFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(RedactFilter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)

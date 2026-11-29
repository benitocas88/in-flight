from logging import Filter, LogRecord

from structlog.contextvars import get_contextvars


class RequestIdFilter(Filter):
    def filter(self, record: LogRecord) -> bool:
        try:
            request_id = get_contextvars()["request_id"]
            setattr(record, "request_id", request_id)
        except KeyError:
            pass
        return True

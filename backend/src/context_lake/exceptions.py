from fastapi import Request
from fastapi.responses import JSONResponse


class ProblemDetail(Exception):
    """RFC 7807 Problem Details exception base class."""

    def __init__(
        self,
        status: int,
        title: str,
        detail: str,
        type_uri: str = "about:blank",
        instance: str | None = None,
    ) -> None:
        self.status = status
        self.title = title
        self.detail = detail
        self.type_uri = type_uri
        self.instance = instance
        super().__init__(detail)


class NotFound(ProblemDetail):
    """404 Not Found."""

    def __init__(self, detail: str, **kwargs) -> None:
        super().__init__(status=404, title="Not Found", detail=detail, **kwargs)


class Conflict(ProblemDetail):
    """409 Conflict."""

    def __init__(self, detail: str, **kwargs) -> None:
        super().__init__(status=409, title="Conflict", detail=detail, **kwargs)


class ValidationError(ProblemDetail):
    """422 Unprocessable Entity."""

    def __init__(self, detail: str, **kwargs) -> None:
        super().__init__(status=422, title="Validation Error", detail=detail, **kwargs)


class ServiceUnavailable(ProblemDetail):
    """503 Service Unavailable."""

    def __init__(self, detail: str, **kwargs) -> None:
        super().__init__(status=503, title="Service Unavailable", detail=detail, **kwargs)


async def problem_detail_handler(request: Request, exc: ProblemDetail) -> JSONResponse:
    """Convert ProblemDetail exceptions to RFC 7807 JSON responses."""
    body = {
        "type": exc.type_uri,
        "title": exc.title,
        "status": exc.status,
        "detail": exc.detail,
    }
    if exc.instance is not None:
        body["instance"] = exc.instance
    return JSONResponse(
        status_code=exc.status,
        content=body,
        media_type="application/problem+json",
    )

"""FastAPI middleware for language detection."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class I18nMiddleware(BaseHTTPMiddleware):
    """Detect user language from Accept-Language header or ``?lang=`` query param.

    Sets ``request.state.lang`` for use in route handlers.
    Falls back to ``zh-CN`` (Chinese) when no preference is detected.
    """

    SUPPORTED_LOCALES = {"zh-CN", "en"}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # 1. Query parameter ?lang=
        lang = request.query_params.get("lang", "").strip()
        if lang not in self.SUPPORTED_LOCALES:
            lang = ""

        # 2. Accept-Language header
        if not lang:
            accept_lang = request.headers.get("Accept-Language", "")
            if accept_lang.startswith("en"):
                lang = "en"
            elif "zh" in accept_lang:
                lang = "zh-CN"
            else:
                lang = ""

        # 3. Fallback
        if not lang:
            lang = "zh-CN"

        request.state.lang = lang
        response = await call_next(request)
        return response

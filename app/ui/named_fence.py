"""Explicit named UI gate, before body/session work or mounted MCP dispatch."""

from starlette._utils import get_route_path
from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse

from app.core.ui_session import NAMED_COOKIE_READ_ROUTES
from app.ui.named_router import NAMED_UI_PATHS
from app.ui.quick_capture import CAPTURE_PATH

_UI_METHODS = {"/ui/session": {"POST", "GET", "DELETE"}, CAPTURE_PATH: {"POST"}}
_READ_PATHS = {path for _, path in NAMED_COOKIE_READ_ROUTES}


class NamedUIFence:
    def __init__(self, app, *, named):
        self.app, self.named = app, named

    async def __call__(self, scope, receive, send):
        if self.named and scope["type"] == "http":
            path = get_route_path(scope)
            if (path in {"/api/v1/knowledge/spaces", "/api/v1/knowledge/spaces/status"}
                    and scope["method"] != "GET"):
                await JSONResponse({"detail": "Method Not Allowed"}, status_code=405,
                                   headers={"Cache-Control": "no-store", "Allow": "GET"})(scope, receive, send)
                return
            if path == "/ui" or path.startswith("/ui/"):
                methods = _UI_METHODS.get(path, {"GET", "HEAD"})
                known = path in NAMED_UI_PATHS or path in _UI_METHODS
                if not known or scope["method"] not in methods:
                    code = 405 if known else 404
                    await JSONResponse({"detail": "Not Found" if code == 404 else "Method Not Allowed"},
                                       status_code=code, headers={"Cache-Control": "no-store",
                                           **({"Allow": ", ".join(sorted(methods))} if code == 405 else {})})(
                                               scope, receive, send)
                    return
            if path in NAMED_UI_PATHS or path == CAPTURE_PATH or path.rstrip("/") in _READ_PATHS:
                async def no_store(message):
                    if message["type"] == "http.response.start":
                        message = {**message, "headers": list(message.get("headers", []))}
                        MutableHeaders(scope=message)["Cache-Control"] = "no-store"
                    await send(message)
                await self.app(scope, receive, no_store)
                return
        await self.app(scope, receive, send)

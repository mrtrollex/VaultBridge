"""Isolated named shell and explicit nonrenewing session boundary (ADR 0011)."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import StrictBool

from app.api.dependencies import enforce_rate_limit
from app.core.http_security import verify_api_key
from app.core.ui_session import UI_SESSION_COOKIE_NAME, guard_named_ui_request, is_ui_json_request, named_session_access
from app.space_read_transport import strict_json
from app.ui.quick_capture import CAPTURE_PATH, capture_enabled, quick_capture
from app.ui.router import (
    _ASSET_ROOT,
    _UI_ROOT,
    UI_SECURITY_HEADERS,
    UISessionRequest,
    _clear_session_cookie,
    _set_session_cookie,
    redirect_to_dashboard,
)

NAMED_ASSETS = {
    "app.css": "text/css", "vaultbridge-logo.webp": "image/webp",
    "named-app.js": "text/javascript", "named-session.js": "text/javascript",
    "scoped-client.js": "text/javascript", "spaces.js": "text/javascript",
    "browse.js": "text/javascript", "named-search.js": "text/javascript",
    "note-reader.js": "text/javascript", "coverage.js": "text/javascript", "quick-capture.js": "text/javascript",
}
NAMED_UI_PATHS = frozenset({"/ui", "/ui/", "/ui/session"} | {
    "/ui/assets/" + name for name in NAMED_ASSETS
})
router = APIRouter(include_in_schema=False)
HEADERS = {**UI_SECURITY_HEADERS, "Cache-Control": "no-store"}
router.add_api_route(CAPTURE_PATH, quick_capture, methods=["POST"])


class NamedUnlockRequest(UISessionRequest):
    quick_capture: StrictBool = False


@router.api_route("/ui/session", methods=["POST", "GET", "DELETE"])
async def session(request: Request):
    settings = request.app.state.settings
    try:
        enforce_rate_limit(request, settings, request.app.state.rate_limiter)
        guard_named_ui_request(request)
        if request.method == "POST":
            if not is_ui_json_request(request):
                raise HTTPException(415, "invalid_session_request")
            try:
                payload = NamedUnlockRequest.model_validate(strict_json(await request.body()))
                key = payload.api_key.get_secret_value()
                key.encode("utf-8")
            except ValueError:
                raise HTTPException(422, "Invalid session request") from None
            if payload.quick_capture and (not capture_enabled(request) or "origin" not in request.headers):
                raise HTTPException(403, "invalid_ui_request")
            verify_api_key(key, settings, current_only=payload.quick_capture)
            response = JSONResponse({"authenticated": True}, headers=HEADERS)
            _set_session_cookie(response, request, settings, capture=payload.quick_capture)
            return response
        if request.method == "DELETE":
            response = JSONResponse({"authenticated": False}, headers=HEADERS)
            _clear_session_cookie(response, request)
            return response
        if not named_session_access(request.cookies.get(UI_SESSION_COOKIE_NAME), settings):
            raise HTTPException(401, "Authentication required")
        return JSONResponse({"authenticated": True}, headers=HEADERS)
    except HTTPException as exc:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code,
                            headers={**(exc.headers or {}), **HEADERS})


router.add_api_route("/ui", redirect_to_dashboard, methods=["GET", "HEAD"])


@router.api_route("/ui/", methods=["GET", "HEAD"])
def dashboard(request: Request):
    path = _UI_ROOT / "named.html"
    if capture_enabled(request):
        markup = path.read_text(encoding="utf-8").replace('data-quick-capture="off"', 'data-quick-capture="on"')
        return HTMLResponse(markup, headers=HEADERS)
    return FileResponse(path, media_type="text/html", headers=HEADERS)


def _asset(name, media_type):
    def serve():
        return FileResponse(_ASSET_ROOT / name, media_type=media_type, headers=UI_SECURITY_HEADERS)
    return serve


for _name, _media_type in NAMED_ASSETS.items():
    router.add_api_route("/ui/assets/" + _name, _asset(_name, _media_type), methods=["GET", "HEAD"])

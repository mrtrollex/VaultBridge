from __future__ import annotations

import re
from urllib.parse import urlsplit

_JSON_TYPE = re.compile(
    r'application/json(?:\s*;\s*charset=(?:[a-z0-9._-]+|"[a-z0-9._-]+"))?\s*', re.IGNORECASE,
)


def _origin(value):
    parsed = urlsplit(value)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.path or parsed.query or parsed.fragment
            or value != f"{parsed.scheme}://{parsed.netloc}" or parsed.netloc.endswith(":")
            or any(char.isspace() or char == "," for char in value)):
        raise ValueError
    return parsed.scheme, parsed.hostname.lower(), parsed.port or (443 if parsed.scheme == "https" else 80)


def account_origin(settings):
    origin = settings.account_https_origin
    if origin is not None:
        try:
            scheme, host, port = _origin(origin)
            canonical = host if ":" not in host else f"[{host}]"
            if port != 443:
                canonical += f":{port}"
            if scheme == "https" and origin == "https://" + canonical and re.fullmatch(r"[a-z0-9.\[\]:-]+", canonical):
                return origin, canonical
        except ValueError:
            pass
    return None, None


def is_ui_json_request(request):
    types = request.headers.getlist("content-type")
    return len(types) == 1 and _JSON_TYPE.fullmatch(types[0]) is not None

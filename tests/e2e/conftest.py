from __future__ import annotations

import os
import tempfile
from pathlib import Path

from app.core.config import Settings

E2E_API_KEY = "vaultbridge-e2e-only-key"
E2E_EMBEDDING_FINGERPRINT = "embedding-v1:" + ("0" * 64)
COLLECTION_SAFE_ROOT = Path(tempfile.gettempdir()) / "vaultbridge-e2e-unused-collection"
COLLECTION_SAFE_VAULT_PATH = COLLECTION_SAFE_ROOT / "vault"
COLLECTION_SAFE_SEMANTIC_DATA_PATH = COLLECTION_SAFE_ROOT / "semantic-data"


def _sanitize_collection_environment() -> None:
    for name in Settings.ENVIRONMENT_VARIABLES:
        os.environ.pop(name, None)
    os.environ.update(
        {
            "API_KEY": E2E_API_KEY,
            "VAULT_PATH": str(COLLECTION_SAFE_VAULT_PATH),
            "SEMANTIC_DATA_PATH": str(COLLECTION_SAFE_SEMANTIC_DATA_PATH),
            "SEMANTIC_WATCH_ENABLED": "false",
            "RATE_LIMIT_ENABLED": "false",
            "MCP_HTTP_ENABLED": "false",
        }
    )


_sanitize_collection_environment()

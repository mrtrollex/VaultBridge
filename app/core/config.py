from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    SecretStr,
    ValidationInfo,
    field_validator,
    model_validator,
)

from app.core.browser_requests import account_origin
from app.services.knowledge_spaces import KnowledgeSpaceDefinition, SpaceError, _native_path, parse_knowledge_spaces

DEFAULT_SEMANTIC_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class Settings(BaseModel):
    """Validated application settings loaded from the process environment."""

    model_config = ConfigDict(populate_by_name=True, frozen=True, validate_default=True)

    ENVIRONMENT_VARIABLES: ClassVar[tuple[str, ...]] = (
        "API_KEY",
        "API_KEY_PREVIOUS",
        "VAULT_PATH",
        "KNOWLEDGE_SPACES_JSON",
        "STORAGE_IDENTITY_FILE",
        "APP_STATE_PATH",
        "APP_STATE_GUARD_PATH",
        "ACCOUNT_HTTPS_ORIGIN",
        "MAX_NOTE_BYTES",
        "SEMANTIC_DATA_PATH",
        "VAULTBRIDGE_DATA_LAYOUT",
        "SEMANTIC_MODEL",
        "SEMANTIC_CHUNK_CHARS",
        "SEMANTIC_CHUNK_OVERLAP",
        "SEMANTIC_EMBED_BATCH_SIZE",
        "SEMANTIC_ONNX_CPU_MEM_ARENA",
        "SEMANTIC_INDEX_BATCH_SIZE",
        "SEMANTIC_WATCH_ENABLED",
        "SEMANTIC_WATCH_DEBOUNCE_SECONDS",
        "RATE_LIMIT_ENABLED",
        "RATE_LIMIT_REQUESTS",
        "RATE_LIMIT_WINDOW_SECONDS",
        "RATE_LIMIT_MAX_CLIENTS",
        "MCP_HTTP_ENABLED",
        "MCP_WRITE_ENABLED",
        "DASHBOARD_QUICK_CAPTURE_ENABLED",
        "MCP_HTTP_ALLOWED_HOSTS",
        "MCP_HTTP_ALLOWED_ORIGINS",
    )

    api_key: SecretStr = Field(default=SecretStr(""), alias="API_KEY", repr=False)
    previous_api_key: SecretStr = Field(
        default=SecretStr(""),
        alias="API_KEY_PREVIOUS",
        repr=False,
    )
    vault_path: Path = Field(default=Path("/vault"), alias="VAULT_PATH")
    knowledge_spaces_json: str | None = Field(
        default=None,
        alias="KNOWLEDGE_SPACES_JSON",
        repr=False,
        exclude=True,
    )
    _knowledge_space_definitions: tuple[KnowledgeSpaceDefinition, ...] | None = PrivateAttr(default=None)
    _managed: bool = PrivateAttr(default=False)
    _managed_revision: int | None = PrivateAttr(default=None)
    _machine_key_verifier: bytes | None = PrivateAttr(default=None)
    _machine_permissions: dict | None = PrivateAttr(default=None)
    _machine_tools: frozenset[str] | None = PrivateAttr(default=None)
    _automatic_indexing: bool = PrivateAttr(default=True)
    _implicit_layout: bool = PrivateAttr(default=False)
    _split_layout: bool = PrivateAttr(default=False)
    _managed_storage_receipts: dict | None = PrivateAttr(default=None)
    _v160_storage_receipts: dict[Path, dict] | None = PrivateAttr(default=None)
    storage_identity_file: Path | None = Field(default=None, alias="STORAGE_IDENTITY_FILE", repr=False, exclude=True)
    app_state_path: Path | None = Field(default=None, alias="APP_STATE_PATH")
    app_state_guard_path: Path | None = Field(default=None, alias="APP_STATE_GUARD_PATH")
    account_https_origin: str | None = Field(default=None, alias="ACCOUNT_HTTPS_ORIGIN", repr=False)
    max_note_bytes: int = Field(default=1_000_000, alias="MAX_NOTE_BYTES", gt=0)
    semantic_data_path: Path = Field(
        default=Path("/vault/.obsidian-chatgpt-data"),
        alias="SEMANTIC_DATA_PATH",
    )
    semantic_model: str = Field(default=DEFAULT_SEMANTIC_MODEL, alias="SEMANTIC_MODEL")
    semantic_chunk_chars: int = Field(default=600, alias="SEMANTIC_CHUNK_CHARS", ge=250)
    semantic_chunk_overlap: int = Field(default=100, alias="SEMANTIC_CHUNK_OVERLAP", ge=0)
    semantic_embed_batch_size: int = Field(default=4, alias="SEMANTIC_EMBED_BATCH_SIZE", gt=0)
    semantic_onnx_cpu_mem_arena: bool = Field(default=True, alias="SEMANTIC_ONNX_CPU_MEM_ARENA")
    semantic_index_batch_size: int = Field(default=25, alias="SEMANTIC_INDEX_BATCH_SIZE", gt=0)
    semantic_watch_enabled: bool = Field(default=False, alias="SEMANTIC_WATCH_ENABLED")
    semantic_watch_debounce_seconds: float = Field(
        default=1.0,
        alias="SEMANTIC_WATCH_DEBOUNCE_SECONDS",
        gt=0,
        allow_inf_nan=False,
    )
    rate_limit_enabled: bool = Field(default=True, alias="RATE_LIMIT_ENABLED")
    rate_limit_requests: int = Field(default=120, alias="RATE_LIMIT_REQUESTS", gt=0)
    rate_limit_window_seconds: int = Field(default=60, alias="RATE_LIMIT_WINDOW_SECONDS", gt=0)
    rate_limit_max_clients: int = Field(default=1024, alias="RATE_LIMIT_MAX_CLIENTS", gt=0)
    mcp_http_enabled: bool = Field(default=False, alias="MCP_HTTP_ENABLED")
    mcp_write_enabled: bool = Field(default=False, alias="MCP_WRITE_ENABLED")
    dashboard_quick_capture_enabled: bool = Field(default=False, alias="DASHBOARD_QUICK_CAPTURE_ENABLED")
    mcp_http_allowed_hosts: tuple[str, ...] = Field(
        default=("127.0.0.1:*", "localhost:*", "[::1]:*"),
        alias="MCP_HTTP_ALLOWED_HOSTS",
    )
    mcp_http_allowed_origins: tuple[str, ...] = Field(
        default=("http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"),
        alias="MCP_HTTP_ALLOWED_ORIGINS",
    )

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if environ is None else environ
        values = {name: source[name] for name in cls.ENVIRONMENT_VARIABLES if name in source}
        if "VAULTBRIDGE_DATA_LAYOUT" not in values:
            return cls.model_validate(values)

        # Community supplies the data mount. Only its index child is rebuildable.
        vault = _native_path(values.get("VAULT_PATH", ""))
        data = _native_path(values.get("SEMANTIC_DATA_PATH", ""))
        if (
            values.pop("VAULTBRIDGE_DATA_LAYOUT") != "split"
            or "V160_STORAGE_IDENTITY_JSON" in source
            or data == data.parent or vault == vault.parent
            or vault.is_relative_to(data) or data.is_relative_to(vault)
            or values.get("APP_STATE_PATH") != str(data / "state")
            or values.get("APP_STATE_GUARD_PATH") != str(data / "continuity")
            or values.get("STORAGE_IDENTITY_FILE") != str(data / "operator" / "storage.json")
        ):
            raise SpaceError("invalid_configuration")
        values["SEMANTIC_DATA_PATH"] = str(data / "index")
        settings = cls.model_validate(values)
        settings._split_layout = True
        spaces = settings._knowledge_space_definitions
        if account_origin(settings)[0] is None or (spaces is not None and (
            len(spaces) != 1 or spaces[0].root_binding != vault
            or spaces[0].semantic_data_binding != settings.semantic_data_path
        )):
            raise SpaceError("invalid_configuration")
        return settings

    @model_validator(mode="before")
    @classmethod
    def validate_space_configuration_input(cls, values):
        if isinstance(values, Mapping):
            if "KNOWLEDGE_SPACES_JSON" in values and "knowledge_spaces_json" in values:
                raise SpaceError("invalid_configuration")
            raw = values.get("KNOWLEDGE_SPACES_JSON", values.get("knowledge_spaces_json"))
            if raw is not None and type(raw) is not str:
                raise SpaceError("invalid_configuration")
        return values

    @model_validator(mode="after")
    def parse_space_configuration(self) -> Settings:
        if self.knowledge_spaces_json is not None and self._knowledge_space_definitions is None:
            object.__setattr__(self, "_knowledge_space_definitions", parse_knowledge_spaces(self.knowledge_spaces_json))
        return self

    def require_legacy_composition(self) -> None:
        """Fence unsupported named maintenance and legacy raw-owner composition."""
        if self.knowledge_spaces_json is not None:
            raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
        if self._managed and not any(
            item.space_id.value == "default" and item.policy.indexing == "enabled"
            for item in self._knowledge_space_definitions
        ):
            raise SpaceError("indexing_disabled")

    @field_validator("vault_path", "semantic_data_path", mode="before")
    @classmethod
    def validate_path(cls, value: object, info: ValidationInfo) -> Path:
        if value is None or not str(value).strip():
            environment_name = info.field_name.upper()
            raise ValueError(f"{environment_name} must not be empty")
        return Path(str(value).strip()).expanduser()

    @field_validator("vault_path")
    @classmethod
    def resolve_vault_path(cls, value: Path) -> Path:
        return value.absolute()

    @field_validator("semantic_model")
    @classmethod
    def validate_semantic_model(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("SEMANTIC_MODEL must not be empty")
        return value

    @field_validator("mcp_http_allowed_hosts", "mcp_http_allowed_origins", mode="before")
    @classmethod
    def parse_mcp_http_allowlist(cls, value: object) -> object:
        if isinstance(value, str):
            return tuple(item.strip() for item in value.split(",") if item.strip())
        return value

    @model_validator(mode="after")
    def validate_chunk_overlap(self) -> Settings:
        maximum_overlap = self.semantic_chunk_chars // 2
        if self.semantic_chunk_overlap > maximum_overlap:
            raise ValueError(
                "SEMANTIC_CHUNK_OVERLAP must be less than or equal to half of SEMANTIC_CHUNK_CHARS"
            )
        return self

"""Isolated evaluation services with synthetic embedders."""

from app.core.config import Settings
from app.repositories.semantic import SemanticRepository
from app.services.semantic_search import Embedder, SemanticSearchService


def semantic_search_service_from_settings(
    settings: Settings,
    *,
    embedder: Embedder | None = None,
) -> SemanticSearchService:
    data_path = settings.semantic_data_path
    return SemanticSearchService(
        vault_root=settings.vault_path,
        repository=SemanticRepository(data_path / "semantic-index.sqlite3"),
        cache_dir=data_path / "models",
        model_name=settings.semantic_model,
        max_note_bytes=settings.max_note_bytes,
        chunk_chars=settings.semantic_chunk_chars,
        chunk_overlap=settings.semantic_chunk_overlap,
        embed_batch_size=settings.semantic_embed_batch_size,
        onnx_cpu_mem_arena=settings.semantic_onnx_cpu_mem_arena,
        index_batch_size=settings.semantic_index_batch_size,
        embedder=embedder,
    )

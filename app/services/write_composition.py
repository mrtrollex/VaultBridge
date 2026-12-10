"""Private stopped-service CLI profiles using the existing runtime lifecycle."""

from app.services.knowledge_spaces import Capability, ReadScope, SpacePolicyResolver, SpaceRegistry
from app.services.persisted_space_reads import compose_persisted_space_reads
from app.services.space_runtime import compose_space_runtime


def compose_write_profile(settings, operation, scope, *, candidate_limit=None):
    registry = SpaceRegistry.from_settings(settings, verify_storage=True)
    resolver = SpacePolicyResolver(registry)
    if operation == "review":
        read_scope = None if scope is None else ReadScope((scope.space_id,))
        resolver.authorize_read(read_scope, Capability.PROMOTION)
        if candidate_limit is not None:
            resolver.authorize_read(read_scope, Capability.DUPLICATE_CANDIDATES)
        return compose_persisted_space_reads(settings, promotion_review=True, registry=registry)
    resolver.authorize_write(scope, Capability.CAPTURE if operation == "capture" else Capability.PROMOTION,
                             legacy=scope is None)
    profile = "on_demand" if settings.knowledge_spaces_json is None else "reconcile"
    return compose_space_runtime(settings, profile=profile, registry=registry)

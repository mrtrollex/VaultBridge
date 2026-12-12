from app.services.knowledge_spaces import SpaceError, SpaceOwners
from app.services.space_operations import SpaceOperations


def validate_private_operations(operations, *, settings=None, **raw_owners):
    if type(operations) is not SpaceOperations or any(value is not None for value in raw_owners.values()):
        raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
    registry = operations._resolver._registry
    if (registry._storage_checks is None
            and any(type(registry._owners.get(d.space_id)) is not SpaceOwners for d in registry._definitions)):
        raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
    if settings is not None and (settings.knowledge_spaces_json is not None or settings._managed):
        from app.services.space_admission import ScopedOperationAdmission
        configured = {definition.space_id: definition for definition in settings._knowledge_space_definitions}
        if (type(operations._admission) is not ScopedOperationAdmission
                or len(configured) != len(registry._definitions)
                or any(configured.get(definition.space_id) != definition for definition in registry._definitions)
                or any(owner._root_identity is None for owner in registry._owners.values())):
            raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
    elif settings is not None and registry._storage_checks is not None:
        if len(registry._definitions) != 1:
            raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
        definition, = registry._definitions
        if (definition.space_id.value != "default" or definition.root_binding != settings.vault_path.absolute()
                or definition.semantic_data_binding != settings.semantic_data_path.absolute()):
            raise SpaceError("invalid_configuration", reason="named_serving_unsupported")
    return operations

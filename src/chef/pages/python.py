import hashlib
from pathlib import PurePosixPath
from types import ModuleType
from typing import Any, Self

from chef.pages import Environment, Node, Page
from chef.util import FrozenDict


class PythonPage(Page):
    extension: str  # ty: ignore[incompatible-attribute-override]
    module: ModuleType
    module_hash: bytes

    def __init__(self, key: PurePosixPath, module: ModuleType, module_hash: bytes):
        if "_RENDER_" not in module.__dict__ or not callable(module.__dict__["_RENDER_"]):
            raise ValueError("Module must define a callable _RENDER_")

        if "_EXTENSION_" not in module.__dict__ or not isinstance(module.__dict__["_EXTENSION_"], str):
            raise ValueError("Module must define a string _EXTENSION_")
        metadata = FrozenDict(getattr(module, "_METADATA_", {}))
        dependencies = frozenset(getattr(module, "_DEPENDENCIES_", ()))
        super().__init__(key, metadata, dependencies)
        self.module = module
        self.extension: str = module._EXTENSION_
        self.module_hash = module_hash

    def hash(self) -> Node._Hash:
        hasher = super().hash()
        hasher.update(self.module_hash)
        return hasher

    @classmethod
    def load(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], body: str | None
    ) -> tuple[Self, tuple[Node, ...]]:
        dyn_module = ModuleType(f"dyn.{'.'.join(key.parts)}")
        dyn_module.__dict__["_BASIC_ENVIRONMENT_"] = basic_environment
        exec(body or "", dyn_module.__dict__)  # noqa: S102
        extra_nodes = dyn_module.__dict__.get("_EXTRA_NODES_", ())

        hasher = hashlib.sha256(usedforsecurity=False)
        hasher.update(body.encode() if body else b"")
        return cls(key, dyn_module, hasher.digest()), tuple(extra_nodes)

    def render(self, environment: Environment) -> str:
        return self.module._RENDER_(environment)

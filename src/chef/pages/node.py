from __future__ import annotations

import hashlib
import importlib
from abc import ABC, abstractmethod
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any, ClassVar, Self, TypeGuard

from chef.util import FrozenDict

if TYPE_CHECKING:
    from chef.pages.environment import Environment


def canon_path(path: PurePosixPath, *, base: PurePosixPath | None = None) -> tuple[str, ...]:
    if base is None:
        base = PurePosixPath("/")
    assert base.is_absolute(), "Base path must be absolute"
    path = base / path if not path.is_absolute() else path

    parts = path.parts[1:]
    resolved = []
    for part in parts:
        match part:
            case ".":
                continue
            case "..":
                if resolved:
                    resolved.pop()
                else:
                    raise ValueError(f"Cannot go above root in path {path}")
            case _:
                resolved.append(part)
    return tuple(resolved)


class Node:
    """Base class for all page types."""

    type _Hash = hashlib._Hash

    key: PurePosixPath
    metadata: FrozenDict[str, Any]
    dependencies: frozenset[PurePosixPath]

    def __init__(self, key: PurePosixPath, metadata: FrozenDict[str, Any], dependencies: frozenset[PurePosixPath]):
        assert key.is_absolute(), f"Key ({key}) must be an absolute path"
        self.key = PurePosixPath("/", *canon_path(key))
        self.metadata = metadata
        self.dependencies = dependencies

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.metadata!r})"

    def hash(self) -> _Hash:
        hasher = hashlib.sha256(usedforsecurity=False)
        for dep in sorted(self.dependencies):
            hasher.update(str(dep).encode("utf-8"))
        import json

        hasher.update(json.dumps(self.metadata, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        return hasher

    @classmethod
    def load(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], body: str | None
    ) -> tuple[Self, tuple[Node, ...]]:
        """Load the page from the body content and return an instance of the calling subclass."""
        if body is not None:
            raise ValueError("Simple nodes should not have a body")
        return cls(key, metadata, dependencies=frozenset()), ()

    @property
    def can_render(self) -> TypeGuard[Page]:
        """Return True if the page can be rendered to a string, False otherwise."""
        return isinstance(self, Page)

    @staticmethod
    def get_node(name: str) -> type[Node]:
        """
        Dynamically load a node class from the chef.pages package.
        """
        module_name = f"chef.pages.{name}"
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError:
            raise ValueError(f"Node {name} does not exist.")
        if not hasattr(module, "_class"):
            raise ValueError(f"Node {name} does not have a '_class' attribute.")
        return module._class


class StaticFile(Node):
    """Represents a static file."""

    def __init__(self, key: PurePosixPath, hash: Node._Hash):
        super().__init__(key, FrozenDict(), frozenset())
        self._hash = hash

    def hash(self) -> Node._Hash:
        return self._hash


class Page(Node, ABC):
    """Base class specifically for nodes that produce rendered string output."""

    extension: ClassVar[str] = ".html"

    @abstractmethod
    def render(self, environment: Environment) -> str:
        """Render page content to a string; returns the same result after multiple calls"""
        ...


class Skeleton(Node):
    """Represents the statically known information for a Page."""

    node_type: type[Node]
    body: str | None

    def __init__(self, key: PurePosixPath, metadata: FrozenDict[str, Any], node_type: type[Node], body: str | None):
        super().__init__(key, metadata, frozenset())
        self.node_type = node_type
        self.body = body

    def hash(self) -> Node._Hash:
        hasher = hashlib.sha256(usedforsecurity=False)
        if self.body is not None:
            hasher.update(self.body.encode("utf-8"))
        return hasher

    @classmethod
    def load(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], body: str | None
    ) -> tuple[Self, tuple[Node, ...]]:
        raise ValueError("Skeletons must not be loaded.")

    def hydrate(self, basic_environment: Environment) -> tuple[Node, tuple[Node, ...]]:
        """Return a fully realized Node instance based on the static information."""
        return self.node_type.load(basic_environment, self.key, self.metadata, self.body)

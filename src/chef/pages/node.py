from __future__ import annotations

import importlib
from abc import ABC, abstractmethod
from collections.abc import Iterable
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any, ClassVar, Self

from frozendict import frozendict

if TYPE_CHECKING:
    from chef.pages.environment import Environment


def resolve(path: PurePosixPath) -> Iterable[str]:
    parts = path.parts if not path.is_absolute() else path.parts[1:]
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
    return resolved



class Node:
    """Base class for all page types."""

    key: PurePosixPath
    metadata: frozendict[str, Any]
    dependencies: frozenset[PurePosixPath]

    def __init__(self, key: PurePosixPath, metadata: dict[str, Any], dependencies: frozenset[PurePosixPath]):
        self.key = PurePosixPath(*resolve(key))
        self.metadata = frozendict(metadata)
        self.dependencies = dependencies

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.metadata!r})"

    @classmethod
    def load(cls, key: PurePosixPath, metadata: dict[str, Any], body: str | None) -> tuple[Self, tuple[Node, ...]]:
        """Load the page from the body content and return an instance of the calling subclass."""
        assert body is None, "Simple nodes should not have a body"
        return cls(key, metadata, dependencies=frozenset()), ()

    @property
    def can_render(self) -> bool:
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


class Page(Node, ABC):
    """Base class specifically for nodes that produce rendered string output."""

    extension: ClassVar[str] = ".html"

    @abstractmethod
    def render(self, environment: Environment) -> str:
        """Render page content to a string; returns the same result after multiple calls"""
        ...

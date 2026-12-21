from pathlib import PurePosixPath
from typing import Any

from chef.pages.node import Node
from chef.references import Name

__all__ = ["Person", "_class"]


class Person(Node):
    name: Name
    aliases: list[Name]

    def __init__(self, key: PurePosixPath, metadata: dict[str, Any], dependencies: frozenset[PurePosixPath]):
        super().__init__(key, {}, dependencies)
        self.name = Name(**metadata["name"])
        self.aliases = [Name(**alias) for alias in metadata.get("aliases", [])]

    def is_named(self, other: Name) -> bool:
        return any(alias == other for alias in (self.name, *self.aliases))

    def __repr__(self) -> str:
        return f"Person(name={self.name!r}, aliases={self.aliases!r})"


_class = Person

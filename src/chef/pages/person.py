from pathlib import PurePosixPath
from typing import Any

from chef.pages.node import Node
from chef.references import Name
from chef.util import FrozenDict

__all__ = ["Person", "_class"]


class Person(Node):
    name: Name
    aliases: list[Name]

    def __init__(self, key: PurePosixPath, metadata: FrozenDict[str, Any], dependencies: frozenset[PurePosixPath]):
        if "name" not in metadata:
            raise ValueError("Metadata must contain 'name' key")
        if not metadata.keys() <= {"name", "aliases", "@type"}:
            raise ValueError(
                "Metadata must only contain 'name', 'aliases', and '@type' keys. Contained: "
                + ", ".join(metadata.keys())
            )
        if len(dependencies) != 0:
            raise ValueError(
                "Person nodes should not have dependencies. Depends on:" + ", ".join(str(dep) for dep in dependencies)
            )

        super().__init__(key, FrozenDict(), frozenset())
        self.name = Name(**metadata["name"])
        self.aliases = [Name(**alias) for alias in metadata.get("aliases", [])]

    def hash(self) -> Node._Hash:
        hasher = super().hash()
        hasher.update(str(self.name).encode("utf-8"))
        for alias in sorted(self.aliases, key=str):
            hasher.update(str(alias).encode("utf-8"))
        return hasher

    def is_named(self, other: Name) -> bool:
        return any(alias == other for alias in (self.name, *self.aliases))

    def __repr__(self) -> str:
        return f"Person(name={self.name!r}, aliases={self.aliases!r})"


_class = Person

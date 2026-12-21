from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

from bs4 import BeautifulSoup
from bs4.element import Tag

from chef.components import Component, load_components
from chef.pages.environment import Environment
from chef.pages.node import Node, Page
from chef.util import make_soup

__all__ = ["_class"]


class Html(Page):
    def __init__(
        self,
        key: PurePosixPath,
        metadata: dict[str, Any],
        dependencies: frozenset[PurePosixPath],
        soup: BeautifulSoup,
        slots: tuple[tuple[Component, Tag], ...],
    ):
        super().__init__(key, metadata, dependencies)
        self.soup = soup
        self.slots = slots

    @classmethod
    def load(cls, key: PurePosixPath, metadata: dict[str, Any], body: str | None) -> tuple[Html, tuple[Node, ...]]:
        assert body is not None, "HTML node requires a body"
        soup = make_soup(body)
        return cls.load_soup(key, metadata, soup)

    @classmethod
    def load_soup(
        cls, key: PurePosixPath, metadata: dict[str, Any], soup: BeautifulSoup
    ) -> tuple[Html, tuple[Node, ...]]:
        depends_on = metadata.get("depends_on", [])

        slots, nodes_to_add = load_components(soup)

        dependencies = frozenset(
            {*(PurePosixPath(dep) for dep in depends_on), *(dep for c, _ in slots for dep in c.dependencies)}
        )
        return cls(key=key, metadata=metadata, dependencies=dependencies, soup=soup, slots=slots), nodes_to_add

    def render(self, environment: Environment) -> str:
        for component, tag in self.slots:
            tag.replace_with(component.render(environment))
        self.slots = ()
        return str(self.soup)


_class = Html

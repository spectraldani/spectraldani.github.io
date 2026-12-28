import copy
import importlib.resources
from pathlib import PurePosixPath
from typing import Any, Self

from bs4 import BeautifulSoup, Comment

from chef.components import Component, SlotsType, collect_slot_values, load_components
from chef.html import make_soup, path_to_tag
from chef.pages.environment import Environment
from chef.pages.node import Node, Page
from chef.util import FrozenDict

__all__ = ["_class"]


class Html(Page):
    def __init__(
        self,
        key: PurePosixPath,
        metadata: FrozenDict[str, Any],
        dependencies: frozenset[PurePosixPath],
        soup: BeautifulSoup,
        slots: SlotsType,
    ):
        super().__init__(key, metadata, dependencies)
        self.soup = soup
        self.slots = slots

    def hash(self) -> Node._Hash:
        hasher = super().hash()
        hasher.update(str(self.soup).encode("utf-8"))
        return hasher

    @classmethod
    def load(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], body: str | None
    ) -> tuple[Self, tuple[Node, ...]]:
        if body is None:
            raise ValueError("HTML node requires a body")
        soup = make_soup(body)
        return cls.load_soup(basic_environment, key, metadata, soup)

    @classmethod
    def load_soup(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], soup: BeautifulSoup, *, fill_all_slots: bool = True
    ) -> tuple[Self, tuple[Node, ...]]:
        depends_on = metadata.get("depends_on", [])

        if "template" in metadata:
            new_metadata = dict(metadata)
            format_values = new_metadata.pop("values", {})
            slot_values = collect_slot_values(soup)
            soup = Component.process_html_template(
                importlib.resources.read_text("chef.templates", new_metadata.pop("template"), encoding="utf-8"),
                slot_values=slot_values,
                format_values=format_values,
                fill_all_slots=fill_all_slots,
            )
            metadata = FrozenDict(new_metadata)

        slots, nodes_to_add = load_components(basic_environment, soup)

        dependencies = frozenset(
            {*(PurePosixPath(dep) for dep in depends_on), *(dep for c, _ in slots for dep in c.dependencies)}
        )
        return cls(key=key, metadata=metadata, dependencies=dependencies, soup=soup, slots=slots), nodes_to_add

    def render(self, environment: Environment) -> str:
        soup = copy.deepcopy(self.soup)
        for component, tree_path in self.slots:
            tag = path_to_tag(soup, tree_path)
            tag.replace_with(component.render(environment))
        # Remove all comments
        for tag in soup.find_all(string=lambda text: isinstance(text, Comment)):
            tag.extract()
        return str(soup)


_class = Html

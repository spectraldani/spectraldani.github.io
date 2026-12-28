from __future__ import annotations

import importlib
import re
import typing
from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath
from typing import Any, Protocol, Self

from bs4 import BeautifulSoup
from bs4.element import PageElement, Tag

from chef.html import TreePath, make_soup, tag_path
from chef.pages import Environment, Node
from chef.util import PoundTemplate

tag_regex = re.compile(r"dani-(.+)")


type SlotsType = tuple[tuple[Component, TreePath], ...]


class Component(ABC):
    """
    Base class for all components.
    """

    slots: tuple[tuple[Component, TreePath], ...]
    dependencies: frozenset[PurePosixPath]

    def __init__(
        self, slots: tuple[tuple[Component, TreePath], ...] = (), dependencies: frozenset[PurePosixPath] = frozenset()
    ):
        self.slots = slots
        self.dependencies = dependencies

    @abstractmethod
    def render(self, environment: Environment) -> PageElement:
        """
        Render the component to a BeautifulSoup Tag.
        """
        ...

    @classmethod
    def load(cls, basic_environment: Environment, tag: Tag) -> tuple[Self, tuple[Node, ...]]:
        """
        Load the component from the given tag and metadata.
        """
        attrs = typing.cast(dict[str, str | list[str]], tag.attrs)
        children: list[PageElement] = []
        named_slots: dict[str, PageElement | Iterable[PageElement]] = {}
        for child in tag.children:
            if isinstance(child, Tag) and (target := child.attrs.get("slot")):
                assert type(target) is str
                named_slots[target] = child
            else:
                children.append(child)
        if len(children) > 0:
            named_slots[""] = children

        return cls._load(basic_environment, attrs, named_slots)

    @classmethod
    @abstractmethod
    def _load(
        cls, basic_environment: Environment, attrs: dict[str, str | list[str]], named_slots: Mapping[str, PageElement | Iterable[PageElement]]
    ) -> tuple[Self, tuple[Node, ...]]: ...

    @staticmethod
    def get_component(name: str) -> type[Component]:
        """
        Dynamically load a component class from the chef.components package.
        """
        module_name = f"chef.components.{name}"
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError:
            raise ValueError(f"Component {name} does not exist.")
        if not hasattr(module, "_class"):
            raise ValueError(f"Component {name} does not have a '_class' attribute.")
        return module._class

    @staticmethod
    def process_html_template(
        html: str | BeautifulSoup,
        slot_values: Mapping[str, PageElement | Iterable[PageElement]] = {},
        format_values: dict[str, Any] | None = None,
        *,
        fill_all_slots: bool = True,
    ) -> BeautifulSoup:
        if format_values:
            if isinstance(html, BeautifulSoup):
                raise ValueError("Cannot apply format values to a BeautifulSoup object.")
            soup = make_soup(PoundTemplate(html).substitute(format_values))
        else:
            soup = make_soup(html) if isinstance(html, str) else html
        template_slots = {str(slot.attrs.get("name", "")): slot for slot in soup.find_all(name="slot")}
        for name, value in slot_values.items():
            if name in template_slots:
                if isinstance(value, PageElement):
                    value = (value,)
                template_slots[name].replace_with(*value)
        if fill_all_slots:
            for remaining_slot in soup.find_all(name="slot"):
                remaining_slot.replace_with_children()
        return soup


def collect_slot_values(soup: BeautifulSoup) -> dict[str, list[PageElement]]:
    slot_values: dict[str, list[PageElement]] = {}
    for tag in soup.find_all(slot=True):
        slot_key = tag.attrs.pop("slot")
        assert isinstance(slot_key, str)
        slot_values.setdefault(slot_key, [])
        slot_values[slot_key].append(tag)
    return slot_values


def load_components(basic_environment: Environment, soup: BeautifulSoup) -> tuple[SlotsType, tuple[Node, ...]]:
    components: list[tuple[Component, TreePath]] = []
    nodes_to_add_list: list[Node] = []
    for to_load_tag in soup.find_all(name=tag_regex):
        component_class = Component.get_component(tag_regex.match(to_load_tag.name).group(1))  # type: ignore
        component_instance, nodes_to_add = component_class.load(basic_environment, to_load_tag)
        components.append((component_instance, tag_path(to_load_tag)))
        nodes_to_add_list.extend(nodes_to_add)
    return tuple(components), tuple(nodes_to_add_list)

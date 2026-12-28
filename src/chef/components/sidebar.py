from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

from bs4 import BeautifulSoup
from bs4.element import PageElement

from chef.components import Component, load_components
from chef.html import TreePath, path_to_tag
from chef.pages import Environment, Node

__all__ = ["Sidebar", "_class"]

TEMPLATE_STR = """<div id="sidebar">
    <link rel="stylesheet" href="/assets/css/sidebar.css">
    <picture>
        <source srcset="/assets/£{img_name}.webp" type="image/webp">
        <img alt="" id="avatar" src="/assets/£{img_name}.png">
    </picture>
    <h1 class="title">Daniel Augusto</h1>

    <nav>
    <ul>
        <li><a href="/">
            <dani-icon name="back" library="sidebar"></dani-icon>
            Return to front page
        </a></li>
        <slot></slot>
    </ul>
    </nav>
</div>"""


class Sidebar(Component):
    soup: BeautifulSoup

    def __init__(
        self,
        soup: BeautifulSoup,
        slots: tuple[tuple[Component, TreePath], ...] = (),
        dependencies: frozenset[PurePosixPath] = frozenset(),
    ):
        super().__init__(slots, dependencies)
        self.soup = soup

    @classmethod
    def _load(
        cls,
        basic_environment: Environment,
        attrs: dict[str, str | list[str]],
        named_slots: Mapping[str, PageElement | Iterable[PageElement]],
    ) -> tuple[Sidebar, tuple[Node, ...]]:
        img_name = str(attrs.get("img_name", "avatar"))
        if "" in named_slots:
            slot_values = {"": named_slots[""]}
        else:
            slot_values = {}

        soup = cls.process_html_template(TEMPLATE_STR, slot_values=slot_values, format_values={"img_name": img_name})
        slots, nodes_to_add = load_components(basic_environment, soup)
        return cls(soup, slots, frozenset(d for c, _ in slots for d in c.dependencies)), nodes_to_add

    def render(self, environment: Environment) -> PageElement:
        soup = copy.deepcopy(self.soup)
        for component, tree_path in self.slots:
            tag = path_to_tag(soup, tree_path)
            tag.replace_with(component.render(environment))
        return soup


_class = Sidebar

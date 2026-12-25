from __future__ import annotations

from collections.abc import Iterable, Mapping

from bs4.element import PageElement, Tag

from chef.components import Component
from chef.html import make_soup
from chef.pages import Environment, Node

__all__ = ["Icon", "_class"]


class Icon(Component):
    tag: Tag

    def __init__(self, name, library, href=None, title=None, label=None):
        super().__init__()
        soup = make_soup(f"""
        <span class="icon">
            <svg aria-hidden="true" xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" viewBox="0 0 24 24">
                <use xlink:href="/assets/icons/{library}.svg#{name}" width="100"/>
            </svg>
        </span>
        """)
        assert soup.span is not None
        self.tag = soup.span

        if href is not None:
            self.tag.name = "a"
            self.tag["href"] = href
            if title is not None:
                self.tag["title"] = title
            if label is not None:
                self.tag["aria-label"] = label

    @classmethod
    def _load(
        cls, attrs: dict[str, str | list[str]], named_slots: Mapping[str, PageElement | Iterable[PageElement]]
    ) -> tuple[Icon, tuple[Node, ...]]:
        return cls(
            name=attrs["name"],
            library=attrs["library"],
            href=attrs.get("href"),
            title=attrs.get("title"),
            label=attrs.get("label"),
        ), ()

    def render(self, environment: Environment) -> Tag:
        return self.tag


_class = Icon

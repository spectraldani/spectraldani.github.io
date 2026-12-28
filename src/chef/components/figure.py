from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

from bs4.element import PageElement, Tag

from chef.components import Component
from chef.html import make_soup, parse_markdown
from chef.pages import Environment, Node
from chef.pages.html import Html
from chef.util import FrozenDict

__all__ = ["Figure", "_class"]


class Figure(Component):
    tag: Tag
    caption: Html

    def __init__(self, src: str, caption: Html, numbered: bool = False, id: str | None = None):
        super().__init__(dependencies=caption.dependencies)
        soup = make_soup(f"""
        <figure {f'id="figure-{id}"' if id is not None else ""} {'class="numbered"' if numbered else ""}>
            <img src="{src}">
            <figcaption></figcaption>
        </figure>
        """)
        assert soup.figure is not None
        self.tag = soup.figure
        self.caption = caption

    @classmethod
    def _load(
        cls,
        basic_environment: Environment,
        attrs: dict[str, str | list[str]],
        named_slots: Mapping[str, PageElement | Iterable[PageElement]],
    ) -> tuple[Figure, tuple[Node, ...]]:
        src: str | list[str] | None = attrs.get("src")
        caption = attrs.get("caption")
        assert isinstance(src, str), "The 'src' attribute is required."
        assert isinstance(caption, str), "The 'caption' attribute is required."

        fig_id = None
        if "id" in attrs and isinstance(attrs["id"], str):
            fig_id = attrs["id"]

        caption_str = parse_markdown(f"<figcaption>{caption}</figcaption>")
        caption_html, nodes_to_add = Html.load(basic_environment, PurePosixPath("/@caption"), FrozenDict(), caption_str)
        return cls(src=src, caption=caption_html, numbered=attrs.get("numbered") == "true", id=fig_id), nodes_to_add

    def render(self, environment: Environment) -> Tag:
        caption_str = self.caption.render(environment)
        self.tag.figcaption.replace_with(make_soup(caption_str))  # ty: ignore[missing-union-attribute]
        return self.tag


_class = Figure

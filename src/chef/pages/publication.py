from __future__ import annotations

import importlib.resources
from pathlib import PurePosixPath
from typing import Any, cast

import bs4

from chef.components import Component, collect_slot_values
from chef.html import make_soup, parse_markdown
from chef.pages.environment import Environment
from chef.pages.html import Html
from chef.pages.node import Node, Page
from chef.pages.person import Person
from chef.references import BibEntry, description_string, parse_dict, render_icons
from chef.util import FrozenDict

__all__ = ["_class"]

PAGE_TEMPLATE_STR = importlib.resources.read_text("chef.templates", "page.html", encoding="utf-8")
PAPER_TEMPLATE_STR = importlib.resources.read_text("chef.templates", "paper.html", encoding="utf-8")


class Publication(Page):
    entry: BibEntry
    html_body: Html

    def __init__(
        self,
        key: PurePosixPath,
        metadata: FrozenDict[str, Any],
        entry: BibEntry,
        dependencies: frozenset[PurePosixPath],
        html_body: Html,
    ):
        super().__init__(key, metadata=metadata, dependencies=dependencies)
        self.entry = entry
        self.html_body = html_body

    def __repr__(self) -> str:
        return f"Publication({self.entry!r})"

    def hash(self) -> Node._Hash:
        hasher = super().hash()
        hasher.update(str(self.entry).encode("utf-8"))
        if self.metadata["has_body"]:
            hasher.update(self.html_body.hash().digest())
        return hasher

    @classmethod
    def load(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], body: str | None
    ) -> tuple[Publication, tuple[Node, ...]]:
        dependencies = {PurePosixPath("/people")}
        depends_on = metadata.get("depends_on", [])
        dependencies.update(PurePosixPath(dep) for dep in depends_on)

        entry = parse_dict(metadata)
        blog_html = (parse_markdown(body) if body else "").strip()

        paper_body = Component.process_html_template(
            PAPER_TEMPLATE_STR,
            slot_values={"extra_content": make_soup(blog_html)},
            format_values={
                "key": str(key),
                "title": str(entry.title),
                "authors": '<span id="authors">',
                "extra_lang": "en-US",
            },
        )
        slot_values = collect_slot_values(paper_body)

        soup = Component.process_html_template(
            PAGE_TEMPLATE_STR,
            slot_values=slot_values,
            format_values={
                "title": str(entry.title),
                "description": description_string(entry, include_authors=True, include_year=True),
                "og_type": "website",
            },
        )

        html_doc, nodes_to_add = Html.load_soup(basic_environment, key / "inner", FrozenDict(), soup)
        dependencies.update(html_doc.dependencies)

        return cls(
            key=key,
            metadata=FrozenDict({"has_body": bool(blog_html)}),
            entry=entry,
            dependencies=frozenset(dependencies),
            html_body=html_doc,
        ), nodes_to_add

    def render(self, environment: Environment) -> str:
        me = cast(Person, environment[PurePosixPath("people/me")][0])
        if self.metadata["has_body"] or me.is_named(self.entry.author[0]):
            authors_span = cast(bs4.Tag, self.html_body.soup.find("span", id="authors"))
            authors = [f"<b>{author}</b>" if me.is_named(author) else str(author) for author in self.entry.author]

            if len(authors) > 1:
                authors = " and ".join((", ".join(authors[:-1]), authors[-1]))
            else:
                authors = authors[0]
            authors_span.replace_with(make_soup(authors))

            icons_span = cast(bs4.Tag, self.html_body.soup.find("span", class_="links"))
            render_icons(environment, icons_span, self.entry, expanded=True)
            return self.html_body.render(environment)
        else:
            return ""


_class = Publication

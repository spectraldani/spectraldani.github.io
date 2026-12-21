from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath
from typing import cast

import bs4
from bs4.element import PageElement

from chef.components import Component
from chef.components.icon import Icon
from chef.components.paper_thumbnail import PaperThumbnail
from chef.pages import Environment
from chef.pages.node import Node
from chef.pages.person import Person
from chef.pages.publication import Publication
from chef.util import make_soup

__all__ = ["Bibliography", "_class"]


class Bibliography(Component):
    def __init__(self, src: PurePosixPath):
        super().__init__(dependencies=frozenset([src, PurePosixPath("people")]))
        self.src = src

    @classmethod
    def _load(
        cls, attrs: dict[str, str | list[str]], named_slots: Mapping[str, PageElement | Iterable[PageElement]]
    ) -> tuple[Bibliography, tuple[Node, ...]]:
        src = attrs.get("src")
        assert src is not None, "The 'src' attribute is required."
        return cls(src=PurePosixPath(str(src))), ()

    def render(self, environment: Environment) -> PageElement:
        nodes = [node for node in environment[self.src] if isinstance(node, Publication)]
        nodes = sorted(nodes, key=lambda x: x.entry.date, reverse=True)
        output = make_soup("<ul id='publication-list'></ul>")
        assert output.ul

        year = -1
        for node in nodes:
            if node.entry.date.year != year:
                year = node.entry.date.year
                year_title = output.new_tag("h3", attrs={"class": "title"})
                year_title.string = str(year)
                output.ul.append(year_title)
            output.ul.append(render_bibentry(node, environment))

        return output


def render_bibentry(node: Publication, environment: Environment):
    soup = make_soup("""<li class="article">
          <div class="paper-preview-holder">
            <div class="paper-type"></div>
            <div class="paper-preview"></div>
          </div>
          <div class="paper-info">
            <a class="article-title"></a>.<br>
            <span class="authors"></span>.<br>
            <span class="description"></span>
          </div>
          <div class="icons"></div>
        </li>""")
    assert soup.li

    entry = node.entry
    blog_post_url = str(node.key.with_suffix(".html"))
    soup.li.attrs["id"] = node.key.name

    preview_holder = cast(bs4.Tag, soup.find("div", class_="paper-preview"))
    if environment.get(PurePosixPath(f"/pubs/thumbs/{node.key.stem}.svg")):
        preview_holder.append(PaperThumbnail(src=node.key).render(environment))
    else:
        preview_holder.extract()

    # Paper type
    type_holder = cast(bs4.Tag, soup.find("div", class_="paper-type"))
    match entry.type:
        case "workshop":
            type_holder.string = "Workshop"
            css_class = "workshop"
        case "inproceedings" if "workshop" in str(entry.booktitle).lower():
            type_holder.string = "Workshop"
            css_class = "workshop"
        case "inproceedings":
            type_holder.string = "Conference"
            css_class = entry.type
        case "article":
            type_holder.string = "Journal"
            css_class = entry.type
        case "mathesis" | "phdthesis":
            type_holder.string = "Thesis"
            css_class = "thesis"
        case "misc" if entry.arxiv is not None:
            type_holder.string = "ArXiv"
            css_class = "arxiv"
        case _:
            type_holder.string = entry.type.title()
            css_class = entry.type
    type_holder["class"].append(css_class)  # ty: ignore[missing-union-attribute]

    # Authors
    authors_span = cast(bs4.Tag, soup.find("span", class_="authors"))
    me = cast(Person, environment[PurePosixPath("people/me")][0])
    for author in entry.author[:-1]:
        if me.is_named(author):
            authors_span.append(make_soup(f"<b>{author.western()}</b>, "))
        else:
            authors_span.append(f"{author.western()}, ")
    if len(entry.author) > 1:
        authors_span.append(" and ")
    author = entry.author[-1]
    if me.is_named(author):
        authors_span.append(make_soup(f"<b>{author.western()}</b>"))
    else:
        authors_span.append(author.western())

    # Title
    title_tag = cast(bs4.Tag, soup.find("a", class_="article-title"))
    title_tag.string = str(entry.title)
    if node.metadata["has_body"] or me.is_named(entry.author[0]):
        title_tag.attrs["href"] = blog_post_url

    # Icons
    icons_tag = cast(bs4.Tag, soup.find("div", class_="icons"))
    if node.metadata["has_body"]:
        blogpost_a = soup.new_tag("a", attrs={"class": "more", "href": blog_post_url})
        blogpost_a.string = "Blogpost"
        icons_tag.append(blogpost_a)

    if entry.url is not None or entry.doi is not None:
        if entry.url:
            external_url = entry.url
        else:
            assert entry.doi is not None
            external_url = "https://doi.org/" + entry.doi

        if external_url.endswith(".pdf"):
            icon = Icon("download", "publication", external_url, "Download paper", "Download")
        else:
            icon = Icon("external", "publication", external_url, "External location", "Go to external location")
        icons_tag.append(icon.render(environment))

    if entry.arxiv:
        link = "https://arxiv.org/abs/" + entry.arxiv
        icons_tag.append(Icon("arxiv", "publication", link, "arXiv", "Go to paper's arXiv page").render(environment))

    if entry.github:
        link = entry.github
        icons_tag.append(Icon("github", "publication", link, "Code", "Go to paper's GitHub page").render(environment))

    # # Description
    description_span = cast(bs4.Tag, soup.find("span", class_="description"))
    match entry.type:
        case "inproceedings" | "workshop":
            description_string = f"In: {entry.booktitle}"
        case "article":
            description_string = f"In: {entry.journal}"
            match (entry.volume, entry.issue):
                case (volume, issue) if volume and issue:
                    description_string += f" {volume}.{issue}"
                case (volume, None) if volume:
                    description_string += f" {volume}"
                case (None, None):
                    pass
                case _:
                    raise Exception(f"Unexpected combination of volume and issue: {entry.volume!r}, {entry.issue!r}")
        case "mathesis" | "phdthesis":
            if entry.type == "mathesis":
                description_string = "M.Sc. thesis. "
            else:
                description_string = "Ph.D. thesis. "

            supervisors = entry.supervisor
            if len(supervisors) == 1:
                supervisor = supervisors[0]
                description_string += f"Supervised by {supervisor.western()}"
            else:
                description_string += "Jointly supervised by: "
                description_string += ", ".join(supervisor.western() for supervisor in supervisors)

            description_string += ". "
            description_string += str(entry.institution)
        case "misc":
            description_string = ""
        case _:
            raise Exception(f"Unknown entry type: {entry.type}")
    description_span.string = description_string

    return soup


def render_preview(soup: bs4.BeautifulSoup, node: Publication, environment: Environment) -> bs4.Tag | None:
    preview_img_path = PurePosixPath(f"/pubs/thumbs/{node.key.name}.svg")
    if environment.get(preview_img_path):
        preview_tag = soup.new_tag("img", alt="", src=str(preview_img_path))
        preview_tag.attrs["width"] = "5"
        preview_tag.attrs["height"] = "7.071"
    else:
        preview_tag = None
    return preview_tag


_class = Bibliography

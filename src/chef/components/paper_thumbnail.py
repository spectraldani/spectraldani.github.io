from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

from bs4.element import PageElement

from chef.components import Component
from chef.html import make_soup
from chef.pages import Environment, Node

__all__ = ["PaperThumbnail", "_class"]


class PaperThumbnail(Component):
    def __init__(self, src: PurePosixPath):
        super().__init__()
        self.src = src

    @classmethod
    def _load(
        cls, attrs: dict[str, str | list[str]], named_slots: Mapping[str, PageElement | Iterable[PageElement]]
    ) -> tuple[PaperThumbnail, tuple[Node, ...]]:
        src = attrs.get("src")
        assert src is not None, "The 'src' attribute is required."
        return cls(PurePosixPath(str(src))), ()

    def render(self, environment: Environment) -> PageElement:
        soup = make_soup("<div></div>")
        assert soup.div

        preview_img_path = PurePosixPath(f"/pubs/thumbs/{self.src.stem}.svg")
        print(preview_img_path, environment.get(preview_img_path))
        if environment.get(preview_img_path):
            preview_tag = soup.new_tag("img", alt="", src=f"{preview_img_path!s}")
            preview_tag.attrs["width"] = "5"
            preview_tag.attrs["height"] = "7.071"
            soup.div.append(preview_tag)
            soup.div.attrs["class"] = "paper-preview"
            return soup
        else:
            return soup


_class = PaperThumbnail

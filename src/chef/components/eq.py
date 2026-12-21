from __future__ import annotations

import urllib.parse
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import Literal, cast

from bs4.element import PageElement

from chef.components import Component
from chef.pages import Environment
from chef.pages.latex import Latex
from chef.pages.node import Node
from chef.util import make_soup

__all__ = ["Equation", "_class"]


class Equation(Component):
    env: Literal["math", "displaymath"]
    key: PurePosixPath

    def __init__(self, env: Literal["math", "displaymath"], key: PurePosixPath):
        super().__init__(dependencies=frozenset({key}))
        self.env = env
        self.key = key

    @classmethod
    def _load(
        cls, attrs: dict[str, str | list[str]], named_slots: Mapping[str, PageElement | Iterable[PageElement]]
    ) -> tuple[Equation, tuple[Node, ...]]:
        env = attrs["env"]
        if env not in ("math", "displaymath"):
            raise ValueError(f"Unknown environment: {env}")

        body: list[PageElement] = named_slots[""]  # type: ignore

        node = Latex(" ".join(map(str, body)))

        return cls(env, node.key), (node,)

    def render(self, environment: Environment) -> PageElement:
        (runtime,) = environment[PurePosixPath("/@runtime")]
        output_folder: Path = runtime.metadata["output_folder"]

        latex_node = cast(Latex, environment[self.key][0])
        svg = output_folder.joinpath(self.key).with_suffix(".svg").read_bytes()

        soup = make_soup('<img class="math"></img>')
        tag = soup.img
        assert tag is not None

        tag["src"] = f"data:image/svg+xml;utf8,{urllib.parse.quote(svg)}"
        if self.env == "math":
            assert latex_node.depth is not None and latex_node.height is not None
            tag["style"] = f"translate: 0 {latex_node.depth / 12:.2f}em; height: {latex_node.height / 12:.2f}em"
            tag["class"] = "inline"
        else:
            assert latex_node.height is not None
            tag["style"] = f"height: {latex_node.height / 12:.2f}em"
            tag["class"] = "display"
        tag["class"] += " math"

        return soup


_class = Equation

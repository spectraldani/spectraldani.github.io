from __future__ import annotations

import base64
import struct
import urllib.parse
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import Literal

from bs4.element import PageElement

from chef.components import Component
from chef.html import make_soup
from chef.pages import Environment
from chef.pages.latex import Latex
from chef.pages.node import Node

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
        cls, basic_environment: Environment, attrs: dict[str, str | list[str]], named_slots: Mapping[str, PageElement | Iterable[PageElement]]
    ) -> tuple[Equation, tuple[Node, ...]]:
        env = attrs["env"]
        if env not in ("math", "displaymath"):
            raise ValueError(f"Unknown environment: {env}")

        body: list[PageElement] = named_slots[""]  # type: ignore

        node = Latex(" ".join(map(str, body)))

        return cls(env, node.key), (node,)

    def render(self, environment: Environment) -> PageElement:
        (runtime,) = environment[PurePosixPath("/@runtime")]
        output_folder: Path = Path(runtime.metadata["output_folder"])
        svg_with_header = output_folder.joinpath(self.key.relative_to("/")).with_suffix(".svg").read_bytes()

        # Extract the depth and height from the base64-encoded header in the SVG file
        header = base64.b64decode(svg_with_header[5 : 5 + 12])
        depth, height = struct.unpack("<ff", header)

        svg = svg_with_header[5 + 12 + 4 :].decode("utf-8")
        soup = make_soup('<img class="math"></img>')
        tag = soup.img
        assert tag is not None

        tag["src"] = f"data:image/svg+xml;utf8,{urllib.parse.quote(svg)}"
        if self.env == "math":
            assert depth is not None and height is not None
            tag["style"] = f"translate: 0 {depth / 12:.2f}em; height: {height / 12:.2f}em"
            tag["class"] = "inline"
        else:
            assert height is not None
            tag["style"] = f"height: {height / 12:.2f}em"
            tag["class"] = "display"
        tag["class"] += " math"

        return soup


_class = Equation

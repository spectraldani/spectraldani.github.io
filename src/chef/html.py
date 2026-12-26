import importlib.resources
import subprocess

from bs4 import BeautifulSoup, Tag
from bs4.element import PageElement

__all__ = ["TreePath", "make_soup", "parse_markdown"]


def parse_markdown(md: str) -> str:
    with (
        importlib.resources.path("chef.references", "references.bib") as ref_path,
        importlib.resources.path("chef.references", "citation-style.csl") as csl_path,
    ):
        process = subprocess.run(
            [
                "pandoc",
                "--gladtex",
                "--citeproc",
                f"--bibliography={ref_path}",
                f"--csl={csl_path}",
                "-M",
                "link-citations=true",
                "-f",
                "markdown",
                "-t",
                "html",
            ],
            capture_output=True,
            input=md.encode("utf-8"),
            text=False,
            check=False,
        )
    if process.returncode == 0:
        return process.stdout.decode("utf-8")
    else:
        raise Exception(f"pandoc failed: {process.stdout}\n{process.stderr}")


def make_soup(x: str) -> BeautifulSoup:
    soup = BeautifulSoup(x, features="html.parser")
    # Convert equations to <dani-eq> tags
    for tag in soup.find_all(name="eq"):
        tag.name = "dani-eq"
    return soup


type TreePath = tuple[int, ...]


def _index_is[T](list: list[T], obj: T) -> int:
    for i, item in enumerate(list):
        if item is obj:
            return i
    raise ValueError("Object not found in list")


def tag_path(tag: PageElement) -> TreePath:
    path: list[int] = []
    el = tag
    while el.parent is not None:
        path.append(_index_is(el.parent.contents, el))
        el = el.parent
    return tuple(reversed(path))


def path_to_tag(soup: BeautifulSoup, tree_path: TreePath) -> PageElement:
    el: PageElement = soup
    for index in tree_path:
        if not isinstance(el, Tag):
            raise TypeError("Invalid tree path")
        el = el.contents[index]
    return el

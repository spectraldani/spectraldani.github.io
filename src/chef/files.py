import re
import tomllib
from collections import defaultdict
from collections.abc import Iterable, Sequence
from functools import partial
from graphlib import TopologicalSorter
from pathlib import Path, PurePosixPath

import chef.pages.html
from chef.pages import Node, PythonPage
from chef.pages.environment import Environment
from chef.util import FrozenDict

TAG_REGEX = re.compile(r"dani-(.+)")
PAGE_TYPE_ROOT = Path(chef.pages.__file__).parent

__all__ = ["parse_files"]


def find_frontmatter(path: Path) -> tuple[str, str]:
    """
    Find the header content and body.
    """
    match path.suffix:
        case ".html":
            header, footer = "<!-- +++\n", "\n+++ -->\n"
        case ".md":
            header, footer = "+++\n", "\n+++\n"
        case _:
            raise ValueError(f"Unsupported file type: {path.suffix}")

    content = ""
    with open(path, "r", encoding="utf-8") as f:
        first_read = f.read(len(header))
        if first_read != header:
            raise ValueError(f"File {path} does not start with the expected header: {header}")

        for chunk in iter(partial(f.read, 1024), ""):
            content += chunk
            try:
                end_index = content.index(footer)
                body_start = end_index + len(footer)
                body = content[body_start:] + f.read()
                return content[:end_index], body
            except ValueError:
                continue
    raise ValueError(f"File {path} does not contain the expected footer: {footer}")


DEFAULT_TYPES = {".html": chef.pages.html.Html, ".toml": Node, ".py": PythonPage}


def parse_files(root: Path, paths: Sequence[Path], environment: Environment) -> Iterable[PurePosixPath]:
    vertices: list[Node] = []
    graph: dict[PurePosixPath, set[PurePosixPath]] = defaultdict(set)
    for path in paths:
        path = path.resolve().relative_to(root)
        body = None
        if path.suffix == ".ignore":
            continue
        elif path.suffix == ".toml":
            metadata = tomllib.loads((root / path).read_text(encoding="utf-8"))
        elif path.suffix == ".py":
            metadata = {}  # Real metadata will come from the Python file itself when loading
            body = (root / path).read_text(encoding="utf-8")
        else:
            header, body = find_frontmatter(root / path)
            metadata = tomllib.loads(header)

        # Find the appropriate builder
        node_class = None
        if "@type" in metadata:
            node_class = Node.get_node(metadata["@type"])
        else:
            node_class = DEFAULT_TYPES.get(path.suffix)
            if node_class is None:
                raise ValueError(f"Unsupported file type: {path.suffix}")

        try:
            key = "/" / PurePosixPath(path).with_suffix("")
            print("Loading", key)
            main_node, additionals = node_class.load(key, FrozenDict(metadata), body)
        except Exception as e:
            raise ValueError(f"Failed to load component for {path}") from e
        for node in (main_node, *additionals):
            vertices.append(node)
            environment.push(node)

    for node in vertices:
        path = node.key
        graph[path] = set()
        for dep_spec in node.dependencies:
            deps = environment[dep_spec]
            for dep in deps:
                graph[path].add(dep.key)
    topo_order = TopologicalSorter(graph).static_order()
    return topo_order

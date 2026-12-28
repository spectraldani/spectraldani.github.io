import re
import tomllib
from collections import defaultdict
from collections.abc import Iterable, Sequence
from functools import partial
from graphlib import TopologicalSorter
from pathlib import Path, PurePosixPath

import chef.pages.html
from chef.pages import Node, Page, PythonPage
from chef.pages.environment import Environment
from chef.pages.node import Skeleton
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
        path = path.resolve()
        key = "/" / PurePosixPath(path.relative_to(root)).with_suffix("")
        try:
            body = None
            if path.suffix == ".ignore":
                continue
            elif path.suffix == ".toml":
                metadata = tomllib.loads(path.read_text(encoding="utf-8"))
            elif path.suffix == ".py":
                metadata = {}  # Real metadata will come from the Python file itself when loading
                body = (root / path).read_text(encoding="utf-8")
            else:
                header, body = find_frontmatter(path)
                metadata = tomllib.loads(header)

            node_type_key = metadata.pop("@type", None)
            if node_type_key:
                node_type = Node.get_node(node_type_key)
            else:
                node_type = DEFAULT_TYPES.get(path.suffix)
                if node_type is None:
                    raise ValueError(f"Unsupported file type: {path.suffix}")

            print("Initializing", key, end="... ", flush=True)
            if issubclass(node_type, Page):
                environment.push(Skeleton(key, FrozenDict(metadata), node_type, body))
                print("Skeleton")
            else:
                main_node, additionals = node_type.load(environment, key, FrozenDict(metadata), body)
                for node in (main_node, *additionals):
                    vertices.append(node)
                    environment.push(node)
                print("Loaded")
        except Exception as e:
            raise ValueError(f"Failed to parse file {path}") from e

    for path in paths:
        path = path.resolve()
        key = "/" / PurePosixPath(path.relative_to(root)).with_suffix("")
        (node,) = environment[key]  # Retrieve the skeleton for this key
        if isinstance(node, Skeleton):
            try:
                print("Hydrating", key)
                main_node, additionals = node.hydrate(environment)
            except Exception as e:
                raise ValueError(f"Failed to hydrate component for {path}") from e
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

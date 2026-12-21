import warnings
from collections.abc import Iterator, Mapping
from pathlib import PurePosixPath

from chef.pages.node import Node, resolve


class Environment(Mapping[PurePosixPath, tuple[Node, ...]]):
    def __init__(self):
        self._data: dict[str, Node | Environment] = {}

    def __getitem__(self, key: PurePosixPath) -> tuple[Node, ...]:
        path: list[Environment] = [self]
        cursor: Node | Environment = path[0]

        for k in resolve(key):
            if not isinstance(cursor, Environment):
                raise KeyError(f"Path {key} conflicts with existing node")
            next_level = cursor._data.get(k)
            if next_level is None:
                raise KeyError(f"Path {key} does not exist")
            if isinstance(next_level, Node):
                cursor = next_level
            elif isinstance(next_level, Environment):
                path.append(next_level)
                cursor = next_level

        if isinstance(cursor, Node):
            return (cursor,)
        else:
            return tuple(cursor.recurse())

    def push(self, value: Node):
        parts = tuple(resolve(value.key))
        cursor: Environment = self
        for k in parts[:-1]:
            match next_level := cursor._data.get(k):
                case Node():
                    raise KeyError(f"{value.key} conflicts with existing node")
                case Environment():
                    cursor = next_level
                case None:
                    next_level = Environment()
                    cursor._data[k] = next_level
                    cursor = next_level
        final_key = parts[-1]
        if final_key in cursor._data:
            warnings.warn(f"{value.key} already exists, overwriting")
        cursor._data[final_key] = value

    def recurse(self) -> Iterator[Node]:
        to_explore: list[Environment] = [self]
        while to_explore:
            current = to_explore.pop()
            for value in current._data.values():
                if isinstance(value, Node):
                    yield value
                elif isinstance(value, Environment):
                    to_explore.append(value)

    def __iter__(self) -> Iterator[PurePosixPath]:
        to_explore: list[tuple[PurePosixPath, Environment]] = [(PurePosixPath("."), self)]
        while to_explore:
            path, cursor = to_explore.pop()
            for key, value in cursor._data.items():
                if isinstance(value, Node):
                    yield path / key
                elif isinstance(value, Environment):
                    to_explore.append((path / key, value))

    def __len__(self) -> int:
        return sum(1 for _ in self)

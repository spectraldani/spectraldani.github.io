import warnings
from collections.abc import Iterator, Mapping
from pathlib import PurePosixPath

from chef.pages.node import Node, Skeleton, canon_path


class Environment(Mapping[PurePosixPath, tuple[Node, ...]]):
    def __init__(self):
        self._data: dict[str, tuple[Node, bytes] | Environment] = {}

    def __getitem__(self, key: PurePosixPath) -> tuple[Node, ...]:
        return tuple(node for node, _ in self.fetch(key))

    def fetch(self, key: PurePosixPath) -> tuple[tuple[Node, bytes], ...]:
        cursor: Environment | tuple[Node, bytes] = self

        for k in canon_path(key):
            if not isinstance(cursor, Environment):
                raise KeyError(f"Path {key} conflicts with existing node")
            next_level = cursor._data.get(k)
            if next_level is None:
                raise KeyError(f"Path {key} does not exist")
            cursor = next_level

        if isinstance(cursor, tuple):
            return (cursor,)
        return tuple(cursor.recurse())

    def push(self, value: Node):
        parts = tuple(canon_path(value.key))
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
            match cursor._data[final_key]:
                case (Skeleton(), bytes()):
                    pass  # No problem replacing an skeleton
                case (Node(), bytes()):
                    warnings.warn(f"{value.key} already exists, overwriting", stacklevel=2)
                case _:
                    raise KeyError(f"{value.key} conflicts with environment")
        cursor._data[final_key] = (value, value.hash().digest())

    def recurse(self) -> Iterator[tuple[Node, bytes]]:
        to_explore: list[Environment] = [self]
        while to_explore:
            current = to_explore.pop()
            for value in current._data.values():
                if isinstance(value, tuple):
                    yield value[0], value[1]
                elif isinstance(value, Environment):
                    to_explore.append(value)

    def __iter__(self) -> Iterator[PurePosixPath]:
        to_explore: list[tuple[PurePosixPath, Environment]] = [(PurePosixPath("."), self)]
        while to_explore:
            path, cursor = to_explore.pop()
            for key, value in cursor._data.items():
                if isinstance(value, tuple):
                    yield "/" / path / key
                elif isinstance(value, Environment):
                    to_explore.append((path / key, value))

    def __len__(self) -> int:
        return sum(1 for _ in self)

    def dump_hash(self) -> dict[PurePosixPath, bytes]:
        return {node.key: hash_bytes for node, hash_bytes in self.recurse()}

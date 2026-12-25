import base64
import hashlib
import shutil
import tomllib
from collections import defaultdict
from pathlib import Path, PurePosixPath

from chef.files import parse_files
from chef.pages import Node, Page, StaticFile
from chef.pages.environment import Environment
from chef.util import FrozenDict


def parse_last_run(last_run_path: Path) -> dict[PurePosixPath, bytes]:
    if last_run_path.exists():
        raw: dict[str, str] = tomllib.loads(last_run_path.read_text(encoding="utf-8"))
        return {PurePosixPath(k): base64.b64decode(v) if isinstance(v, str) else v for k, v in raw.items()}
    else:
        return {}


if __name__ == "__main__":
    dynamic_folder = Path("./dynamic").resolve()
    static_folder = Path("./static").resolve()
    output_folder = Path("./output").resolve()
    output_folder.mkdir(exist_ok=True)

    # Check for last run
    last_run_path = output_folder / "@last_run.toml"
    last_run = parse_last_run(last_run_path)
    dirty: defaultdict[PurePosixPath, bool] = defaultdict(lambda: False)

    # Copy static files to output folder
    environment = Environment()
    shutil.copytree(static_folder, output_folder, dirs_exist_ok=True)

    for p in static_folder.rglob("**/*"):
        if p.is_file():
            key = PurePosixPath(p.relative_to(static_folder))
            hasher = hashlib.sha256(usedforsecurity=False)
            with p.open("rb") as source_file:
                hasher.update(source_file.read())
            environment.push(StaticFile(key, hasher))
            dirty[key] = last_run.get(key) != hasher.digest()

    # Expose runtime to the environment
    runtime_node = Node(PurePosixPath("/@runtime"), FrozenDict({"output_folder": str(output_folder)}), frozenset())
    environment.push(runtime_node)

    # Process dynamic files
    dyn_files = [dyn_file for dyn_file in dynamic_folder.glob("**/*") if dyn_file.is_file()]
    graph = parse_files(dynamic_folder, dyn_files, environment)

    with last_run_path.open("w", encoding="utf-8") as last_run_log:
        for entry_path in graph:
            key = PurePosixPath(entry_path)
            entry, entry_hash = environment.fetch(key)[0]
            dirty[key] = any(dirty[k] for k in entry.dependencies) or entry_hash != last_run.get(key)
            if isinstance(entry, Page):
                if not dirty[key]:
                    pass
                elif body := entry.render(environment):
                    output_file = (output_folder / entry_path).with_suffix(entry.extension)

                    output_file.parent.mkdir(parents=True, exist_ok=True)
                    output_file.write_text(body, encoding="utf-8")
                    print(f"Rendered {key} to: '{output_file}'")
                    print("*" * 80)

            last_run_log.write(f"'{key}' = '{base64.b64encode(entry_hash).decode('utf-8')}'\n")
            last_run_log.flush()
    print("Processing complete.")

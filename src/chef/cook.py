import base64
import hashlib
import shutil
import tomllib
from collections import defaultdict
from pathlib import Path, PurePosixPath

from chef.files import parse_files
from chef.pages import Node, Page, StaticFile, canon_path
from chef.pages.environment import Environment
from chef.util import FrozenDict


def parse_last_run(last_run_path: Path) -> dict[PurePosixPath, bytes]:
    if last_run_path.exists():
        raw: dict[str, str] = tomllib.loads(last_run_path.read_text(encoding="utf-8"))
        return {PurePosixPath(k): base64.b64decode(v) if isinstance(v, str) else v for k, v in raw.items()}
    else:
        return {}


ALLOWED_INTERLOPERS = {
    PurePosixPath("/.git"),
    PurePosixPath("/.gitignore"),
    PurePosixPath("/CNAME"),
    PurePosixPath("/@last_run.toml"),
}

if __name__ == "__main__":
    dynamic_folder = Path("./dynamic").resolve()
    static_folder = Path("./static").resolve()
    output_folder = Path("./cooked").resolve()
    output_folder.mkdir(exist_ok=True)

    # Check for last run
    last_run_path = output_folder / "@last_run.toml"
    last_run = parse_last_run(last_run_path)
    dirty: defaultdict[tuple[str, ...], bool] = defaultdict(lambda: False)

    # Copy static files to output folder
    environment = Environment()
    shutil.copytree(static_folder, output_folder, dirs_exist_ok=True)

    with last_run_path.open("w", encoding="utf-8") as last_run_log:
        for p in static_folder.rglob("**/*"):
            if p.is_file():
                key = "/" / PurePosixPath(p.relative_to(static_folder))
                hasher = hashlib.sha256(usedforsecurity=False)
                with p.open("rb") as source_file:
                    hasher.update(source_file.read())
                environment.push(StaticFile(key, hasher))
                dirty[canon_path(key)] = last_run.get(key) != hasher.digest()
                last_run_log.write(f"'{key}' = '{base64.b64encode(hasher.digest()).decode('utf-8')}'\n")
        last_run_log.flush()

    # Expose runtime to the environment
    runtime_node = Node(PurePosixPath("/@runtime"), FrozenDict({"output_folder": str(output_folder)}), frozenset())
    environment.push(runtime_node)

    # Process dynamic files
    dyn_files = [dyn_file for dyn_file in dynamic_folder.glob("**/*") if dyn_file.is_file()]
    graph = parse_files(dynamic_folder, dyn_files, environment)

    with last_run_path.open("a", encoding="utf-8") as last_run_log:
        for key in graph:
            entry, entry_hash = environment.fetch(key)[0]
            dirty[canon_path(key)] = any(
                dirty[canon_path(k)] for k in entry.dependencies
            ) or entry_hash != last_run.get(key)
            if isinstance(entry, Page):
                if not dirty[canon_path(key)]:
                    pass
                elif body := entry.render(environment):
                    output_file = (output_folder / key.relative_to("/")).with_suffix(entry.extension)

                    output_file.parent.mkdir(parents=True, exist_ok=True)
                    output_file.write_text(body, encoding="utf-8")
                    print(f"Rendered {key} to: '{output_file}'")
                    print("*" * 80)

            if not isinstance(entry, StaticFile):  # Static files already handled above
                last_run_log.write(f"'{key}' = '{base64.b64encode(entry_hash).decode('utf-8')}'\n")
                last_run_log.flush()
    print("Processing complete.")

    old_keys = last_run.keys() - environment.keys()
    if old_keys:
        print("Stale entries in last run:")
        for key in old_keys:
            output_file = output_folder / key.relative_to("/")
            output_file.unlink(missing_ok=True)
            print(f"Removed stale output file: '{output_file}'")

    output_files = {
        "/" / PurePosixPath(f.relative_to(output_folder)) for f in output_folder.glob("**/*") if f.is_file()
    }
    cooked_files = {
        key.with_suffix(entry.extension) if isinstance(entry, Page) else key for (key, (entry,)) in environment.items()
    }
    interloper_keys = output_files - cooked_files
    for key in interloper_keys:
        if key not in ALLOWED_INTERLOPERS:
            interloper_file = output_folder / key.relative_to("/")
            interloper_file.unlink(missing_ok=True)
            print(f"Removed interloper file: '{interloper_file}'")

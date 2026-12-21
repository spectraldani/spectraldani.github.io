import shutil
from pathlib import Path, PurePosixPath
from pprint import pprint

from chef.files import parse_files
from chef.pages import Node, Page
from chef.pages.environment import Environment

if __name__ == "__main__":
    dynamic_folder = Path("./dynamic").resolve()
    static_folder = Path("./static").resolve()
    output_folder = Path("./output").resolve()
    output_folder.mkdir(exist_ok=True)

    # Copy static files to output folder
    environment = Environment()
    shutil.copytree(static_folder, output_folder, dirs_exist_ok=True)
    for p in static_folder.rglob("**/*"):
        if p.is_file():
            environment.push(Node(PurePosixPath(p.relative_to(static_folder)), {}, frozenset()))

    # Expose runtime to the environment
    environment.push(Node(PurePosixPath("/@runtime"), {"output_folder": output_folder}, frozenset()))

    # Process dynamic files
    dyn_files = [dyn_file for dyn_file in dynamic_folder.glob("**/*") if dyn_file.is_file()]
    graph = parse_files(dynamic_folder, dyn_files, environment)

    print(*sorted(environment), sep="\n")

    print("Processing graph:")
    print("*" * 80)
    for entry_path in graph:
        key = PurePosixPath(entry_path)
        print(key)
        (entry,) = environment[key]
        print(entry)
        if isinstance(entry, Page) and (body := entry.render(environment)):
            output_file = (output_folder / entry_path).with_suffix(entry.extension)

            output_file.parent.mkdir(parents=True, exist_ok=True)
            output_file.write_text(body, encoding="utf-8")
            print("Rendered to:", output_file)
        print("*" * 80)

    print("Processing complete.")

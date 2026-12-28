from __future__ import annotations

import base64
import struct
import subprocess
import tempfile
from hashlib import sha256
from importlib.resources import files
from pathlib import Path, PurePosixPath
from typing import Any, ClassVar

from chef.pages import Environment
from chef.pages.node import Node, Page
from chef.util import FrozenDict, PoundTemplate

__all__ = ["Latex", "_class"]

LATEX_ROOT = PurePosixPath("/@latex")

template_tex = PoundTemplate(files("chef.templates").joinpath("equation.tex").read_text(encoding="utf-8"))


class Latex(Page):
    extension: ClassVar[str] = ".svg"
    body: str

    def __init__(self, body: str):
        key = LATEX_ROOT / sha256(body.encode("utf-8"), usedforsecurity=False).hexdigest()
        super().__init__(key, FrozenDict(), frozenset())
        self.body = body

    def hash(self) -> Page._Hash:
        hasher = super().hash()
        hasher.update(self.body.encode("utf-8"))
        return hasher

    @classmethod
    def load(
        cls, basic_environment: Environment, key: PurePosixPath, metadata: FrozenDict[str, Any], body: str | None
    ) -> tuple[Latex, tuple[Node, ...]]:
        raise RuntimeError("Latex nodes should not be loaded from body content")

    def render(self, environment: Environment) -> str:
        temp_dir = Path(tempfile.mkdtemp())
        try:
            render_dvi([rf"\({self.body.replace('\n', '')}\)"], temp_dir)
            svg, metrics = get_one_svg(0, temp_dir)
            depth = metrics["depth"]
            height = metrics["height"]

            # Embed the depth and height as a base64-encoded comment in the SVG
            header = f"<!-- {base64.b64encode(struct.pack('<ff', depth, height)).decode('utf-8')} -->"
            return header + svg
        finally:
            for file in temp_dir.glob("*"):
                file.unlink(missing_ok=True)
            temp_dir.rmdir()


def optimize_svg(contents: str) -> str:
    try:
        process = subprocess.run(
            ["npx", "svgo", "-i", "-", "-o", "-", "-p", "7", "--multipass", "-q"],
            capture_output=True,
            text=False,
            input=contents.encode("utf-8"),
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise Exception(f"svgo failed: {e.stdout.decode('utf-8')}\n{e.stderr.decode('utf-8')}") from e
    return process.stdout.decode("utf-8")


def render_dvi(latexes: list[str], cwd: Path):
    tex_file = cwd / "input.tex"
    latex = "\n".join(r"\noindent\begin{preview}{%s}\end{preview}" % latex for latex in latexes)  # noqa: UP031
    tex_file.write_text(template_tex.substitute(size="12pt", body=latex), encoding="utf-8")

    # Run pdflatex to generate the DVI file
    try:
        subprocess.run(
            ["latex", "--interaction=nonstopmode", tex_file.absolute()],
            capture_output=True,
            text=True,
            cwd=cwd.absolute(),
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise Exception(f"latex failed: {e.stdout}\n{e.stderr}") from e


def get_one_svg(page: int, cwd: Path) -> tuple[str, dict[str, float]]:
    # Turn into SVG
    try:
        process = subprocess.run(
            [
                "dvisvgm",
                "--stdout",
                "--optimize=all",
                "--exact",
                "--no-fonts",
                "--bbox=preview",
                f"--page={page + 1}",
                (cwd / "input.tex").with_suffix(".dvi").absolute(),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise Exception(f"dvisvgm failed: {e.stderr}") from e
    metrics = {}
    for l in process.stderr.splitlines():
        l = l.strip()
        if l.startswith("width="):
            metrics = dict(x.split("=") for x in l.split(" "))
            metrics = {k: float(v.strip("pt,")) for k, v in metrics.items()}
            metrics["height"] = metrics["depth"] + metrics["height"]
            break
    svg = process.stdout
    # Optimize the SVG output
    svg = optimize_svg(svg)
    return svg, metrics


_class = Latex

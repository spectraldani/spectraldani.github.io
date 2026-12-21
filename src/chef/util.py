import subprocess
from itertools import filterfalse, tee
from pathlib import Path
from string import Template

from bs4 import BeautifulSoup

raw_path = Path("./raw")
cooked_path = Path("./cooked")
download_path = Path("./cache")


class PoundTemplate(Template):
    delimiter = "£"


def get_asset(path):
    if type(path) is str:
        path = Path(path)
    path = path.relative_to("/")
    if (raw_path / path).exists():
        return raw_path / path
    else:
        return cooked_path / path


def partition(pred, iterable):
    """Use a predicate to partition entries into false entries and true entries"""
    t1, t2 = tee(iterable)
    return filterfalse(pred, t1), filter(pred, t2)


def make_soup(x: str) -> BeautifulSoup:
    soup = BeautifulSoup(x, features="html.parser")
    for tag in soup.find_all(name="eq"):
        tag.name = "dani-eq"
    return soup


def parse_markdown(md: str) -> str:
    process = subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "html", "--gladtex"],
        capture_output=True,
        input=md.encode("utf-8"),
        text=False,
        check=False,
    )
    if process.returncode == 0:
        return process.stdout.decode("utf-8")
    else:
        raise Exception(f"pandoc failed: {process.stdout}\n{process.stderr}")


class FrozenDict[TK, TV](dict[TK, TV]):
    def __setitem__(self, key, value):
        raise TypeError("This dictionary is read-only")

    def __delitem__(self, key):
        raise TypeError("This dictionary is read-only")

    def clear(self):
        raise TypeError("This dictionary is read-only")

    def pop(self, key, default=None):
        raise TypeError("This dictionary is read-only")

    def popitem(self):
        raise TypeError("This dictionary is read-only")

    def setdefault(self, key, default=None):
        raise TypeError("This dictionary is read-only")

    def update(self, *args, **kwargs):
        raise TypeError("This dictionary is read-only")

    def __hash__(self):  # type: ignore
        return hash(frozenset(self.items()))

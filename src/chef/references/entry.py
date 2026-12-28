from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, overload

from chef.references.types import IsoDate, LatexStr, Name


@dataclass(frozen=True, slots=True, kw_only=True)
class _BaseEntry:
    title: LatexStr
    author: list[Name]
    date: IsoDate
    url: str | None = None
    doi: str | None = None
    github: str | None = None
    arxiv: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Inproceedings(_BaseEntry):
    type: Literal["inproceedings"] = "inproceedings"
    booktitle: LatexStr
    series: LatexStr | None = None
    publisher: LatexStr | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Misc(_BaseEntry):
    type: Literal["misc"] = "misc"


@dataclass(frozen=True, slots=True, kw_only=True)
class Workshop(_BaseEntry):
    type: Literal["workshop"] = "workshop"
    booktitle: LatexStr
    venue: LatexStr | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Article(_BaseEntry):
    type: Literal["article"] = "article"
    journal: LatexStr
    volume: str | None = None
    issue: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Thesis(_BaseEntry):
    type: Literal["mathesis", "phdthesis"]
    institution: LatexStr
    supervisor: list[Name]


type BibEntry = Inproceedings | Workshop | Article | Thesis | Misc


@overload
def _get_str(mapping: Mapping[str, Any], key: str, *, mandatory: Literal[True]) -> str: ...
@overload
def _get_str(mapping: Mapping[str, Any], key: str, *, mandatory: Literal[False]) -> str | None: ...
def _get_str(mapping, key, *, mandatory):
    value = mapping.get(key)
    if value is None and mandatory:
        raise TypeError(f"Expected {key!r} to be a string")
    if not isinstance(value, str) and value is not None:
        raise TypeError(f"Expected {key!r} to be a string")
    return value


@overload
def _get_latex(mapping: Mapping[str, Any], key: str, *, mandatory: Literal[True]) -> LatexStr: ...
@overload
def _get_latex(mapping: Mapping[str, Any], key: str, *, mandatory: Literal[False]) -> LatexStr | None: ...
def _get_latex(mapping, key, *, mandatory):
    value = mapping.get(key)
    if value is None and mandatory:
        raise TypeError(f"Expected {key!r} to be a string")
    if not isinstance(value, str) and value is not None:
        raise TypeError(f"Expected {key!r} to be a string")
    return LatexStr(value) if value is not None else None


def parse_dict(d: Mapping[str, Any]) -> BibEntry:
    # Shared fields
    title = _get_latex(d, "title", mandatory=True)
    date = IsoDate.parse_date(_get_str(d, "date", mandatory=True))
    url = _get_str(d, "url", mandatory=False)
    doi = _get_str(d, "doi", mandatory=False)
    github = _get_str(d, "github", mandatory=False)
    arxiv = _get_str(d, "arxiv", mandatory=False)

    if "author" not in d or not isinstance(d["author"], list) or not all(isinstance(s, dict) for s in d["author"]):
        raise ValueError("Invalid or missing 'author' field")
    author = [Name(**author) for author in d["author"]]

    match kind := d.get("type"):
        case "inproceedings":
            return Inproceedings(
                title=title,
                author=author,
                date=date,
                url=url,
                doi=doi,
                github=github,
                arxiv=arxiv,
                # Specific fields
                booktitle=_get_latex(d, "booktitle", mandatory=True),
                series=_get_latex(d, "series", mandatory=False),
                publisher=_get_latex(d, "publisher", mandatory=False),
            )

        case "workshop":
            return Workshop(
                title=title,
                author=author,
                date=date,
                url=url,
                doi=doi,
                github=github,
                arxiv=arxiv,
                # Specific fields
                booktitle=_get_latex(d, "booktitle", mandatory=True),
                venue=_get_latex(d, "venue", mandatory=False),
            )

        case "article":
            return Article(
                title=title,
                author=author,
                date=date,
                url=url,
                doi=doi,
                github=github,
                arxiv=arxiv,
                # Specific fields
                journal=_get_latex(d, "journal", mandatory=True),
                volume=_get_str(d, "volume", mandatory=False),
                issue=_get_str(d, "issue", mandatory=False),
            )

        case "mathesis" | "phdthesis":
            if (
                "supervisor" not in d
                or not isinstance(d["supervisor"], list)
                or not all(isinstance(s, dict) for s in d["supervisor"])
            ):
                raise ValueError("Invalid or missing 'supervisor' field")
            supervisor = [Name(**supervisor) for supervisor in d["supervisor"]]
            return Thesis(
                type=kind,
                title=title,
                author=author,
                date=date,
                url=url,
                doi=doi,
                github=github,
                arxiv=arxiv,
                # Specific fields
                institution=_get_latex(d, "institution", mandatory=True),
                supervisor=supervisor,
            )
        case "misc":
            return Misc(title=title, author=author, date=date, url=url, doi=doi, github=github, arxiv=arxiv)
        case _:
            raise ValueError(f"Unknown reference type: {kind!r}")

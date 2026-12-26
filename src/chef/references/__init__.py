import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, Self, overload

_BRACKETS_RE = re.compile(r"\{(.+?)\}")
_DATE_RE = re.compile(r"(?P<year>\d{4})(?:-(?P<month>\d{2})(?:-(?P<day>\d{2}))?)?")


@dataclass(frozen=True, slots=True)
class LatexStr:
    value: str

    def __repr__(self) -> str:
        return f"LatexStr({self.value!r})"

    def __str__(self) -> str:
        return _BRACKETS_RE.sub(r"\1", self.value)


@dataclass(frozen=True, slots=True, repr=False)
class IsoDate:
    year: int
    month: int | None = None
    day: int | None = None

    def __post_init__(self) -> None:
        if self.year is not None and self.month is None and self.day is not None:
            raise ValueError(f"Day specified without month: {self.day}")
        if self.month is not None and not 1 <= self.month <= 12:
            raise ValueError(f"Invalid month: {self.month}")
        if self.day is not None:
            if self.month is None:
                raise ValueError(f"Day specified without month: {self.day}")
            try:
                datetime.date(self.year, self.month, self.day)
            except ValueError as exc:
                raise ValueError(f"Invalid calendar date: {self.year}-{self.month}-{self.day}") from exc

    def __repr__(self) -> str:
        if self.day is not None:
            return f"IsoDate({self.year:04d}, {self.month:02d}, {self.day:02d})"
        if self.month is not None:
            return f"IsoDate({self.year:04d}, {self.month:02d})"
        return f"IsoDate({self.year:04d})"

    def __str__(self) -> str:
        if self.day is not None:
            return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"
        if self.month is not None:
            return f"{self.year:04d}-{self.month:02d}"
        return f"{self.year:04d}"

    def __lt__(self, other: Self) -> bool:
        if not isinstance(other, IsoDate):
            return NotImplemented
        return (self.year, self.month or 13, self.day or 32) < (other.year, other.month or 13, other.day or 32)

    @classmethod
    def parse_date(cls, date_str: str) -> Self:
        match = _DATE_RE.fullmatch(date_str)
        if not match:
            raise ValueError(f"Invalid date format: {date_str!r}")
        year = int(match.group("year"))
        month_str = match.group("month")
        day_str = match.group("day")
        month = int(month_str) if month_str is not None else None
        day = int(day_str) if day_str is not None else None
        return cls(year, month, day)


# prefix,family,suffix,given
@dataclass(frozen=True, slots=True, repr=False, kw_only=True)
class Name:
    family: LatexStr
    given: LatexStr | None = None
    prefix: LatexStr | None = None
    suffix: LatexStr | None = None

    def __str__(self) -> str:
        return (
            " ".join(map(str, filter(None, [self.given, self.prefix, self.family, self.suffix])))
            .strip()
            .replace(" ", "\xa0")
        )

    def western(self) -> str:
        """Return the name in Western order: given, prefix, family, suffix."""
        return " ".join(map(str, filter(None, [self.given, self.prefix, self.family, self.suffix]))).strip()

    def __repr__(self) -> str:
        args = [
            f"{field_name}={value!r}"
            for field_name in ["given", "prefix", "family", "suffix"]
            if (value := getattr(self, field_name)) is not None
        ]
        return f"Name({', '.join(args)})"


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


def description_string(entry: BibEntry, *, include_authors: bool = False, include_year: bool = False) -> str:
    match entry.type:
        case "inproceedings" | "workshop":
            description_string = f"In: {entry.booktitle}"
        case "article":
            description_string = f"In: {entry.journal}"
            match (entry.volume, entry.issue):
                case (volume, issue) if volume and issue:
                    description_string += f" {volume}.{issue}"
                case (volume, None) if volume:
                    description_string += f" {volume}"
                case (None, None):
                    pass
                case _:
                    raise Exception(f"Unexpected combination of volume and issue: {entry.volume!r}, {entry.issue!r}")
        case "mathesis" | "phdthesis":
            if entry.type == "mathesis":
                description_string = "M.Sc. thesis. "
            else:
                description_string = "Ph.D. thesis. "

            supervisors = entry.supervisor
            if len(supervisors) == 1:
                supervisor = supervisors[0]
                description_string += f"Supervised by {supervisor.western()}"
            else:
                description_string += "Jointly supervised by: "
                description_string += ", ".join(supervisor.western() for supervisor in supervisors)

            description_string += ". "
            description_string += str(entry.institution)
        case "misc":
            description_string = ""
        case _:
            raise Exception(f"Unknown entry type: {entry.type}")

    if include_authors:
        match len(entry.author):
            case 1 | 2 | 3:
                authors = ", ".join(author.western() for author in entry.author)
            case _:
                authors = f"{entry.author[0].western()} et al"
        description_string = f"{authors}. {description_string}"

    if include_year:
        description_string = f"{description_string} ({entry.date.year})"
    return description_string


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

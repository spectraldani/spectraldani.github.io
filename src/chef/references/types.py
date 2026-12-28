import datetime
import re
from dataclasses import dataclass
from typing import Self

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

    def to_date(self) -> datetime.date:
        if self.month is None:
            return datetime.date(self.year, 1, 1)
        if self.day is None:
            return datetime.date(self.year, self.month, 1)
        return datetime.date(self.year, self.month, self.day)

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

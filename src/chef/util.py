from itertools import filterfalse, tee
from pathlib import Path
from string import Template

raw_path = Path("./raw")
cooked_path = Path("./cooked")
download_path = Path("./cache")


class PoundTemplate(Template):
    delimiter = "£"


def partition(pred, iterable):
    """Use a predicate to partition entries into false entries and true entries"""
    t1, t2 = tee(iterable)
    return filterfalse(pred, t1), filter(pred, t2)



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

    def __hash__(self):
        return hash(frozenset(self.items()))

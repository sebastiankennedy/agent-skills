from dataclasses import dataclass


@dataclass(frozen=True)
class Exhibit:
    museum: str
    gallery: str
    number: str
    title: str


@dataclass(frozen=True)
class Check:
    museum: str
    number: str
    stage: str
    finished: bool
    station_key: str
    station_label: str
    notes: str


def visible_exhibits(viewer, exhibits):
    return [e for e in exhibits
            if e.museum == viewer.museum and e.gallery in viewer.galleries]


def inspect(viewer, exhibit, checks):
    if not viewer.may_inspect or not visible_exhibits(viewer, [exhibit]):
        raise PermissionError
    return [c for c in checks
            if (c.museum, c.number) == (exhibit.museum, exhibit.number)]


def catalog(viewer, exhibits, checks, columns):
    page = visible_exhibits(viewer, exhibits)[:20]
    return [{"number": e.number, "title": e.title} for e in page]

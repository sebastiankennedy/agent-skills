def within_access(viewer, row):
    return row.site == viewer.site and row.zone in viewer.zones


def available(viewer, rows):
    return [r for r in rows if r.free and within_access(viewer, r)]


def overview(viewer, rows):
    return len(available(viewer, rows))


def render(rows):
    return [f"{r.label} · {r.zone}" for r in rows]


def preview(viewer, rows):
    return []

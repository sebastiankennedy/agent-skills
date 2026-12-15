def outstanding(actor, loans):
    return [loan for loan in loans
            if loan.campus == actor.campus and not loan.returned]


def campus_summary(actor, loans):
    return len(outstanding(actor, loans))


def assigned(actor, room):
    return room.campus == actor.campus and room.key in actor.rooms


CATALOG_EMPTY = "当前为空"

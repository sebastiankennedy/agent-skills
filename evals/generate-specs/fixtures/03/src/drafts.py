EMPTY = "暂无记录"


def remove_one(owned_drafts, key):
    draft = owned_drafts[key]
    if draft.rendering:
        return False
    del owned_drafts[key]
    return True

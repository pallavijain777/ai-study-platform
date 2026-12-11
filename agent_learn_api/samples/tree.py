def node(label, *children):
    """A mind map branch. Plain strings become leaves."""
    return {"label": label, "children": [c if isinstance(c, dict) else {"label": c, "children": []} for c in children]}

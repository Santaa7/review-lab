"""Small study assistant. Delivery uses an in-memory outbox."""
from permissions import can_use


def dispatch(role, tool, notes, outbox):
    if not can_use(role, tool):
        raise PermissionError("Tool unavailable for this role")
    if tool == "summarize":
        return notes.partition(".")[0]
    if tool == "email":
        outbox.append(notes)
        return "queued"
    raise ValueError("Unknown tool")

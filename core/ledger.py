class Ledger:
    """Append-only event list. Events are never edited or removed."""

    def __init__(self):
        self.events = []

    def log(self, actor, event, **data):
        self.events.append({"seq": len(self.events) + 1, "actor": actor, "event": event, **data})
        return self.events[-1]

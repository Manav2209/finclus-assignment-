from core.review import review
from demo.presets import PRESETS
from demo.show import show
from swarm.run import run
from synthetic.generate import generate

if __name__ == "__main__":
    record = run(generate(**PRESETS["refuse"]))
    show("refuse — the system halts for a human", record)
    print("The officer reviews. The system never signs; the officer does.")
    print()
    signed = review(
        record,
        officer="manav.panchal",
        action="approve",
        note="Both documents read. Officer accepts the finding and clears the file.",
        reviewed_at="2026-12-14T10:00:00",
    )
    r = signed["review"]
    print(f"review status : {r['status']}  by {r['approved_by']}")
    print(f"signed_by     : {r['signed_by']}")
    print(f"original hash : {r['original_decision_hash']}")
    print(f"tranche       : released={r['tranche_released']}")
    print()
    print(signed["memo"])

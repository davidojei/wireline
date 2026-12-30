"""Save the replays as files, so the dashboard can be hosted without the Python API.

Run:  python -m api.export_replays
"""

import json
from pathlib import Path

from api.main import replay, replays

OUT = Path("dashboard/public/replay-data")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.json").write_text(json.dumps(replays()))
    for item in replays():
        (OUT / f"{item['id']}.json").write_text(json.dumps(replay(item["id"]), separators=(",", ":")))
        print("saved", item["id"])


if __name__ == "__main__":
    main()

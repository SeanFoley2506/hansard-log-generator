import json
import time
from pathlib import Path
from datetime import date

import requests


MEMBERS_API_URL = (
    "https://members-api.parliament.uk/api/Members/Search"
)

PAGE_SIZE = 20


def fetch_current_members() -> list[dict]:
    members = []
    skip = 0

    while True:
        params = {
            "House": 1,
            "IsCurrentMember": "true",
            "skip": skip,
            "take": PAGE_SIZE
        }

        response = requests.get(
            MEMBERS_API_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()
        items = data["items"]
        total = data["totalResults"]

        if not items:
            if skip < total:
                raise RuntimeError(
                    "Members API returned an incomplete dataset."
                )
            break

        for item in items:
            member = item["value"]

            members.append({
                "id": member["id"],
                "name": member["nameDisplayAs"]
            })

        skip += len(items)

        print(f"Downloaded {skip} of {total} members")

        if skip >= total:
            break

        time.sleep(0.5)

    return members


def main():
    members = fetch_current_members()

    if not members:
        raise ValueError("No members were downloaded.")

    data_path = Path("data/members.json")
    data_path.parent.mkdir(exist_ok=True)

    cache = {
        "updated": date.today().isoformat(),
        "members": members
    }

    data_path.write_text(
        json.dumps(cache, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Saved {len(members)} members to {data_path}")


if __name__ == "__main__":
    main()
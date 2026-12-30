import requests


def main():
    url = "https://members-api.parliament.uk/api/Members/Search"

    params = {
        "Name": "MacNae",
        "House": 1
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    print("Status code:", response.status_code)
    print("Final URL:", response.url)

    response.raise_for_status()

    data = response.json()

    for item in data["items"]:
        member = item["value"]

        print("Display name:", member["nameDisplayAs"])
        print("Full title:", member["nameFullTitle"])
        print("List name:", member["nameListAs"])
        print("Member ID:", member["id"])


if __name__ == "__main__":
    main()
"""Google Custom Search JSON API to SpecStream: change one host, keep the rest."""
import os

import requests

# BASE = "https://www.googleapis.com/customsearch/v1"
BASE = "https://api.specstream.ai/customsearch/v1"


def search(q: str, num: int = 10, start: int = 1) -> list[dict]:
    params = {"key": os.environ["SPECSTREAM_API_KEY"], "q": q, "num": num, "start": start}
    reply = requests.get(BASE, params=params, timeout=30)
    reply.raise_for_status()
    return reply.json().get("items", [])


if __name__ == "__main__":
    for item in search("eu ai act guidance"):
        print(item["title"], item["link"], sep="\n  ")

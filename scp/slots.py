#!/usr/bin/python3

import re
import sys
from typing import Final

from bs4 import BeautifulSoup
from urllib.request import urlopen

DEFAULT_SERIES = 10
SCP_SERIES_REGEX: Final[re.Pattern[str]] = re.compile(r"/scp-[0-9]{3,4}")


def count_slots(url: str) -> tuple[int, int]:
    with urlopen(url) as response:
        data = response.read()

    empty_slots = 0
    total_slots = 0
    scps = set()

    soup = BeautifulSoup(data, "html.parser")
    for link in soup.select(".series a"):
        href = link.get("href")
        if href is None or SCP_SERIES_REGEX.match(href) is None:
            continue

        if href in scps:
            continue

        scps.add(href)
        total_slots += 1
        if link.get("class") == ["newpage"]:
            empty_slots += 1

    return empty_slots, total_slots


def get_series_url(series: str) -> str:
    if series.isdigit():
        number = int(series)
    else:
        match series:
            case "l" | "L" | "lost" | "lost-series":
                return "https://scpwiki.com/lost-scp-series"
            case _:
                message = f"Unknown series: {series}"
                raise ValueError(message)

    match number:
        case 1:
            return "https://scpwiki.com/scp-series"
        case _:
            return f"https://scpwiki.com/scp-series-{number}"


if __name__ == "__main__":
    if len(sys.argv) > 1:
        series = sys.argv[1]
    else:
        series = DEFAULT_SERIES

    url = get_series_url(series)
    print(f"Counting slots in {url}...")
    empty, total = count_slots(url)
    print(f"{empty} / {total} slots empty ({empty / total * 100:.2f}%)")

#!/usr/bin/python3

import argparse
import re
from functools import cache
from typing import Final
from urllib.request import urlopen

from bs4 import BeautifulSoup

DEFAULT_SERIES: Final[list[str]] = ["10", "L"]
SCP_SERIES_REGEX: Final[re.Pattern[str]] = re.compile(r"/scp-l?[0-9]{3,4}")


@cache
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
    argparser = argparse.ArgumentParser("SCP slots")
    argparser.add_argument(
        "series",
        nargs="*",
        help="Which series to generate a report for",
    )
    args = argparser.parse_args()
    series_list = args.series or DEFAULT_SERIES

    for series in series_list:
        url = get_series_url(series)
        print(f"Counting slots in {url}...")
        empty, total = count_slots(url)
        print(f"  {empty} / {total} slots empty ({empty / total * 100:.2f}%)")

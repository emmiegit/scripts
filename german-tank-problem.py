#!/usr/bin/env python

import argparse
from math import log as ln
from collections.abc import Sequence


def print_estimate(label: str, value: float | None) -> None:
    if value is None:
        print(f"{label.ljust(23)} N/A")
    else:
        print(f"{label.ljust(23)} {value:.1f}")


def print_estimates(found_ids: Sequence[int]) -> None:
    m = max(found_ids)
    k = len(found_ids)

    frequentist = m + m / k - 1
    bayesian_median = (m + (m * ln(2)) / (k - 1)) if k > 1 else None
    bayesian_mean = ((m - 1) * (k - 1) / (k - 2)) if k > 2 else None

    print(f"Frequentist prediction: {frequentist}")
    print_estimate("Bayesian median:", bayesian_median)
    print_estimate("Bayesian mean:", bayesian_mean)


if __name__ == "__main__":
    argparser = argparse.ArgumentParser(
        "german-tank-problem",
        description="Estimate the number of items given a limited selection with serial ID numbers",
    )
    argparser.add_argument(
        "ID",
        nargs="+",
        type=int,
        help="A list of the IDs observed",
    )
    args = argparser.parse_args()
    print_estimates(args.ID)


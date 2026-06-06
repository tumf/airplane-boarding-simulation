#!/usr/bin/env python3
"""Simple airplane boarding strategy simulator.

This model compares common boarding strategies for a single-aisle aircraft.
It is intentionally small and transparent rather than physically perfect.
"""

from __future__ import annotations

import argparse
import random
import statistics
from collections.abc import Callable
from dataclasses import dataclass


ROWS = 30
SEATS = ("A", "B", "C", "D", "E", "F")
WINDOW = {"A", "F"}
MIDDLE = {"B", "E"}
AISLE = {"C", "D"}

# Seconds.
WALK_TIME_PER_ROW = 1.2
ENTRY_GAP = 1.0
BASE_STOW_TIME = 6.0
STOW_TIME_SD = 2.0
NO_BAG_PROBABILITY = 0.15
HEAVY_BAG_PROBABILITY = 0.20
SEAT_INTERFERENCE_DELAY = 4.0

Passenger = tuple[int, str]
Strategy = Callable[[random.Random], list[Passenger]]


@dataclass(frozen=True)
class Summary:
    name: str
    mean: float
    stdev: float
    p10: float
    p90: float
    relative_to_realistic_groups: float


PASSENGERS: list[Passenger] = [(row, seat) for row in range(1, ROWS + 1) for seat in SEATS]


def blockers_for(seat: str) -> tuple[str, ...]:
    """Return seats that need to move if this passenger sits after them."""
    if seat == "A":
        return ("B", "C")
    if seat == "B":
        return ("C",)
    if seat == "F":
        return ("E", "D")
    if seat == "E":
        return ("D",)
    return ()


def random_order(rng: random.Random) -> list[Passenger]:
    passengers = PASSENGERS[:]
    rng.shuffle(passengers)
    return passengers


def strict_back_to_front_by_row(rng: random.Random) -> list[Passenger]:
    order: list[Passenger] = []
    for row in range(ROWS, 0, -1):
        group = [(row, seat) for seat in SEATS]
        rng.shuffle(group)
        order.extend(group)
    return order


def window_middle_aisle(rng: random.Random) -> list[Passenger]:
    order: list[Passenger] = []
    for seat_group in (WINDOW, MIDDLE, AISLE):
        group = [p for p in PASSENGERS if p[1] in seat_group]
        rng.shuffle(group)
        order.extend(group)
    return order


def rear_middle_front_groups(rng: random.Random) -> list[Passenger]:
    """Airline-like groups: rear block, middle block, then front block.

    Passengers are random inside each block, matching gate-side reality better
    than strict row-by-row boarding.
    """
    zones = (range(20, 31), range(10, 20), range(1, 10))
    order: list[Passenger] = []
    for zone in zones:
        group = [(row, seat) for row in zone for seat in SEATS]
        rng.shuffle(group)
        order.extend(group)
    return order


def rear_middle_front_with_wma_inside(rng: random.Random) -> list[Passenger]:
    """Rear/middle/front groups, with window-middle-aisle inside each group."""
    zones = (range(20, 31), range(10, 20), range(1, 10))
    order: list[Passenger] = []
    for zone in zones:
        for seat_group in (WINDOW, MIDDLE, AISLE):
            group = [(row, seat) for row in zone for seat in SEATS if seat in seat_group]
            rng.shuffle(group)
            order.extend(group)
    return order


def stow_time(rng: random.Random) -> float:
    seconds = max(1.0, rng.gauss(BASE_STOW_TIME, STOW_TIME_SD))
    bag_roll = rng.random()
    if bag_roll < NO_BAG_PROBABILITY:
        return seconds * 0.25
    if bag_roll > 1 - HEAVY_BAG_PROBABILITY:
        return seconds * 1.8
    return seconds


def simulate(order: list[Passenger], rng: random.Random) -> float:
    """Return total boarding time in minutes."""
    aisle_available_at = [0.0] * (ROWS + 2)
    seated: dict[Passenger, float] = {}
    complete_at = 0.0
    next_entry_at = 0.0

    for row, seat in order:
        current_time = next_entry_at
        next_entry_at += ENTRY_GAP

        for aisle_cell in range(1, row + 1):
            current_time = max(current_time, aisle_available_at[aisle_cell])
            current_time += WALK_TIME_PER_ROW
            aisle_available_at[aisle_cell] = current_time

        blockers = sum(1 for blocker in blockers_for(seat) if (row, blocker) in seated)
        current_time += stow_time(rng) + blockers * SEAT_INTERFERENCE_DELAY

        aisle_available_at[row] = current_time
        seated[(row, seat)] = current_time
        complete_at = max(complete_at, current_time)

    return complete_at / 60.0


def percentile(values: list[float], p: float) -> float:
    sorted_values = sorted(values)
    index = round((len(sorted_values) - 1) * p)
    return sorted_values[index]


def run_strategy(name: str, strategy: Strategy, runs: int, seed: int) -> list[float]:
    results: list[float] = []
    for i in range(runs):
        order_rng = random.Random(seed + i)
        sim_rng = random.Random(seed + 100_000 + i)
        results.append(simulate(strategy(order_rng), sim_rng))
    return results


def summarize(results: dict[str, list[float]]) -> list[Summary]:
    baseline = statistics.mean(results["rear-middle-front groups"])
    summaries = []
    for name, values in results.items():
        mean = statistics.mean(values)
        summaries.append(
            Summary(
                name=name,
                mean=mean,
                stdev=statistics.stdev(values),
                p10=percentile(values, 0.10),
                p90=percentile(values, 0.90),
                relative_to_realistic_groups=mean / baseline,
            )
        )
    return sorted(summaries, key=lambda s: s.mean)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare airplane boarding strategies.")
    parser.add_argument("--runs", type=int, default=1000, help="Monte Carlo runs per strategy")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    strategies: dict[str, Strategy] = {
        "random": random_order,
        "strict back-to-front by row": strict_back_to_front_by_row,
        "window-middle-aisle": window_middle_aisle,
        "rear-middle-front groups": rear_middle_front_groups,
        "rear-middle-front + WMA inside groups": rear_middle_front_with_wma_inside,
    }

    results = {
        name: run_strategy(name, strategy, runs=args.runs, seed=args.seed)
        for name, strategy in strategies.items()
    }

    print(
        "Assumptions: 30 rows x 6 seats, single aisle, "
        "rear=rows 20-30 / middle=10-19 / front=1-9, "
        f"{args.runs} Monte Carlo runs."
    )
    print()
    for summary in summarize(results):
        print(
            f"{summary.name}: "
            f"mean={summary.mean:.1f} min, "
            f"stdev={summary.stdev:.1f}, "
            f"p10-p90={summary.p10:.1f}-{summary.p90:.1f} min, "
            f"relative={summary.relative_to_realistic_groups:.2f}x"
        )


if __name__ == "__main__":
    main()

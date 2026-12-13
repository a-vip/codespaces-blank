"""Generate deterministic, fictional independent observations for local demonstrations."""

from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path


def generate(path: Path) -> None:
    rng = random.Random(2026)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["observation_id", "year", "digital_access", "ai_adoption", "productivity_index"]
        )
        for observation_number in range(1, 601):
            year = rng.randint(2015, 2022)
            digital_access = rng.uniform(18, 88)
            adoption_probability = 1 / (
                1 + math.exp(-((digital_access - 55) / 13 + (year - 2015) * 0.025))
            )
            adopted = int(rng.random() < adoption_probability)
            productivity = (
                24 + 0.28 * digital_access + 0.35 * (year - 2015) + 4.5 * adopted + rng.gauss(0, 5)
            )
            writer.writerow(
                [
                    f"SIM{observation_number:04d}",
                    year,
                    f"{digital_access:.3f}",
                    adopted,
                    f"{productivity:.3f}",
                ]
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/demo_cross_section.csv"))
    generate(parser.parse_args().output)


if __name__ == "__main__":
    main()

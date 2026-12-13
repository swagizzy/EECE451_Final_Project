
import csv
import random
import time
from statistics import mean
from pathlib import Path

from petrick import Petrick


# ---------- Benchmark settings ----------

RANDOM_SEED = 451
CASES_PER_VARIABLE = 30
REPEATS = 5

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "benchmark_results.csv"
)


# ---------- Generate random inputs ----------

def generate_benchmark_cases():

    rng = random.Random(RANDOM_SEED)
    cases = {}

    for n in range(2, 11):

        total = 2 ** n
        cases[n] = []

        for _ in range(CASES_PER_VARIABLE):

            num_minterms = rng.randint(
                n, min(2 * n, total - 1)
            )

            num_dont_cares = rng.randint(
                0, min(n, total - 1 - num_minterms)
            )

            terms = rng.sample(
                range(total),
                num_minterms + num_dont_cares
            )

            minterms = sorted(terms[:num_minterms])

            dont_cares = sorted(terms[num_minterms:])

            cases[n].append((minterms, dont_cares))

    return cases


# ---------- Measure computing time ----------

def benchmark():

    cases = generate_benchmark_cases()
    results = []

    print(
        f"{'Vars':>5} {'Runs':>6} "
        f"{'Avg (ms)':>12} "
        f"{'Min (ms)':>12} "
        f"{'Max (ms)':>12}"
    )

    for n, inputs in cases.items():

        times = []

        # Warm-up execution (not measured)
        minterms, dont_cares = inputs[0]

        Petrick(n, minterms, dont_cares).solve()

        for minterms, dont_cares in inputs:

            for _ in range(REPEATS):

                start = time.perf_counter_ns()

                solver = Petrick(
                    n, minterms, dont_cares
                )

                solver.solve()

                elapsed = time.perf_counter_ns() - start

                times.append(elapsed / 1_000_000)

        row = {
            "variables": n,
            "cases": len(inputs),
            "repeats": REPEATS,
            "measurements": len(times),
            "average_ms": mean(times),
            "minimum_ms": min(times),
            "maximum_ms": max(times)
        }

        results.append(row)

        print(
            f"{n:>5} "
            f"{len(times):>6} "
            f"{mean(times):>12.6f} "
            f"{min(times):>12.6f} "
            f"{max(times):>12.6f}",
            flush=True
        )

    # Save results to CSV
    with OUTPUT_FILE.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file, fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    benchmark()


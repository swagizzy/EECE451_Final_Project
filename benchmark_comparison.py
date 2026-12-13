
import csv
import time
import tracemalloc

from pathlib import Path
from statistics import mean

from petrick import Petrick
from optimized import Optimized
from benchmark import generate_benchmark_cases, REPEATS


OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "comparison_results.csv"
)


# ---------- Measure one algorithm ----------

def measure(solver_class, n, minterms, dont_cares):

    times = []

    # Runtime measurement
    for _ in range(REPEATS):

        start = time.perf_counter_ns()

        solver = solver_class(n, minterms, dont_cares)
        result = solver.solve()

        elapsed = time.perf_counter_ns() - start

        times.append(elapsed / 1_000_000)

    # Separate memory measurement
    tracemalloc.start()

    try:

        memory_solver = solver_class(
            n, minterms, dont_cares
        )

        memory_result = memory_solver.solve()

        _, peak = tracemalloc.get_traced_memory()

    finally:

        tracemalloc.stop()

    if result != memory_result:
        raise AssertionError("Inconsistent solver results")

    return (
        mean(times),
        peak / 1024,
        result,
        getattr(solver, "nodes_visited", 0),
        getattr(solver, "branches_pruned", 0)
    )


# ---------- Compare both algorithms ----------

def compare(workload, n, cases):

    p_times, o_times = [], []
    p_memory, o_memory = [], []

    nodes, pruned = [], []

    # Warm-up executions
    for cls in (Petrick, Optimized):
        cls(n, *cases[0]).solve()

    for i, (minterms, dont_cares) in enumerate(cases):

        # Alternate execution order
        if i % 2 == 0:

            p = measure(
                Petrick, n, minterms, dont_cares
            )

            o = measure(
                Optimized, n, minterms, dont_cares
            )

        else:

            o = measure(
                Optimized, n, minterms, dont_cares
            )

            p = measure(
                Petrick, n, minterms, dont_cares
            )

        # Verify identical solutions
        if p[2] != o[2]:

            raise AssertionError(
                f"Solution mismatch: "
                f"{n}, {minterms}, {dont_cares}"
            )

        p_times.append(p[0])
        o_times.append(o[0])

        p_memory.append(p[1])
        o_memory.append(o[1])

        nodes.append(o[3])
        pruned.append(o[4])

    p_ms = mean(p_times)
    o_ms = mean(o_times)

    p_kib = mean(p_memory)
    o_kib = mean(o_memory)

    return {
        "workload": workload,
        "variables": n,
        "cases": len(cases),
        "measurements_per_solver": len(cases) * REPEATS,

        "petrick_ms": p_ms,
        "optimized_ms": o_ms,

        "petrick_peak_kib": p_kib,
        "optimized_peak_kib": o_kib,

        "speedup": p_ms / o_ms,
        "memory_saved_pct": 100 * (1 - o_kib / p_kib),

        "avg_nodes_visited": mean(nodes),
        "avg_branches_pruned": mean(pruned),

        "matched": len(cases)
    }


# ---------- Benchmark workloads ----------

def main():

    workloads = [
        ("Random", n, cases)
        for n, cases in generate_benchmark_cases().items()
    ]

    # Dense function that crashed the reference solver
    dense = [
        0, 1, 2, 3, 4, 6, 7, 8, 9,
        12, 14, 15, 17, 18, 19, 21, 22,
        24, 25, 26, 27, 28, 29, 30, 31
    ]

    workloads.append(
        ("Dense", 5, [(dense, [20])])
    )

    # Structured stress test with repeated cyclic functions
    stress = [
        8 * g + m
        for g in [0, 3, 5, 6]
        for m in [0, 1, 2, 5, 6, 7]
    ]

    workloads.append(
        ("Stress", 6, [(stress, [])])
    )

    results = []

    print(
        f"{'Workload':<9} {'Vars':>4} "
        f"{'P ms':>10} {'O ms':>10} "
        f"{'P KiB':>10} {'O KiB':>10} "
        f"{'Speedup':>9} {'Saved %':>9}"
    )

    for name, n, cases in workloads:

        row = compare(name, n, cases)

        results.append(row)

        print(
            f"{name:<9} {n:>4} "
            f"{row['petrick_ms']:>10.5f} "
            f"{row['optimized_ms']:>10.5f} "
            f"{row['petrick_peak_kib']:>10.2f} "
            f"{row['optimized_peak_kib']:>10.2f} "
            f"{row['speedup']:>9.2f} "
            f"{row['memory_saved_pct']:>9.2f}",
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

    print(
        f"\nAll {sum(r['matched'] for r in results)} "
        "cases matched."
    )

    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

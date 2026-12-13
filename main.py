import time

from petrick import Petrick
from optimized import Optimized


# ---------- Process user input ----------

def parse_terms(user_input):

    return [
        int(term)
        for term in user_input.replace(",", " ").split()
    ]


# ---------- Convert to Boolean expression ----------

def implicant_to_expression(implicant):

    literals = []

    for i, bit in enumerate(implicant):

        if i < 26:
            variable = chr(ord("A") + i)
        else:
            variable = f"X{i + 1}"

        if bit == "0":
            literals.append(variable + "'")

        elif bit == "1":
            literals.append(variable)

    if not literals:
        return "1"

    separator = "*" if len(implicant) > 26 else ""

    return separator.join(literals)


def to_expression(implicants):

    if not implicants:
        return "0"

    if any(all(bit == "-" for bit in p)
           for p in implicants):
        return "1"

    return " + ".join(
        implicant_to_expression(p)
        for p in implicants
    )


# ---------- Run an algorithm ----------

def run_solver(solver_class, n, minterms, dont_cares):

    start = time.perf_counter_ns()

    solver = solver_class(n, minterms, dont_cares)

    selected = solver.solve()

    elapsed = (
        time.perf_counter_ns() - start
    ) / 1_000_000

    return {
        "implicants": selected,
        "expression": to_expression(selected),
        "cost": solver.total_cost(selected),
        "terms": len(selected),
        "literals": sum(
            solver.literal_count(p)
            for p in selected
        ),
        "runtime_ms": elapsed,
        "nodes": getattr(solver, "nodes_visited", None),
        "pruned": getattr(solver, "branches_pruned", None)
    }


# ---------- Display results ----------

def display_results(name, result):

    print(f"\n--- {name} Results ---")

    print("Selected implicants:",
          result["implicants"])

    print("Minimized expression: F =",
          result["expression"])

    print("Transistor cost:",
          result["cost"])

    print("Number of product terms:",
          result["terms"])

    print("Number of literals:",
          result["literals"])

    print(f"Computing time: "
          f"{result['runtime_ms']:.6f} ms")

    if result["nodes"] is not None:

        print("Nodes visited:",
              result["nodes"])

        print("Branches pruned:",
              result["pruned"])


# ---------- Compare algorithms ----------

def display_comparison(petrick, optimized):

    print("\n--- Algorithm Comparison ---")

    print(
        f"{'Metric':<23}"
        f"{'Petrick':>15}"
        f"{'Branch & Bound':>18}"
    )

    print("-" * 56)

    metrics = [
        ("Transistor cost", "cost"),
        ("Product terms", "terms"),
        ("Literals", "literals")
    ]

    for label, key in metrics:

        print(
            f"{label:<23}"
            f"{petrick[key]:>15}"
            f"{optimized[key]:>18}"
        )

    print(
        f"{'Runtime (ms)':<23}"
        f"{petrick['runtime_ms']:>15.6f}"
        f"{optimized['runtime_ms']:>18.6f}"
    )

    match = (
        petrick["implicants"]
        == optimized["implicants"]
    )

    print("\nSolutions match:",
          "Yes" if match else "No")

    if optimized["runtime_ms"] > 0:

        speedup = (
            petrick["runtime_ms"]
            / optimized["runtime_ms"]
        )

        print(f"Runtime speedup: {speedup:.2f}x")


# ---------- Main user interface ----------

def main():

    print("=" * 50)
    print("       Logic Optimization EDA Tool")
    print("       QM + QM+ + Petrick + Branch and Bound")
    print("=" * 50)

    while True:

        print("\nSelect an algorithm:")
        print("1. Petrick's Algorithm")
        print("2. Branch and Bound")
        print("3. Compare Both Algorithms")
        print("4. Exit")

        choice = input("\nEnter choice: ").strip()

        if choice == "4":

            print("Exiting EDA tool.")
            break

        if choice not in ("1", "2", "3"):

            print("Invalid choice. Try again.")
            continue

        try:

            n = int(input("Number of variables: "))

            minterms = parse_terms(
                input("Minterms: ")
            )

            dont_cares = parse_terms(
                input("Don't cares (Enter for none): ")
            )

            if choice == "1":

                result = run_solver(
                    Petrick, n, minterms, dont_cares
                )

                display_results("Petrick", result)

            elif choice == "2":

                result = run_solver(
                    Optimized, n, minterms, dont_cares
                )

                display_results(
                    "Branch and Bound", result
                )

            else:

                p = run_solver(
                    Petrick, n, minterms, dont_cares
                )

                o = run_solver(
                    Optimized, n, minterms, dont_cares
                )

                display_results("Petrick", p)

                display_results("Branch and Bound", o)

                display_comparison(p, o)

        except ValueError as error:

            print("Invalid input:", error)


if __name__ == "__main__":
    main()

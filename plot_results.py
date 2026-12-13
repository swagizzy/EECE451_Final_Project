
import csv
import matplotlib.pyplot as plt
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent

INPUT_FILE = PROJECT_DIR / "benchmark_results.csv"
OUTPUT_FILE = PROJECT_DIR / "benchmark_runtime.png"


def plot_results():

    variables = []
    averages = []
    minimums = []
    maximums = []

    # Read benchmark results
    with INPUT_FILE.open("r", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for row in reader:

            variables.append(int(row["variables"]))
            averages.append(float(row["average_ms"]))
            minimums.append(float(row["minimum_ms"]))
            maximums.append(float(row["maximum_ms"]))

    # Create graph
    plt.figure(figsize=(10, 6))

    plt.plot(
        variables,
        averages,
        marker="o",
        linewidth=2.5,
        color="#8B5CF6",
        label="Average runtime"
    )

    plt.fill_between(
        variables,
        minimums,
        maximums,
        color="#F9A8D4",
        alpha=0.30,
        label="Min-max runtime range"
    )

    # Label each average value
    for x, y in zip(variables, averages):

        plt.annotate(
            f"{y:.3f}",
            (x, y),
            textcoords="offset points",
            xytext=(0, 10),
            ha="center",
            fontsize=9
        )

    plt.title(
        "QM + QM+ + Petrick Runtime Analysis",
        fontsize=16,
        fontweight="bold"
    )

    plt.xlabel("Number of Variables")
    plt.ylabel("Computing Time (ms)")

    plt.xticks(variables)
    plt.ylim(bottom=0)
    plt.grid(alpha=0.2)
    plt.legend()

    plt.tight_layout()

    # Save high-resolution graph
    plt.savefig(OUTPUT_FILE, dpi=300)

    print(f"Graph saved to: {OUTPUT_FILE}")

    plt.show()


if __name__ == "__main__":
    plot_results()
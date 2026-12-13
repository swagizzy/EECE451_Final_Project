
# EECE451_Final_Project

Python-based EDA tool for Boolean logic optimization using
Quine-McCluskey (QM), QM+, Petrick's algorithm, and an advanced
branch-and-bound algorithm.

## Requirements
- Python
- Node.js
- Git
- Matplotlib

Install Matplotlib:
    
    py -m pip install matplotlib

## Project Files

| File | Description |
| --- | --- |
| qm.py | Quine-McCluskey algorithm |
| qm_plus.py | Coverage and transistor cost |
| petrick.py | Petrick's algorithm |
| optimized.py | Branch-and-bound algorithm |
| main.py | User interface |
| testbench.py | Automated testing |
| reference_runner.mjs | JavaScript reference integration |
| benchmark.py | Runtime analysis |
| benchmark_comparison.py | Runtime and memory comparison |
| plot_results.py | Runtime graph |
| plot_comparison.py | Comparison graphs |

## How to Run

Run the EDA tool:

    py main.py

Run all automated tests:

    py testbench.py

Run performance benchmarks:

    py benchmark.py
    py benchmark_comparison.py

Generate graphs:

    py plot_results.py
    py plot_comparison.py

## Results

- All 34 automated tests passed.
- 1,000/1,000 randomized reference comparisons matched.
- 1,000/1,000 advanced algorithm comparisons matched.
- Runtime analysis completed for 2–10 variables.
- Branch and bound achieved a 31.22x average speedup
  for the dense five-variable function.
- Over 98% memory reduction for both challenging functions.

## Sources

Assigned reference design:
- https://geeekyboy.github.io/Quine-McCluskey-Solver/

Algorithm research:
- https://www.allaboutcircuits.com/technical-articles/prime-implicant-simplification-using-petricks-method/
- https://my.ece.utah.edu/~kalla/ECE5740/bcp.pdf
- https://www.cecs.uci.edu/~papers/compendium94-03/papers/1997/dac97/pdffiles/06_3.pdf
- https://archive.nptel.ac.in/content/storage2/courses/106103016/module3/lec1/11.html

Note: AI was used for AI- research, implementation, debugging, and verification.

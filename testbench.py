"""
Testbench for the logic optimization EDA tool (EECE 451/573, Option 3).

Three parts:
  1. Known QM cases: hand-checked functions and invalid inputs.
  2. QM+: transistor cost, coverage chart and essential prime implicants.
  3. Random cases vs. the reference design: random functions with
     2 to 6 variables, solved by our code and by the reference design
     (https://geeekyboy.github.io/Quine-McCluskey-Solver/), then compared.

The reference design is run from its own source code with Node.js
(reference_runner.mjs). The first run downloads it into reference/.

Requirements: Python 3.8+, Node.js 20.6+, git
Run:          python testbench.py
"""

import json
import random
import shutil
import subprocess
import unittest
from pathlib import Path

from qm import QuineMcCluskey
from qm_plus import QuineMcCluskeyPlus
from petrick import Petrick
from optimized import Optimized


# ---------- Settings ----------

MIN_VARIABLES = 2
MAX_VARIABLES = 6
CASES_PER_VARIABLE_COUNT = 200
RANDOM_SEED = 451            # change this to get a different set of cases

PROJECT_DIR = Path(__file__).resolve().parent
REFERENCE_URL = "https://github.com/geeekyboy/Quine-McCluskey-Solver.git"
REFERENCE_COMMIT = "432b3794169c8782ba2d72ec8db97b52901b31fc"
REFERENCE_DIR = PROJECT_DIR / "reference" / "Quine-McCluskey-Solver"
REFERENCE_RUNNER = PROJECT_DIR / "reference_runner.mjs"


# ---------- Reference design helpers ----------

def ensure_reference_downloaded():
    """Download the reference design's source (pinned commit) if missing."""
    if REFERENCE_DIR.exists():
        return

    if shutil.which("git") is None:
        raise RuntimeError(
            "git is needed to download the reference design. Install git, "
            f"or clone {REFERENCE_URL} into {REFERENCE_DIR} yourself."
        )

    print(f"Downloading reference design into {REFERENCE_DIR} ...")
    REFERENCE_DIR.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "clone", "--quiet", REFERENCE_URL, str(REFERENCE_DIR)],
        check=True,
    )
    subprocess.run(
        ["git", "-C", str(REFERENCE_DIR), "checkout", "--quiet",
         REFERENCE_COMMIT],
        check=True,
    )


def run_reference(cases):
    """Solve cases using smaller reference solver batches."""

    if shutil.which("node") is None:
        raise RuntimeError("Node.js is required.")

    batch_size = 10
    results = []

    def run_batch(batch):

        completed = subprocess.run(
            ["node", str(REFERENCE_RUNNER), str(REFERENCE_DIR)],
            input=json.dumps(batch),
            capture_output=True,
            text=True,
        )

        if completed.returncode != 0:

            # If Node.js runs out of memory, split the batch
            if "heap out of memory" in completed.stderr:

                if len(batch) > 1:

                    midpoint = len(batch) // 2

                    return (
                        run_batch(batch[:midpoint])
                        + run_batch(batch[midpoint:])
                    )

                raise RuntimeError(
                    "Reference solver ran out of memory "
                    f"on an individual test case: {batch[0]}"
                )

            raise RuntimeError(
                "Reference solver failed:\n"
                + completed.stderr
            )

        return json.loads(completed.stdout)

    for start in range(0, len(cases), batch_size):

        batch = cases[start:start + batch_size]

        results.extend(run_batch(batch))

        print(
            f"Reference progress: "
            f"{len(results)}/{len(cases)} cases",
            flush=True
        )

    return results


def covers(implicant, minterm, num_variables):
    """True if an implicant like '0-1' covers a minterm number."""
    binary = format(minterm, f"0{num_variables}b")
    return all(a == "-" or a == b for a, b in zip(implicant, binary))


# ---------- Random case generator ----------


def generate_random_case(rng, num_variables):

    total = 2 ** num_variables
    all_terms = list(range(total))
    rng.shuffle(all_terms)

    # Limit complexity for larger functions
    if num_variables >= 5:

        max_minterms = min(8, total - 1)

    else:

        max_minterms = total - 1

    num_minterms = rng.randint(1, max_minterms)

    max_dont_cares = total - 1 - num_minterms

    if num_variables >= 5:

        max_dont_cares = min(4, max_dont_cares)

    num_dont_cares = rng.randint(0, max_dont_cares)

    minterms = sorted(all_terms[:num_minterms])

    dont_cares = sorted(
        all_terms[num_minterms:
                  num_minterms + num_dont_cares]
    )

    return {
        "num_variables": num_variables,
        "minterms": minterms,
        "dont_cares": dont_cares,
    }



# ---------- Part 1: known cases ----------

class TestKnownCases(unittest.TestCase):

    def check_result(self, variables, minterms, dont_cares, expected):
        solver = QuineMcCluskey(
            variables, minterms, dont_cares
        )

        actual = solver.find_prime_implicants()

        self.assertEqual(actual, sorted(expected))

    def test_basic_combination(self):
        self.check_result(
            2, [0, 1], [], ["0-"]
        )

    def test_multiple_combinations(self):
        self.check_result(
            3, [0, 1, 2, 3], [], ["0--"]
        )

    def test_nonadjacent_minterms(self):
        self.check_result(
            3, [0, 2, 4, 6], [], ["--0"]
        )

    def test_no_simplification(self):
        self.check_result(
            3, [0, 7], [], ["000", "111"]
        )

    def test_dont_cares(self):
        self.check_result(
            3, [0, 1], [2, 3], ["0--"]
        )

    def test_dont_cares_form_bigger_implicant(self):
        self.check_result(
            3, [1, 5], [3, 7], ["--1"]
        )

    def test_constant_high(self):
        self.check_result(
            3, list(range(8)), [], ["---"]
        )

    def test_constant_low(self):
        self.check_result(
            3, [], [], []
        )

    def test_single_minterm(self):
        self.check_result(
            3, [5], [], ["101"]
        )

    def test_multiple_prime_implicants(self):
        self.check_result(
            3, [0, 1, 2], [], ["00-", "0-0"]
        )

    def test_four_variables(self):
        self.check_result(
            4, list(range(8)), [], ["0---"]
        )

    def test_duplicate_minterms(self):
        self.check_result(
            2, [0, 0, 1], [], ["0-"]
        )

    def test_minterm_too_large(self):
        with self.assertRaises(ValueError):
            QuineMcCluskey(3, [8])

    def test_negative_minterm(self):
        with self.assertRaises(ValueError):
            QuineMcCluskey(3, [-1])

    def test_dont_care_too_large(self):
        with self.assertRaises(ValueError):
            QuineMcCluskey(3, [1], [9])

    def test_minterm_and_dont_care_overlap(self):
        with self.assertRaises(ValueError):
            QuineMcCluskey(3, [1, 2], [2])

    def test_zero_variables(self):
        with self.assertRaises(ValueError):
            QuineMcCluskey(0, [])


# ---------- Part 2: QM+ (cost, coverage chart, essentials) ----------

class TestQuineMcCluskeyPlus(unittest.TestCase):

    def test_transistor_cost(self):
        # Implicants, expected transistor cost
        cost_tests = [
            (["0---"], 2),
            (["11--"], 6),
            (["00--"], 10),
            (["01--", "--11"], 20),
            (["01--", "0-1-"], 20),
            (["----"], 0),
            ([], 0),
        ]

        solver = QuineMcCluskeyPlus(4, [])

        for implicants, expected in cost_tests:
            with self.subTest(implicants=implicants):
                self.assertEqual(
                    solver.total_cost(implicants), expected
                )

    def test_coverage_chart(self):
        solver = QuineMcCluskeyPlus(3, [0, 1, 2])

        self.assertEqual(
            solver.coverage_chart(),
            {"00-": [0, 1], "0-0": [0, 2]},
        )

    def test_essential_prime_implicants(self):
        solver = QuineMcCluskeyPlus(3, [0, 1, 2])

        self.assertEqual(
            solver.essential_prime_implicants(),
            ["0-0", "00-"],
        )

    def test_no_essential_prime_implicants(self):
        # Cyclic function: every minterm is covered by two primes
        solver = QuineMcCluskeyPlus(3, [0, 1, 2, 5, 6, 7])

        self.assertEqual(solver.essential_prime_implicants(), [])


# ---------- Part 3: random cases vs. reference design ----------

class TestAgainstReference(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        ensure_reference_downloaded()

        rng = random.Random(RANDOM_SEED)
        cls.cases = {
            n: [generate_random_case(rng, n)
                for _ in range(CASES_PER_VARIABLE_COUNT)]
            for n in range(MIN_VARIABLES, MAX_VARIABLES + 1)
        }

        all_cases = [case for n in cls.cases for case in cls.cases[n]]
        reference_results = iter(run_reference(all_cases))

        cls.reference = {
            n: [next(reference_results) for _ in cls.cases[n]]
            for n in cls.cases
        }

        cls.summary = {}

    @classmethod
    def tearDownClass(cls):
        print("\n\nRandom testbench vs. reference design "
              f"(seed {RANDOM_SEED})")
        print(f"{'Variables':>10} {'Cases':>8} {'Matched':>8}")
        for n, (matched, total) in sorted(cls.summary.items()):
            print(f"{n:>10} {total:>8} {matched:>8}")

    def test_prime_implicants_match_reference(self):
        for n in self.cases:
            with self.subTest(num_variables=n):
                mismatches = []

                for case, ref in zip(self.cases[n], self.reference[n]):
                    ours = QuineMcCluskey(
                        case["num_variables"],
                        case["minterms"],
                        case["dont_cares"],
                    ).find_prime_implicants()

                    # Like the reference's displayed list, ignore prime
                    # implicants that cover only don't cares
                    expected = [
                        term for term in ref["prime_implicants"]
                        if any(covers(term, m, n)
                               for m in case["minterms"])
                    ]

                    if ours != expected:
                        mismatches.append((case, ours, expected))

                total = len(self.cases[n])
                self.summary[n] = (total - len(mismatches), total)

                if mismatches:
                    case, ours, expected = mismatches[0]
                    self.fail(
                        f"{len(mismatches)}/{total} cases differ for {n} "
                        f"variables. First one:\n"
                        f"  minterms   = {case['minterms']}\n"
                        f"  dont_cares = {case['dont_cares']}\n"
                        f"  ours       = {ours}\n"
                        f"  reference  = {expected}"
                    )
    
    def valid_solution(self, case, solution):

        n = case["num_variables"]
        minterms = set(case["minterms"])
        dont_cares = set(case["dont_cares"])

        for p in solution:
            if len(p) != n or any(
                bit not in "01-" for bit in p
            ):
                return False

        for m in range(2 ** n):

            if m in dont_cares:
                continue

            output = any(
                covers(p, m, n) for p in solution
            )

            if output != (m in minterms):
                return False

        return True

    def test_final_solutions_match_reference(self):

        print("\nFinal minimization comparison")
        print(
            f"{'Vars':>5} {'Cases':>7} "
            f"{'Same cost':>10} {'Lower':>7} "
            f"{'Higher':>7} {'Ref errors':>11} "
            f"{'Invalid ours':>13}"
        )

        for n in self.cases:

            same_cost = 0
            lower_cost = 0
            higher_cost = 0
            reference_errors = 0
            invalid_ours = 0
            failures = []

            for case, ref in zip(
                self.cases[n], self.reference[n]
            ):

                solver = Petrick(
                    case["num_variables"],
                    case["minterms"],
                    case["dont_cares"]
                )

                ours = solver.solve()

                # Verify our solution independently
                if not self.valid_solution(case, ours):

                    invalid_ours += 1
                    failures.append(
                        ("Invalid Python solution", case, ours)
                    )
                    continue

                # Retrieve valid reference solutions
                reference_solutions = ref["solutions"]

                valid_reference = [
                    solution
                    for solution in reference_solutions
                    if self.valid_solution(case, solution)
                ]

                if (
                    ref["error"] is not None
                    or not valid_reference
                    or len(valid_reference)
                    != len(reference_solutions)
                ):

                    reference_errors += 1
                    failures.append(
                        ("Reference error", case, ref)
                    )
                    continue

                # Compare using the same transistor cost model
                our_cost = solver.total_cost(ours)

                reference_cost = min(
                    solver.total_cost(solution)
                    for solution in valid_reference
                )

                if our_cost == reference_cost:

                    same_cost += 1

                elif our_cost < reference_cost:

                    lower_cost += 1

                else:

                    higher_cost += 1
                    failures.append(
                        ("Higher cost", case, ours, ref)
                    )

            print(
                f"{n:>5} {len(self.cases[n]):>7} "
                f"{same_cost:>10} {lower_cost:>7} "
                f"{higher_cost:>7} "
                f"{reference_errors:>11} "
                f"{invalid_ours:>13}"
            )

            with self.subTest(num_variables=n):

                self.assertFalse(
                    failures,
                    f"{len(failures)} issues found. "
                    f"First issue: {failures[:1]}"
                )


# ---------- Part 5: Advanced algorithm ----------

class TestOptimized(unittest.TestCase):

    def check_solution(self, n, minterms, dont_cares):

        original = Petrick(n, minterms, dont_cares)
        advanced = Optimized(n, minterms, dont_cares)

        original_result = original.solve()
        advanced_result = advanced.solve()

        # Compare transistor costs
        self.assertEqual(
            original.total_cost(original_result),
            advanced.total_cost(advanced_result)
        )

        # Compare selected prime implicants
        self.assertEqual(
            original_result,
            advanced_result
        )

        # Independently verify the truth table
        for m in range(2 ** n):

            if m in dont_cares:
                continue

            output = any(
                covers(p, m, n)
                for p in advanced_result
            )

            self.assertEqual(
                output,
                m in minterms,
                f"Incorrect output at minterm {m}"
            )

        return advanced_result


    def test_known_cases(self):

        cases = [
            (3, [0, 1, 2, 3], [], ["0--"]),
            (3, [], [], []),
            (3, list(range(8)), [], ["---"]),
            (3, [1, 5], [3, 7], ["--1"]),
            (3, [6], [4, 7], ["11-"]),
            (3, [0, 1, 2, 5, 6, 7], [],
             ["-01", "0-0", "11-"])
        ]

        for n, minterms, dont_cares, expected in cases:

            with self.subTest(
                minterms=minterms,
                dont_cares=dont_cares
            ):

                result = self.check_solution(
                    n, minterms, dont_cares
                )

                self.assertEqual(result, expected)


    def test_random_cases(self):

        rng = random.Random(RANDOM_SEED)

        print("\nAdvanced algorithm verification")

        print(
            f"{'Vars':>5} "
            f"{'Cases':>8} "
            f"{'Matched':>8}"
        )

        total_matched = 0

        for n in range(
            MIN_VARIABLES, MAX_VARIABLES + 1
        ):

            matched = 0

            for i in range(CASES_PER_VARIABLE_COUNT):

                case = generate_random_case(rng, n)

                with self.subTest(
                    variables=n, case_number=i
                ):

                    self.check_solution(
                        n,
                        case["minterms"],
                        case["dont_cares"]
                    )

                    matched += 1

            total_matched += matched

            print(
                f"{n:>5} "
                f"{CASES_PER_VARIABLE_COUNT:>8} "
                f"{matched:>8}"
            )

        print(f"\nTotal matched: {total_matched}")


    def test_dense_function(self):

        minterms = [
            0, 1, 2, 3, 4, 6, 7, 8, 9,
            12, 14, 15, 17, 18, 19, 21, 22,
            24, 25, 26, 27, 28, 29, 30, 31
        ]

        dont_cares = [20]

        result = self.check_solution(
            5, minterms, dont_cares
        )

        solver = Optimized(
            5, minterms, dont_cares
        )

        self.assertEqual(
            solver.total_cost(result), 68
        )

        self.assertEqual(len(result), 6)

        print("\nDense function verification")
        print("Selected implicants:", result)
        print("Transistor cost:", solver.total_cost(result))
        print("Both Python algorithms match.")

class TestPetrick(unittest.TestCase):

    def check_solution(self, variables, minterms, dont_cares,
                       expected, expected_cost):

        solver = Petrick(variables, minterms, dont_cares)

        actual = solver.solve()

        # Check selected prime implicants
        self.assertEqual(actual, sorted(expected))

        # Check transistor cost
        self.assertEqual(
            solver.total_cost(actual), expected_cost
        )

        # Verify the entire truth table
        for m in range(2 ** variables):

            if m in dont_cares:
                continue

            output = any(
                solver.covers(p, m) for p in actual
            )

            self.assertEqual(
                output, m in minterms, f"Minterm {m}"
            )

    def test_basic_combination(self):
        self.check_solution(
            3, [0, 1, 2, 3], [], ["0--"], 2
        )

    def test_cyclic_function(self):
        self.check_solution(
            3, [0, 1, 2, 5, 6, 7], [],
            ["-01", "0-0", "11-"], 32
        )

    def test_essentials_and_remaining(self):
        self.check_solution(
            3, [0, 1, 2, 5, 6], [],
            ["-01", "-10", "0-0"], 32
        )

    def test_minimum_transistor_cost(self):
        self.check_solution(
            3, [6], [4, 7], ["11-"], 6
        )

    def test_dont_cares(self):
        self.check_solution(
            3, [1, 5], [3, 7], ["--1"], 0
        )

    def test_constant_zero(self):
        self.check_solution(
            3, [], [], [], 0
        )

    def test_constant_one(self):
        self.check_solution(
            3, list(range(8)), [], ["---"], 0
        )

    def test_absorption(self):

        solver = Petrick(3, [])

        products = {
            frozenset(["P1"]),
            frozenset(["P1", "P2"]),
            frozenset(["P2", "P3"])
        }

        expected = {
            frozenset(["P1"]),
            frozenset(["P2", "P3"])
        }

        self.assertEqual(
            solver.absorb(products), expected
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)


# ---------- Part 4: Petrick's algorithm ----------





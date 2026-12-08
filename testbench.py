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
    """Solve a list of cases with the reference design."""
    if shutil.which("node") is None:
        raise RuntimeError(
            "Node.js 20.6 or newer is needed to run the reference design: "
            "https://nodejs.org"
        )

    completed = subprocess.run(
        ["node", str(REFERENCE_RUNNER), str(REFERENCE_DIR)],
        input=json.dumps(cases),
        capture_output=True,
        text=True,
    )

    if completed.returncode != 0:
        raise RuntimeError(
            "The reference design failed to run:\n" + completed.stderr
        )

    return json.loads(completed.stdout)


def covers(implicant, minterm, num_variables):
    """True if an implicant like '0-1' covers a minterm number."""
    binary = format(minterm, f"0{num_variables}b")
    return all(a == "-" or a == b for a, b in zip(implicant, binary))


# ---------- Random case generator ----------

def generate_random_case(rng, num_variables):
    """
    Random function with at least one minterm. Minterms and don't cares
    never overlap, and they never fill the whole truth table (the
    reference design doesn't minimize a function that is always 1).
    """
    total = 2 ** num_variables
    all_terms = list(range(total))
    rng.shuffle(all_terms)

    num_minterms = rng.randint(1, total - 1)
    num_dont_cares = rng.randint(0, total - 1 - num_minterms)

    minterms = sorted(all_terms[:num_minterms])
    dont_cares = sorted(
        all_terms[num_minterms:num_minterms + num_dont_cares]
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


if __name__ == "__main__":
    unittest.main(verbosity=2)

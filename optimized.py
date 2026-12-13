
from qm_plus import QuineMcCluskeyPlus


class Optimized(QuineMcCluskeyPlus):

    def solution_key(self, terms):

        terms = sorted(terms)

        return (
            self.total_cost(terms),
            len(terms),
            sum(self.literal_count(p) for p in terms),
            terms
        )

    def solve(self):

        self.nodes_visited = 0
        self.branches_pruned = 0

        # Handle constant 0
        if not self.minterms:
            return []

        chart = self.coverage_chart()

        # Handle constant 1
        constant = "-" * self.num_variables

        if constant in chart:
            return [constant]

        # 1. Represent required minterms using bitmasks

        bits = {
            m: 1 << i
            for i, m in enumerate(self.minterms)
        }

        full_mask = (1 << len(bits)) - 1

        masks = {
            p: sum(bits[m] for m in covered)
            for p, covered in chart.items()
        }

        choices = {
            m: [p for p in chart if m in chart[p]]
            for m in self.minterms
        }

        # 2. Select essential prime implicants

        essentials = frozenset(
            options[0]
            for options in choices.values()
            if len(options) == 1
        )

        covered = 0

        for p in essentials:
            covered |= masks[p]

        if covered == full_mask:
            return sorted(essentials)

        # 3. Generate an initial greedy solution

        greedy = set(essentials)
        greedy_mask = covered

        while greedy_mask != full_mask:

            current_cost = self.total_cost(greedy)

            available = [
                p for p in chart
                if masks[p] & (full_mask ^ greedy_mask)
            ]

            def greedy_key(p):

                gain = (
                    masks[p] & (full_mask ^ greedy_mask)
                ).bit_count()

                extra = (
                    self.total_cost(greedy | {p})
                    - current_cost
                )

                return (extra / gain, -gain, p)

            p = min(available, key=greedy_key)

            greedy.add(p)
            greedy_mask |= masks[p]

        best = sorted(greedy)
        best_key = self.solution_key(best)

        # 4. Explore the search tree using a stack

        stack = [(essentials, covered)]

        while stack:

            selected, covered_mask = stack.pop()

            self.nodes_visited += 1

            current_key = self.solution_key(selected)

            if current_key[:3] > best_key[:3]:

                self.branches_pruned += 1
                continue

            # Check whether all minterms are covered

            if covered_mask == full_mask:

                if current_key < best_key:

                    best = sorted(selected)
                    best_key = current_key

                continue

            remaining = [
                m for m in self.minterms
                if not (covered_mask & bits[m])
            ]

            # Select the most constrained minterm

            m = min(
                remaining,
                key=lambda m: (len(choices[m]), m)
            )

            children = []

            # Explore possible implicants

            for p in choices[m]:

                new_selected = selected | {p}
                new_mask = covered_mask | masks[p]

                new_key = self.solution_key(
                    new_selected
                )

                # Prune expensive branches

                if new_key[:3] > best_key[:3]:

                    self.branches_pruned += 1
                    continue

                gain = (
                    masks[p] & (full_mask ^ covered_mask)
                ).bit_count()

                children.append(
                    (
                        new_key[0],
                        -gain,
                        p,
                        new_selected,
                        new_mask
                    )
                )

            # Explore cheapest branches first

            for _, _, _, new_selected, new_mask in sorted(
                children, reverse=True
            ):

                stack.append(
                    (new_selected, new_mask)
                )

        return best


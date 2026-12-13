
from qm_plus import QuineMcCluskeyPlus


class Petrick(QuineMcCluskeyPlus):

    def absorb(self, products):

        reduced = []

        for product in sorted(products, key=len):

            if not any(existing <= product
                       for existing in reduced):

                reduced.append(product)

        return set(reduced)

    def solve(self):

        chart = self.coverage_chart()

        essentials = set()

        for minterm in self.minterms:

            covering = [
                p for p in chart
                if minterm in chart[p]
            ]

            if len(covering) == 1:
                essentials.add(covering[0])

        covered = set()

        for p in essentials:
            covered.update(chart[p])

        remaining = set(self.minterms) - covered

        products = {frozenset()}

        for minterm in sorted(remaining):

            choices = [
                p for p in chart
                if minterm in chart[p]
            ]

            expanded = set()

            for product in products:
                for p in choices:
                    expanded.add(product | {p})

            products = self.absorb(expanded)

        candidates = [
            sorted(essentials | product)
            for product in products
        ]


        best = min(
            candidates,
            key=lambda terms: (
                self.total_cost(terms),
                len(terms),
                sum(self.literal_count(p) for p in terms),
                terms
            )
        )

        return best


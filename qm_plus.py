from qm import QuineMcCluskey


class QuineMcCluskeyPlus(QuineMcCluskey):

    def literal_count(self, implicant):

        count = 0

        for bit in implicant:
            if bit != "-":
                count += 1

        return count

    def total_cost(self, implicants):

        implicants = sorted(set(implicants))

        if not implicants:
            return 0

        if "-" * self.num_variables in implicants:
            return 0

        inverted_variables = set()
        and_cost = 0

        for term in implicants:

            literals = self.literal_count(term)

            if literals > 1:
                and_cost += 2 * literals + 2

            for i, bit in enumerate(term):
                if bit == "0":
                    inverted_variables.add(i)

        inverter_cost = 2 * len(inverted_variables)

        or_cost = 0

        if len(implicants) > 1:
            or_cost = 2 * len(implicants) + 2

        return inverter_cost + and_cost + or_cost

    def coverage_chart(self):

        chart = {}

        for term in self.find_prime_implicants():

            chart[term] = []

            for minterm in self.minterms:
                if self.covers(term, minterm):
                    chart[term].append(minterm)

        return chart

    def essential_prime_implicants(self):

        chart = self.coverage_chart()
        essentials = set()

        for minterm in self.minterms:

            covering_terms = []

            for term in chart:
                if minterm in chart[term]:
                    covering_terms.append(term)

            if len(covering_terms) == 1:
                essentials.add(covering_terms[0])

        return sorted(essentials)

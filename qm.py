class QuineMcCluskey:

    def __init__(self, num_variables, minterms, dont_cares=None):

        if num_variables < 1:
            raise ValueError("Invalid number of variables")

        self.num_variables = num_variables
        self.minterms = sorted(set(minterms))
        self.dont_cares = sorted(set(dont_cares or []))

        for term in self.minterms + self.dont_cares:
            if term < 0 or term >= 2 ** num_variables:
                raise ValueError("Invalid minterm or don't care")

        if set(self.minterms) & set(self.dont_cares):
            raise ValueError("Minterms and don't cares overlap")

    def to_binary(self, number):
        return format(number, f"0{self.num_variables}b")

    def generate_binary_terms(self):
        terms = self.minterms + self.dont_cares
        return {self.to_binary(term) for term in terms}

    def combine_terms(self, term1, term2):

        differences = 0
        combined = ""

        for a, b in zip(term1, term2):

            if a == b:
                combined += a

            elif a == "-" or b == "-":
                return None

            else:
                differences += 1
                combined += "-"

        if differences == 1:
            return combined

        return None

    def covers(self, implicant, minterm):

        binary = self.to_binary(minterm)

        for a, b in zip(implicant, binary):
            if a != "-" and a != b:
                return False

        return True

    def find_prime_implicants(self):

        current_terms = self.generate_binary_terms()
        prime_implicants = set()

        while current_terms:

            combined_terms = set()
            used_terms = set()
            terms = sorted(current_terms)

            for i in range(len(terms)):
                for j in range(i + 1, len(terms)):

                    result = self.combine_terms(
                        terms[i], terms[j]
                    )

                    if result is not None:
                        combined_terms.add(result)
                        used_terms.add(terms[i])
                        used_terms.add(terms[j])

            prime_implicants.update(
                current_terms - used_terms
            )

            current_terms = combined_terms

        return sorted(
            term for term in prime_implicants
            if any(self.covers(term, m)
                   for m in self.minterms)
        )

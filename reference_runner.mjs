
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { registerHooks } from "node:module";

// Resolve extensionless JavaScript imports
registerHooks({
    resolve(specifier, context, nextResolve) {
        try {
            return nextResolve(specifier, context);
        } catch (error) {
            if (
                error.code === "ERR_MODULE_NOT_FOUND" &&
                specifier.startsWith(".")
            ) {
                return nextResolve(
                    specifier + ".js", context
                );
            }

            throw error;
        }
    }
});


// Locate reference solver
const referenceDir = path.resolve(process.argv[2]);

const varStore = (
    await import(
        pathToFileURL(
            path.join(referenceDir, "src/utils/varStore.js")
        ).href
    )
).default;

const getPrimeImplicants = (
    await import(
        pathToFileURL(
            path.join(
                referenceDir,
                "src/core/getPrimeImplicants.js"
            )
        ).href
    )
).default;


// Import full reference minimization algorithm
const minimizeFunction = (
    await import(
        pathToFileURL(
            path.join(
                referenceDir,
                "src/core/minimizeFunction.js"
            )
        ).href
    )
).default;


// Receive test cases from Python
const cases = JSON.parse(fs.readFileSync(0, "utf8"));

const results = [];


function initialize(test) {

    varStore.reset();

    varStore.initInputsNumber = test.num_variables;
    varStore.initMinterms = [...test.minterms];
    varStore.initDonotCares = [...test.dont_cares];

    varStore.initInputLetters = Array.from(
        { length: test.num_variables },
        (_, i) => String.fromCharCode(65 + i)
    );
}


// Convert binary implicants into readable expressions
function toExpression(implicant, letters) {

    return [...implicant].map((bit, i) => {

        if (bit === "0") {
            return letters[i] + "'";
        }

        if (bit === "1") {
            return letters[i];
        }

        return "";

    }).join("");
}


// Run the reference solver
for (const test of cases) {

    initialize(test);

    const result = getPrimeImplicants();

    const primes = [...new Set(
        result.primes.map(term => term[1])
    )].sort();

    // Map readable expressions to binary implicants
    const mapping = new Map(
        primes.map(p => [
            toExpression(p, varStore.initInputLetters), p
        ])
    );

    try {

        initialize(test);

        const steps = minimizeFunction();

        const finalStep = steps.find(
            step => step.type === "minimizedFunction"
        );

        if (!finalStep) {
            throw new Error("No final minimization returned");
        }

        const solutions = finalStep.minimizations.map(
            solution => [...new Set(
                solution.map(term => {

                    if (!mapping.has(term)) {
                        throw new Error(
                            "Unknown reference term: " + term
                        );
                    }

                    return mapping.get(term);
                })
            )].sort()
        );

        results.push({
            prime_implicants: primes,
            solutions: solutions,
            error: null
        });

    } catch (error) {

        results.push({
            prime_implicants: primes,
            solutions: [],
            error: error.message
        });
    }
}


// Send results back to Python
console.log(JSON.stringify(results));

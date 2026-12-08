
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


// Locate the reference solver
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


// Receive test cases from Python
const cases = JSON.parse(fs.readFileSync(0, "utf8"));

const results = [];


// Run the reference solver for every test case
for (const test of cases) {

    varStore.reset();

    varStore.initInputsNumber = test.num_variables;
    varStore.initMinterms = test.minterms;
    varStore.initDonotCares = test.dont_cares;

    const result = getPrimeImplicants();

    const primes = result.primes.map(
        term => term[1]
    );

    results.push({
        prime_implicants: [...new Set(primes)].sort()
    });
}


// Send results back to Python
console.log(JSON.stringify(results));


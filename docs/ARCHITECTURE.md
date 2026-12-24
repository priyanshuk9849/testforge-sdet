# Architecture and workflow

1. Frontend submits one of four modes to FastAPI.
2. Network guard validates public target/allowed proxy. Factory fixture fetcher only accepts predetermined synthetic paths and makes loopback HTTP requests. No arbitrary local target input.
3. Website parser inspects response status/headers, document metadata, declarative markup and JSON. It never treats error/redirect bodies as target content. REVIEW is a candidate, ERROR is execution/environment failure, SKIP is explicitly unexecuted, INFO is an observation.
4. GitHub adapter requests public repository metadata/tree and bounded source blobs. Python AST, limited JS patterns and OpenAPI JSON provide explainable route candidates. Documented success statuses permit up to eight approved GETs; other routes are skipped or reviewed. No code execution.
5. Results are normalized into expected/actual assertions with category and severity; optional local LLM outputs a manual advisory using only normalized check summary. It cannot mutate results.
6. UI renders counts, filter, evidence; export bundles JSON, CSV (formula prefix neutralized), cases, runnable unittest and browser smoke.
7. Tests exercise boundary validation, redirect handling, runtime and source inspection; fixtures plus browser harness validate the application from its public entry point.

## Not yet claimed
Automatic arbitrary JavaScript interaction, OpenAPI schema deep validation, negative API mutations, unrestricted repository build/test generation, real production bug discovery, multi-tenant public hosting and load/security testing are not implemented. These should require explicit scope, sandboxed workers, credentials isolation, and test oracles.

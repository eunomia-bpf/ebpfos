# Retired context publication hook

Commit `e86f963212` disconnected this runtime hook on 2026-11-04.
The test still imported it from the product runtime. This archive preserves
the test and former helper; standalone context semantics remain tested in
`verifier/runtime/tests/test_context_contract.py`. Neither archived file is
collected or connected to the runtime. Use the shared `make test` entry.

# Report workers need an importable module

On 2026-10-10 the data lane called `result-record-batches.py` through
`importlib.util.module_from_spec` in an inline orchestration script. Inventory
publication succeeded, but `ProcessPoolExecutor` rejected `inspect_one` with
`_pickle.PicklingError: ... import of module 'batches' failed`. The temporary
module had not been registered in `sys.modules`.

The failed call did not inspect or retire any raw result. Running the existing
script through its normal command-line entry point completed the same batch.
Use that entry point for multiprocessing reports; if a dynamic import is
necessary, register its module before submitting its functions to workers.
This is a Python orchestration issue, not a compiler or verifier failure.

Repository publication and retention rules remain in
[AGENTS.md](../../AGENTS.md). LS owns the lesson index.

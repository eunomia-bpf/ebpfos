# Report workers need an importable module

Creating a module object in an orchestration process does not make its functions importable in a worker. A report batch failed while publishing its inventory because multiprocessing could not resolve the dynamically chosen module name. [Original record](https://github.com/eunomia-bpf/ebpfos/blob/3fddfa36/docs/lessons/report-worker-module-import.md).

## What happened

On 2026-10-10 the data workstream called `result-record-batches.py` through
`importlib.util.module_from_spec` in an inline orchestration script. Inventory
publication succeeded, but `ProcessPoolExecutor` rejected `inspect_one` with
`_pickle.PicklingError: ... import of module 'batches' failed`. The temporary
module had not been registered in `sys.modules`. [3fddfa36](https://github.com/eunomia-bpf/ebpfos/commit/3fddfa36) published that diagnostic and the retained-data review. The original note names no raw traceback path for this failed orchestration; its outcome is attributed to that note, not independently recovered or rerun here.

The failed call did not inspect or retire any raw result. Running the existing
script through its normal command-line entry point completed the same batch.
Use that entry point for multiprocessing reports; if a dynamic import is
necessary, register its module before submitting its functions to workers.
This is a Python orchestration issue, not a compiler or verifier failure.

## Root cause

Inference from the recorded diagnostic and [worker submission code](https://github.com/eunomia-bpf/ebpfos/blob/3fddfa36/scripts/result-record-batches.py): the executor serialized `inspect_one` by module and function identity, but the alias `batches` was not an importable registered module. A valid local function object therefore did not establish the worker's lookup. This concerns host process setup, not execution of a compiled kernel.

## Options and trade-offs

Using the existing command-line entry point is the chosen small orchestration repair and keeps the normal worker setup. Registering a dynamic module before submission could support embedded orchestration but needs care about worker import behavior; no separate successful dynamic-import control is reported. A single-process reader avoids function pickling at a possible throughput cost. None changes Linux semantics, stock verification or measured kernel performance; the record supplies no report throughput comparison. [Original failure and chosen retry](https://github.com/eunomia-bpf/ebpfos/blob/3fddfa36/docs/lessons/report-worker-module-import.md).

## Decision and rule location

Repository publication and retention rules remain in
[CONTRIBUTING.md](../../CONTRIBUTING.md); Python remains report orchestration under [design Compilation](../../docs/design.md), not product lowering. The report runner's normal CLI completed the recorded batch. No new product check or admission gate is added.

## Notice it early

Test worker submission before treating inventory publication as completed inspection. Keep published inventory, inspected evidence and eligible raw retirement separate, and retain a worker import failure as a host failure. A proposed one-item dynamic-import control would test the registration path; this workstream ran no such control. [Recorded failure scope](https://github.com/eunomia-bpf/ebpfos/blob/3fddfa36/docs/lessons/report-worker-module-import.md).

## Related lessons

[Main-module state](python-main-module-state.md), [helper import shadowing](../../docs/dev/lessons/px2-prototype-helper-import-shadowing.md), [publication before retention cleanup](raw-retention-before-data-publication.md).

The [October26 field-projection check and CSV](../experiments/compiler/p-verifier-scope-20261026/current-source/field-projection/analysis.md) repeats the host import problem with a direct CLI: importing the new field transport reaches the repository cache package before the repository root is on sys.path, yielding `ModuleNotFoundError: No module named 'tools'`. Setting the same repository import path before dependent imports fixes the CLI; the failed attempt starts no guest. The diagnostic extract distinguishes that host failure from the subsequent 25 successful KVM load comparisons.

# Independent modules after an extraction failure

## Question

Can later independent source modules reach compilation after an extractor
exits unsuccessfully, while preserving the original failure and incomplete
status of the source set?

## Setup

MEASURE's ladder report retains unexplained linked-IR extractor SIGKILLs.
Inspection found a separate isolation defect in the existing source driver:
the streaming unit generator raised immediately on a nonzero extractor exit,
so subsequent modules were never attempted. This experiment does not rerun
those inputs or attribute their process losses.

`tools/componentizer/whole_kernel/compile_source.py` now remembers its first
extractor exit error, attempts the remaining independent source modules, and
then raises that original error. Completed units still use the existing worker
pool and partial checkpoint. A failed split never enters the complete-split
cache; a successfully completed later split can be reused. The final manifest
remains absent and the completion metric remains false for the source set.
There is no native-tier assignment, changed worker setting, retry, extra
pipeline, new runtime instruction or added runtime check.

The host control runs an executable reader that emits a completed unit before
an ordinary nonzero exit or a controlled child SIGKILL. Independent modules
follow, including another failing module. It checks completed rows, the first
original error, raw diagnostics, incomplete status, and cache behavior on a
second invocation. Lowering is mocked in this controller control and supplies
no generated-code execution evidence. Existing checkpoint controls also run.
The same new isolation assertion fails when the driver from `35327a11f4` is
loaded in-process; no checkout or source file is replaced for that diagnostic.

The existing queue KVM control now also exercises the source driver. Actual
LLVM extractor input errors bracket its valid C module. The fixture uses real
extraction, the production source driver and workers, and a fixture-sized
real LLVM lowering/backend recipe. The later module's ordinary BPF programs
load through the normal verifier and execute against the existing driver's
deterministic arithmetic expectations. The original queue mode also passes.
This is not a native-versus-BPF differential test of Linux functions.

The producer uses current shared source and LLVM 18.1.3, with the retained
modified upstream BPF backend. The prepared kernel is Linux 7.1.8+ #10,
October 30 14:56:54 UTC 2026, built with Ubuntu clang/LLD 18.1.3. Real KVM uses
host CPU, four vCPUs, 1024 MiB and the existing BusyBox initramfs. This shared
producer and predecessor guest are not a clean source cohort. Exact commands,
inputs and initial setup attempts are in [config.json](config.json).

## Results

| Control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Recorded old driver with the new isolation assertion | Expected failure: later module outputs absent | `module-extraction-isolation-before.log` |
| Nonzero child exit and controlled SIGKILL after a completed unit | Pass: later modules attempted, first error and partial outputs retained | `module-extraction-isolation-unit-focused.log` |
| Complete-split reuse and failed-split retry | Pass: successful independent split reused; incomplete splits extracted again | Same host log |
| Existing completed-checkpoint controls | Pass | Same host log |
| Actual input errors bracketing a valid source module | Incomplete source-set status retained; later objects emitted | `module-extraction-isolation-kvm/source-failure/compile/` |
| Later module's normal BPF verification and arithmetic execution | Pass in real KVM; guest and launcher return success | `module-extraction-isolation-kvm/source-failure/compile-queue/` |
| Existing queue verification/execution regression | Pass in real KVM | `module-extraction-isolation-kvm/queue/compile-queue/` |

[results.csv](results.csv) preserves these verdicts. The initial host command
with `--guest` deselected the host tests. A normal host invocation then stopped
in unrelated shared global setup: `link_units.cpp` could not call the shadowed
`compilationUnit` helper. Neither attempt executed the selected controls. The
focused `--noconftest` invocation uses pytest's normal test fixtures without
that unrelated setup and passes. All initial logs remain. KVM used the normal
guest configuration and discovery path. Libbpf's skipped `.stack_sizes` and
`.eh_frame` diagnostics remain in the successful guest stderr.

## Limits

The SIGKILL control is deliberate process termination, not a memory-pressure
experiment. No OOM diagnosis, full-rung peak bound, original interrupted-rung
retry or recovery is established. No active measurement controller, input,
producer or worker configuration was changed, and no population or coverage
measurement was run. A failed module can still contain unread functions;
their missing outputs remain incomplete rather than native decisions.
Parent/controller exceptions and cancellations still propagate normally;
only an observed child exit status is deferred across independent modules.
Actual verifier and JIT decisions remain on their existing paths.

## Conclusion

One extractor exit no longer prevents later independent source modules from
reaching compilation. Focused host controls preserve the first error and
cache/completion semantics, and the later module's real compiled programs
pass normal verification and execution in KVM. The source set still fails
honestly until all of its extraction inputs complete successfully.

After publication, the completed generated KVM work/staging directories were
retired. Recorded commands recreate them; producers, configuration, canonical
inputs and all raw results remain. The receipt is
`results/asm/compiler-publication-workspace-retirement.json`. This changes no
code or execution verdict and needs no additional guest run.

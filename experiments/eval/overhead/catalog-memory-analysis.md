# Current-image workload costs and observation limits

Two ordinary native/unchanged-copy/policy triples reverse guest order and
original/revised body order. Every worker pins to CPU 0, 1, 2 or 3, holds a
256-byte libsodium allocation and shadow, warms 4,096 updates with four COW
checks, then runs until STOP after native restoration. Default locked and
explicitly unlocked configurations remain separate.

Whole fixed-command compiled/native ranges are BusyBox **0.979–1.045x**,
workers **0.842–2.248x**, pipe/syscalls **1.034–1.188x**,
and accounting **0.993–1.074x**. All variation remains; this is
one selected entry, not the entire kernel's compiler cost.
[All 72 primary jobs](catalog-memory-workloads.csv), [ratios](catalog-memory-job-ratios.csv).

Each 64-update block retains all-pair sum/maximum and maximum endpoints plus
one systematic last-pair sample. An update pair includes RW/NOACCESS changes,
32 data words and shadow updates. Validation/reporting occur between blocks;
COW every 1,024 updates has separate timers. Interrupted samples are retained.
Complete-stream maxima include every timed pair; sample p99s are sparse, not
whole-stream p99s. Resident-window throughput includes COW, validation and
reporting time. [Operation maxima](../switching/catalog-memory-worker-latency.csv),
[samples](../switching/catalog-memory-sample-latency.csv),
[COW](../switching/catalog-memory-cow-summary.csv),
[benefit method](../usefulness/catalog-memory-analysis.md).
No new memory-function per-call spans are collected. Earlier memory per-call
costs are not transferred to this image; [current filesystem spans](catalog-cohort-analysis.md)
have their own distinct scope.

This port reuses the two prepared bodies compiled from the complete original
and modified C files in EV16. It does not recompile C or insert a policy in IR.
Existing frozen RT C++ tools change five/seven type descriptors, no GEPs and
no added instructions; LLVM18.1.3 emits BPFv4 for the new image. Fresh root
JIT sizes are 508/720 bytes; reported processed counts
are 220/279.
[Relocation](../usefulness/catalog-memory-relocation.csv),
[actual admissions](../safety/catalog-memory-admissions.csv).

Image SHA256 `1f87687bce82d890bce59c55df9bc8243787feeb0c98cd20ff8224f76d4ecbd1` is the coherent catalog8459 image,
Linux7.1.8 #6, four vCPUs/2GiB and actual before/after TSC readbacks. No separate
cross-CPU clock proof. Clang18.1.3 builds the C++ client and BPFv3 manager/counter;
GCC13.3.0 builds the unchanged C worker. Current-image RT archived source,
ABI header and authority objects are kept together. The libsodium package is
unchanged 1.0.18-1ubuntu0.24.04.1; its prebuilt compiler is unknown.
Actual commands, inputs and build dependencies are archived. The inherited
2,048-subprogram cap differs from upstream256; the million-instruction limit
and verifier semantics remain. No kernel/product-runtime/verifier/JIT,
authority, budget, source-policy change or whole-image batch.
Raw: `results/ev-eval-20261016-35/`. [Runner](../catalog_memory_run.py), [reader](../catalog_memory_report.py).

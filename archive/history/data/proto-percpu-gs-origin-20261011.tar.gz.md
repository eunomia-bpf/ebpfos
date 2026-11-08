# proto-percpu-gs-origin-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-gs-origin-20261011.tar.gz`. Run date 2026-10-11 (name); lane PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/percpu-gs-origin/README.md](../../../experiments/proto/archive/native-abi/percpu-gs-origin/README.md):

> What it teaches: a GS prefix on LEA cannot implement per-CPU address selection.
> The type contract must describe the selected object and retain its source CPU
> and lifetime conditions. This prototype implements no typed-base KOperation
> and establishes no new kernel-function admissions; U owns that contract.
>
> Analysis, native cases, load verdicts,
> guest identities, summary.
> Raw: `results/proto-percpu-gs-origin-20261011/`, compressed and retained.
>
> Reproduce using the pre-existing images, static libbpf and frozen native
> header archive named in `run.py`:

Recorded command/input/tool observations:

- `proto-percpu-gs-origin-20261011/landed/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct 10 19:09:32 UTC 2026
- `proto-percpu-gs-origin-20261011/typing-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-percpu-gs-origin-20261011/bounds/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct 10 19:09:32 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-percpu-gs-origin-20261011/publication-analysis.md.gz`: Oops, BUG or watchdog failure. Recorded module and loader commands return zero. No failed
- `proto-percpu-gs-origin-20261011/publication-implementation.md.gz`: | U | assistant (assistant model) | Effect rules, core first; owns per-CPU and memory model. Generic typed-store rule pushed in kernel 094d11884; named write sets bind to final function records. [Compiler-to-loader tables](../archive/experiments/u-imports/load-authority-20261011.md) now feed new WK L1 source runs; focused replay keeps all unsafe stores rejected, with 64/64 read and insertion matches. Whole-image delta pending. Shared non-null and construction/publication proofs continue conservatively, no operator wait or inserted source checks. | [Landed rule and KVM matrix/CSVs](../archive/experiments/u-imports/typed-store-landing-20261010.md): 12 admit
- `proto-percpu-gs-origin-20261011/publication-analysis.md.gz`: restoration pass. Each sample retains preempt count 1. `native.csv` contains
- `proto-percpu-gs-origin-20261011/publication-analysis.md.gz`: | Control | Slots | Verdict | Terminal reason |
- `proto-percpu-gs-origin-20261011/publication-analysis.md.gz`: | Template + loaded scalar delta | 10 | Reject, EINVAL | Unbounded arithmetic on `percpu_ptr_` |
- `proto-percpu-gs-origin-20261011/native/kernel.log.gz`: [    1.843863] busybox (71) used greatest stack depth: 13808 bytes left
- `proto-percpu-gs-origin-20261011/native/kernel.log.gz`: [    1.953360] PX_GS_RESULT cases=64 cpus=4 rdgsbase_reads=64 failures=0 affinity_restore=0
- `proto-percpu-gs-origin-20261011/native/kernel.log.gz`: [    1.953674] busybox (74) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 73 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-gs-origin-20261011/publication-summary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-gs-origin-20261011/publication-native.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-gs-origin-20261011/publication-guests.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-percpu-gs-origin-20261011.tar.gz.001.csv](proto-percpu-gs-origin-20261011.tar.gz.001.csv).

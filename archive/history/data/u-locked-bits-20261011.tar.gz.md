# u-locked-bits-20261011.tar.gz

Recorded 2026-10-10 from `results/u-locked-bits-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/locked-bits-20261011.md](../../archive/experiments/u-imports/locked-bits-20261011.md):

> Raw: `results/u-locked-bits-20261011/`, compressed. Final `r3-state/` matrix:
> **10 valid admissions, 2 privileged stock diagnostic admissions, 8 refusals**;
> typed kernel-object cases are load-only. Both scratch executions use initialized
> private stack memory. The first uninitialized-read expectation was wrong:
> CAP_PERFMON stock reads also admit; neither indeterminate read was executed.
> Before repair both the existing local OR and new LOCK OR exposed inconsistent
> r3 state. Both now clear r3 in proof and native code; all 20 controls pass.
> One earlier attempt lacked sysfs/BTF. Selected standalone canonical loads fail
> libbpf resolution of real callees; no substitutes or body verdicts. WK retains
> the complete closure obligation. Sequential valid effects and decoded LOCK
> instructions do not constitute a concurrency or lifetime proof.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-locked-bits-20261011/diagnostics/matrix-build.log.gz`: tests/typed-kernel-memory/locked_bits.cpp:51:68: error: use of undeclared identifier 'BPF_F_EBPFOS_COMPONENT'
- `u-locked-bits-20261011/diagnostics/matrix-build.log.gz`: tests/typed-kernel-memory/locked_bits.cpp:53:7: error: no member named 'ebpfos_field_accesses' in 'bpf_attr'
- `u-locked-bits-20261011/diagnostics/matrix-build.log.gz`: tests/typed-kernel-memory/locked_bits.cpp:53:60: error: no member named 'ebpfos_field_access_cnt' in 'bpf_attr'
- `u-locked-bits-20261011/scratch-local-before-sysfs/matrix.txt.gz`: BITS_CASE name=outside_stack admitted=0 expected=0 errno=13 executed=0
- `u-locked-bits-20261011/scratch-local-before-sysfs/matrix.txt.gz`: BITS_CASE name=scratch_native admitted=1 expected=1 errno=0 executed=0
- `u-locked-bits-20261011/scratch-local-before-sysfs/matrix.txt.gz`: BITS_CASE name=scratch_native_local admitted=1 expected=1 errno=0 executed=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 891 regular files and read 299 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-locked-bits-20261011.tar.gz.001.csv](u-locked-bits-20261011.tar.gz.001.csv).

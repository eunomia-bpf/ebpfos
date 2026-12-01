# v-cut-denied-fallback-20261004.tar.gz

Recorded 2026-10-10 from `results/v-cut-denied-fallback-20261004.tar.gz`. Run date 2026-10-04 (name); workstream V; stored allocation 559,828,992 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> I tested a generic feedback-driven split rule: when a native import was
> denied by the stock verifier, keep its linked-IR body in the caller's BPF
> unit. The 221 names are extracted from guest errors, never hand selected.
> This leaves the source body and stock verifier intact. The first 322-root
> trial compiled 178 objects and admitted 36 in four-CPU KVM, versus 322
> objects and zero admissions for those roots in the original cut. The broad
> fallback made 110 roots stop at an unmapped x86 operation in a retained
> callee. Its raw run is archived at
> `results/v-cut-denied-fallback-20261004/pilot322.tar.gz`.

Recorded command/input/tool observations:

- `v-cut-denied-fallback-20261004/round2-nine/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-cut-denied-fallback-20261004/round2-nine/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-cut-denied-fallback-20261004/round2-nine/work/13542/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-cut-denied-fallback-20261004/round2-nine/work/13542/optimized.bc -o /workspaces/repository/results/v-cut-denied-fallback-20261004/round2-nine/objects/13542.o

Observed results (source statements, including failed attempts):

- `v-cut-denied-fallback-20261004/round2-nine/guests/0/guest.log`: libbpf: object '4462__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `v-cut-denied-fallback-20261004/round2-nine/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-cut-denied-fallback-20261004/round2-nine/whole-forms.tsv`: rows=53395
- `v-cut-denied-fallback-20261004/round2-nine/whole-forms.tsv`: counts.kind.module_asm=16233
- `v-cut-denied-fallback-20261004/round2-nine/whole-forms.tsv`: counts.kind.asm=32547
- `v-cut-denied-fallback-20261004/full1031/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `v-cut-denied-fallback-20261004/full1031/native-btf-functions.txt`: tracefs_failed_creating
- `v-cut-denied-fallback-20261004/full1031/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 84,884 observation/field/table rows from 268 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24,537 regular files and read 22,110 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [v-cut-denied-fallback-20261004.tar.gz.001.csv](v-cut-denied-fallback-20261004.tar.gz.001.csv), [v-cut-denied-fallback-20261004.tar.gz.002.csv](v-cut-denied-fallback-20261004.tar.gz.002.csv), [v-cut-denied-fallback-20261004.tar.gz.003.csv](v-cut-denied-fallback-20261004.tar.gz.003.csv), [v-cut-denied-fallback-20261004.tar.gz.004.csv](v-cut-denied-fallback-20261004.tar.gz.004.csv), [v-cut-denied-fallback-20261004.tar.gz.005.csv](v-cut-denied-fallback-20261004.tar.gz.005.csv), [v-cut-denied-fallback-20261004.tar.gz.006.csv](v-cut-denied-fallback-20261004.tar.gz.006.csv), [v-cut-denied-fallback-20261004.tar.gz.007.csv](v-cut-denied-fallback-20261004.tar.gz.007.csv), [v-cut-denied-fallback-20261004.tar.gz.008.csv](v-cut-denied-fallback-20261004.tar.gz.008.csv), [v-cut-denied-fallback-20261004.tar.gz.009.csv](v-cut-denied-fallback-20261004.tar.gz.009.csv), [v-cut-denied-fallback-20261004.tar.gz.010.csv](v-cut-denied-fallback-20261004.tar.gz.010.csv), [v-cut-denied-fallback-20261004.tar.gz.011.csv](v-cut-denied-fallback-20261004.tar.gz.011.csv).

# v-tsc-image-20261003.tar.gz

Recorded 2026-10-10 from `results/v-tsc-image-20261003.tar.gz`. Run date 2026-10-03 (name); workstream V; stored allocation 3,870,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> I tested a pointer-type first failure on a new matching-image BusyBox trace
> after the pinned 999-function image proved too old to contain the existing
> non-sleeping `bpf_ebpfos_x86_rdtsc` KOperation. An isolated Linux 7.1.8 image
> from kernel `0e7d46a0a` and its linked Clang/LLVM 18.1.3 IR have SHA-256
> `476ab1d55e4df2bceebd6364ddeaa8d8af75f4160ebfdec549e0dc2e0d8ea4f8`
> and `8a6aa8e33cbc4af681b24d599541ce284fd4670d20fd44ba17849405f9db2b4a`.
> The real four-vCPU KVM trace in `results/v-tsc-image-20261003/trace/` has
> **989 exact BusyBox-executed function joins**, 105,919 entries, and no dropped
> events. This is a different cohort from the frozen 999-function canonical
> image, so its counts are not a continuation of that baseline.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-tsc-image-20261003/trace/executed-functions.tsv`: counts.first_failure.=989
- `v-tsc-image-20261003/trace/executed-functions.tsv`: outcomes[0].first_failure=
- `v-tsc-image-20261003/inventory/functions.tsv`: rows=20879
- `v-tsc-image-20261003/inventory/functions.tsv`: numeric.internal_calls.count=20879
- `v-tsc-image-20261003/inventory/functions.tsv`: numeric.donor_calls.count=20879
- `v-tsc-image-20261003/trace-join.md`: | Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |
- `v-tsc-image-20261003.tar.gz:artifact-counts`: regular_files=14
- `v-tsc-image-20261003.tar.gz:artifact-counts`: member_bytes=19411731

The extract contains 11,966 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-tsc-image-20261003.tar.gz.001.csv](v-tsc-image-20261003.tar.gz.001.csv), [v-tsc-image-20261003.tar.gz.002.csv](v-tsc-image-20261003.tar.gz.002.csv).

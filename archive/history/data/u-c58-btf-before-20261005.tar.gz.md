# u-c58-btf-before-20261005.tar.gz

Recorded 2026-10-10 from `results/u-c58-btf-before-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 49,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/DEFINITION-RECORDS.md](../../archive/experiments/u-imports/DEFINITION-RECORDS.md):

> Raw builds, per-function stock load diagnostics, and guest summaries:
> `results/u-c58-btf-before-20261005/`,
> `results/u-c58-btf-after-20261005/`, and
> `results/u-c58-btf-outer-20261005/`. The KVM loader only attempted stock
> FENTRY load; no binding or composed call ran in this selected round.
> The latest completed full 5ed round remains 730 compiled, 12 admitted and
> 11 running; the current a306 canonical cohort has no completed matching-source
> end-to-end round, so this selected c58 result is not a full-cohort delta.

Recorded command/input/tool observations:

- `u-c58-btf-before-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 09:53:14 UTC 2026
- `u-c58-btf-before-20261005/14562-5.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-c58-route/compiler/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/u-next-btf/work/functions/14562/4.bc -o /workspaces/repository/.build/u-next-btf/work/functions/14562/5.bc
- `u-c58-btf-before-20261005/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 09:53:14 UTC 2026

Observed results (source statements, including failed attempts):

- `u-c58-btf-before-20261005/14562-5.log`: LLVM ERROR: missing native address for indirect target: btf_field_cmp.10642
- `u-c58-btf-before-20261005/guest.log`: PROGRAM ebpfos_program FAIL fd=-2
- `u-c58-btf-before-20261005/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-c58-btf-before-20261005/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-c58-btf-before-20261005/build.tsv`: outcomes[8].reason=
- `u-c58-btf-before-20261005.tar.gz:artifact-counts`: regular_files=325
- `u-c58-btf-before-20261005.tar.gz:artifact-counts`: member_bytes=618261

The extract contains 10,511 observation/field/table rows from 31 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 325 regular files and read 175 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-c58-btf-before-20261005.tar.gz.001.csv](u-c58-btf-before-20261005.tar.gz.001.csv), [u-c58-btf-before-20261005.tar.gz.002.csv](u-c58-btf-before-20261005.tar.gz.002.csv).

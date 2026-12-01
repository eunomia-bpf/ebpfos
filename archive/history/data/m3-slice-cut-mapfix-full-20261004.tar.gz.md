# m3-slice-cut-mapfix-full-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-slice-cut-mapfix-full-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M3; stored allocation 3,936,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/MAP-SECTION.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/MAP-SECTION.md):

> Paired real four-vCPU KVM runs on matching image SHA-256 `bb026ece43b5`
> used the same 16 BusyBox pipe-write slice functions and a frozen diagnostic
> snapshot of U's still-uncommitted native-callee closure cut. Both arms emitted
> **10/16 BPF objects and admitted 3/16 on the stock verifier (+0/+0)**. Six
> functions advanced from `libbpf_open_failed` to verifier inspection:
> `ksys_write`, `fdget_pos`, `fdget`, `kill_fasync`, `prep_new_page`, and
> `__wake_up_common_lock`. Raw coverage and guest logs:
> `results/m3-slice-cut-control-full-20261004/` and
> `results/m3-slice-cut-mapfix-full-20261004/`.

Recorded command/input/tool observations:

- `m3-slice-cut-mapfix-full-20261004/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 05:57:58 UTC 2026
- `m3-slice-cut-mapfix-full-20261004/work/12707/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-slice-cut-mapfix-full-20261004/work/12707/irq.bc -o /workspaces/repository/results/m3-slice-cut-mapfix-full-20261004/objects/12707.o
- `m3-slice-cut-mapfix-full-20261004/work/4763/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-slice-cut-mapfix-full-20261004/work/4763/callbacks.bc -o /workspaces/repository/results/m3-slice-cut-mapfix-full-20261004/objects/4763.o

Observed results (source statements, including failed attempts):

- `m3-slice-cut-mapfix-full-20261004/guests/0/guest.log`: libbpf: object '4762__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m3-slice-cut-mapfix-full-20261004/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m3-slice-cut-mapfix-full-20261004/inventory/functions.tsv`: rows=20802
- `m3-slice-cut-mapfix-full-20261004/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `m3-slice-cut-mapfix-full-20261004/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `m3-slice-cut-mapfix-full-20261004.tar.gz:artifact-counts`: member_bytes=15595129
- `m3-slice-cut-mapfix-full-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=12
- `m3-slice-cut-mapfix-full-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10

The extract contains 17,893 observation/field/table rows from 17 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 352 regular files and read 312 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-slice-cut-mapfix-full-20261004.tar.gz.001.csv](m3-slice-cut-mapfix-full-20261004.tar.gz.001.csv), [m3-slice-cut-mapfix-full-20261004.tar.gz.002.csv](m3-slice-cut-mapfix-full-20261004.tar.gz.002.csv).

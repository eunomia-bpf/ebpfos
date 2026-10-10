# m3-slice-p-gsxadd-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-slice-p-gsxadd-20261004.tar.gz`. Run date 2026-10-04 (name); lane M3; stored allocation 3,395,584 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/MAP-SECTION.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/MAP-SECTION.md):

> The committed-closure baseline remains **4/16 compiled, 3/16 admitted**
> (`results/m3-slice-p-gsxadd-20261004/`). The diagnostic cut accounts for
> the extra six objects; this map repair accounts only for reaching the stock
> verifier. `ksys_write` is rejected because the native `fdget_pos` import
> returns a `STRUCT`, unsupported by the verifier. Synthetic-entry admission
> and arena isolation do not establish composed execution or verification of
> the whole BusyBox path.

Recorded command/input/tool observations:

- `m3-slice-p-gsxadd-20261004/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 05:57:58 UTC 2026
- `m3-slice-p-gsxadd-20261004/work/4763/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-slice-p-gsxadd-20261004/work/4763/callbacks.bc -o /workspaces/repository/results/m3-slice-p-gsxadd-20261004/objects/4763.o
- `m3-slice-p-gsxadd-20261004/work/5044/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-slice-p-gsxadd-20261004/work/5044/irq.bc -o /workspaces/repository/results/m3-slice-p-gsxadd-20261004/objects/5044.o

Observed results (source statements, including failed attempts):

- `m3-slice-p-gsxadd-20261004/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-slice-p-gsxadd-20261004/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-slice-p-gsxadd-20261004/inventory/functions.tsv`: rows=20802
- `m3-slice-p-gsxadd-20261004/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `m3-slice-p-gsxadd-20261004/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `m3-slice-p-gsxadd-20261004/machine-table.tsv`: counts.call_kind.call=563
- `m3-slice-p-gsxadd-20261004/machine-table.tsv`: counts.call_kind.callbr=11
- `m3-slice-p-gsxadd-20261004/machine-table.tsv`: counts.call_kind.module=384

The extract contains 13,514 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 205 regular files and read 169 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [m3-slice-p-gsxadd-20261004.tar.gz.001.csv](m3-slice-p-gsxadd-20261004.tar.gz.001.csv), [m3-slice-p-gsxadd-20261004.tar.gz.002.csv](m3-slice-p-gsxadd-20261004.tar.gz.002.csv).

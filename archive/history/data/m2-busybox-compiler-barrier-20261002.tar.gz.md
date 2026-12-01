# m2-busybox-compiler-barrier-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m2-busybox-compiler-barrier-20261002.tar.gz.header-audit.csv](m2-busybox-compiler-barrier-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m2-busybox-compiler-barrier-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 18,247,680 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/compiler-barrier-round.md](../../../experiments/m2-busybox-set/compiler-barrier-round.md):

> Raw coverage, source snapshots, BPF objects, and guest logs:
> `results/m2-busybox-compiler-barrier-20261002/full/`. The paired control is
> `results/m2-busybox-percpu-dec-20261002/full/`. Disposable split IR, most
> per-unit logs, and guest initramfs copies were removed. Synthetic-entry load
> admission is not live execution; arena compat isolation is not verification.

From [experiments/m2-busybox-set/constant-table-round.md](../../../experiments/m2-busybox-set/constant-table-round.md):

> Raw coverage, source snapshots, object, and guest logs:
> `results/m2-busybox-const-tables-20261002/full/`. Paired control:
> `results/m2-busybox-compiler-barrier-20261002/full/`. Disposable split IR,
> most per-unit logs, and guest initramfs copies were removed. Synthetic-entry
> load admission is not live execution; arena compat isolation is not
> verification.

Recorded command/input/tool observations:

- `m2-busybox-compiler-barrier-20261002/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-compiler-barrier-20261002/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-compiler-barrier-20261002/full/work/13168/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/work/13168/abi.bc -o /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/objects/13168.o
- `m2-busybox-compiler-barrier-20261002/full/work/5887/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/work/5887/abi.bc -o /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/objects/5887.o
- `m2-busybox-compiler-barrier-20261002/full/work/13502/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/work/13502/abi.bc -o /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/objects/13502.o
- `m2-busybox-compiler-barrier-20261002/full/work/13399/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/work/13399/abi.bc -o /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/objects/13399.o
- `m2-busybox-compiler-barrier-20261002/full/work/6452/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/work/6452/abi.bc -o /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/objects/6452.o
- `m2-busybox-compiler-barrier-20261002/full/work/6439/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/work/6439/abi.bc -o /workspaces/repository/results/m2-busybox-compiler-barrier-20261002/full/objects/6439.o

Observed results (source statements, including failed attempts):

- `m2-busybox-compiler-barrier-20261002/full/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-compiler-barrier-20261002/full/guests/1/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-compiler-barrier-20261002/full/work/13168/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-compiler-barrier-20261002/full/work/5887/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-compiler-barrier-20261002/full/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-compiler-barrier-20261002/full/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-compiler-barrier-20261002/full/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-compiler-barrier-20261002/full/preflight.tsv`: counts.reason_id.12445=708
- `m2-busybox-compiler-barrier-20261002/full/preflight.tsv`: counts.reason_id.3=1
- `m2-busybox-compiler-barrier-20261002/full/preflight.tsv`: counts.reason_id.4=1
- `m2-busybox-compiler-barrier-20261002/full/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-compiler-barrier-20261002/full/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-compiler-barrier-20261002/full/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-compiler-barrier-20261002/full/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-compiler-barrier-20261002/full/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-compiler-barrier-20261002/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 12,649 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 257 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-compiler-barrier-20261002.tar.gz.key-001.csv](m2-busybox-compiler-barrier-20261002.tar.gz.key-001.csv), [m2-busybox-compiler-barrier-20261002.tar.gz.key-002.csv](m2-busybox-compiler-barrier-20261002.tar.gz.key-002.csv).

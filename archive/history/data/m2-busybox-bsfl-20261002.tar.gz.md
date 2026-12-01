# m2-busybox-bsfl-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m2-busybox-bsfl-20261002.tar.gz.header-audit.csv](m2-busybox-bsfl-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m2-busybox-bsfl-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 10,911,744 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/bsfl-round.md](../../../experiments/m2-busybox-set/bsfl-round.md):

> Raw classifier rows, compiler outputs, and a completed four-vCPU KVM verifier
> batch are under `results/m2-busybox-bsfl-20261002/`. The guest image SHA-256 is
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
> The verifier result is synthetic-entry load admission, not live execution;
> arena compat provides isolation, not verification.

Recorded command/input/tool observations:

- `m2-busybox-bsfl-20261002/subset/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-bsfl-20261002/subset/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m2-bsfl-trial/subset/work/6345/abi.bc -o /tmp/m2-bsfl-trial/subset/objects/6345.o
- `m2-busybox-bsfl-20261002/subset/work/6346/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m2-bsfl-trial/subset/work/6346/abi.bc -o /tmp/m2-bsfl-trial/subset/objects/6346.o
- `m2-busybox-bsfl-20261002/subset/work/6343/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m2-bsfl-trial/subset/work/6343/abi.bc -o /tmp/m2-bsfl-trial/subset/objects/6343.o

Observed results (source statements, including failed attempts):

- `m2-busybox-bsfl-20261002/subset/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-bsfl-20261002/subset/work/6346/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-bsfl-20261002/subset/work/6343/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-bsfl-20261002/subset/coverage.tsv`: counts.first_failure.verifier_invalid_access=2
- `m2-busybox-bsfl-20261002/subset/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-bsfl-20261002/subset/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-bsfl-20261002/subset/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-bsfl-20261002/subset/preflight.tsv`: counts.reason_id.12445=719
- `m2-busybox-bsfl-20261002/subset/preflight.tsv`: counts.reason_id.3=1
- `m2-busybox-bsfl-20261002/subset/preflight.tsv`: counts.reason_id.4=1
- `m2-busybox-bsfl-20261002/frontier/generator/lowering-table.tsv`: counts.kind.asm=572
- `m2-busybox-bsfl-20261002/frontier/generator/lowering-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-bsfl-20261002/frontier/generator/lowering-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-bsfl-20261002/frontier/generator/lowering-table.tsv`: counts.call_kind.call=563
- `m2-busybox-bsfl-20261002/frontier/generator/lowering-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-bsfl-20261002/frontier/generator/lowering-table.tsv`: counts.call_kind.module=384

The extract contains 24,487 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 96 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-bsfl-20261002.tar.gz.key-001.csv](m2-busybox-bsfl-20261002.tar.gz.key-001.csv), [m2-busybox-bsfl-20261002.tar.gz.key-002.csv](m2-busybox-bsfl-20261002.tar.gz.key-002.csv), [m2-busybox-bsfl-20261002.tar.gz.key-003.csv](m2-busybox-bsfl-20261002.tar.gz.key-003.csv).

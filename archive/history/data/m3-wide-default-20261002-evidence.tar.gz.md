# m3-wide-default-20261002-evidence.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-wide-default-20261002-evidence.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 401,408 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/wide-shift-round.md](../../../experiments/m2-busybox-set/wide-shift-round.md):

> | Same-image set | BPF compiled | Stock-verifier admitted |
> | --- | ---: | ---: |
> | Prior wide-comparison run (`results/m3-wide-default-20261002-evidence/`) | 123 | 17 |
> | This run (`results/m2-busybox-wide-shift-20261002/full/`) | 123 | 17 |
> | **Change** | **0** | **0** |

Recorded command/input/tool observations:

- `m3-wide-default-20261002-evidence/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-wide-default-20261002-evidence/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-wide-default-20261002-evidence/4450/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-wide-default-20261002/work/4450/abi.bc -o /workspaces/repository/results/m3-wide-default-20261002/objects/4450.o

Observed results (source statements, including failed attempts):

- `m3-wide-default-20261002-evidence/control-coverage.tsv`: counts.first_failure.unmapped_x86_operation=882
- `m3-wide-default-20261002-evidence/control-coverage.tsv`: counts.first_failure.unresolved_external_btf=20
- `m3-wide-default-20261002-evidence/control-coverage.tsv`: counts.first_failure.verifier_invalid_access=60
- `m3-wide-default-20261002-evidence/control-coverage.tsv`: counts.first_failure.libbpf_load_failed=1
- `m3-wide-default-20261002-evidence/control-coverage.tsv`: counts.first_failure.=17
- `m3-wide-default-20261002-evidence/control-coverage.tsv`: counts.first_failure.unmapped_inline_asm=9
- `m3-wide-default-20261002-evidence/machine-table.tsv`: counts.call_kind.call=563
- `m3-wide-default-20261002-evidence/machine-table.tsv`: counts.call_kind.callbr=11
- `m3-wide-default-20261002-evidence/machine-table.tsv`: counts.call_kind.module=384
- `m3-wide-default-20261002-evidence/4450/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-wide-default-20261002-evidence/4450/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/m3-wide-default-20261002/work/4450/abi.bc'.
- `m3-wide-default-20261002-evidence/4450/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@vruntime_eligible'

The extract contains 12,185 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 25 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-wide-default-20261002-evidence.tar.gz.key-001.csv](m3-wide-default-20261002-evidence.tar.gz.key-001.csv), [m3-wide-default-20261002-evidence.tar.gz.key-002.csv](m3-wide-default-20261002-evidence.tar.gz.key-002.csv).

# r-dual-pointer-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-dual-pointer-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 983,040 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dual-pointer-current.md](../../../docs/history/runtime-before-end-state/dual-pointer-current.md):

> Raw coverage, selection, compiler logs, compressed guest consoles, and the
> one-function integration run are in `results/r-dual-pointer-20261003/`.
> These are load admissions of copied bodies, not attached or composed
> BusyBox execution. Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `r-dual-pointer-20261003/integration/guest.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `r-dual-pointer-20261003/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/3551/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/3551.o
- `r-dual-pointer-20261003/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/6345/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/6345.o
- `r-dual-pointer-20261003/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/3162/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/3162.o
- `r-dual-pointer-20261003/work/11525/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/11525/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/11525.o
- `r-dual-pointer-20261003/work/11526/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/11526/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/11526.o
- `r-dual-pointer-20261003/work/10640/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/10640/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/10640.o
- `r-dual-pointer-20261003/work/11549/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-typed/pilot/work/11549/irq.bc -o /workspaces/repository/.build/r-typed/pilot/objects/11549.o

Observed results (source statements, including failed attempts):

- `r-dual-pointer-20261003/integration/guest.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-dual-pointer-20261003/integration/guest.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-dual-pointer-20261003/integration/guest.log.gz`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `r-dual-pointer-20261003/integration/guest.log.gz`: PROGRAM f_probe_entry FAIL fd=-2
- `r-dual-pointer-20261003/integration/guest.log.gz`: Command line: console=ttyS0 init=/init panic=-1
- `r-dual-pointer-20261003/integration/guest.log.gz`: Kernel command line: console=ttyS0 init=/init panic=-1
- `r-dual-pointer-20261003/integration/guest.log.gz`: processed 87 insns (limit 1000000) max_states_per_insn 0 total_states 6 peak_states 6 mark_read 0
- `r-dual-pointer-20261003/candidate-coverage.tsv`: counts.first_failure.verifier_pointer_type=39
- `r-dual-pointer-20261003/candidate-coverage.tsv`: counts.first_failure.verifier_invalid_access=37
- `r-dual-pointer-20261003/candidate-coverage.tsv`: counts.first_failure.=1
- `r-dual-pointer-20261003/candidate-coverage.tsv`: numeric.internal_calls.count=77
- `r-dual-pointer-20261003/candidate-coverage.tsv`: numeric.donor_calls.count=77
- `r-dual-pointer-20261003/candidate-coverage.tsv`: numeric.indirect_calls.count=77

The extract contains 36,366 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,113 regular files and read 1,109 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-dual-pointer-20261003/guests/0/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- r-dual-pointer-20261003/guests/1/guest.log.gz: decompressed text exceeds 2000000 bytes bytes of text not read

CSV extracts: [r-dual-pointer-20261003.tar.gz.key-001.csv](r-dual-pointer-20261003.tar.gz.key-001.csv), [r-dual-pointer-20261003.tar.gz.key-002.csv](r-dual-pointer-20261003.tar.gz.key-002.csv), [r-dual-pointer-20261003.tar.gz.key-003.csv](r-dual-pointer-20261003.tar.gz.key-003.csv), [r-dual-pointer-20261003.tar.gz.key-004.csv](r-dual-pointer-20261003.tar.gz.key-004.csv).

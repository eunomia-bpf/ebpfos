# r-dynamic-memset-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-dynamic-memset-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 94,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dual-pointer-current.md](../../../docs/history/runtime-before-end-state/dual-pointer-current.md):

> All 77 retries emitted BPF and were loaded in two real four-vCPU KVM guests;
> both reached `F_GUEST_END` (40 and 37 cases). `can_vma_merge_right` was the
> only new admission. The other 922 rows and earlier admissions were retained
> from `results/r-dynamic-memset-20261003/coverage.tsv`, yielding the combined
> 999-row table. The image SHA-256 is
> `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
> Compiler: Ubuntu LLVM 18.1.3. The stock kernel verifier and its limits were
> unchanged. A separate one-function KVM run through the runner's new `dual`
> mode admitted the same function; its object SHA-256 matched the cohort object
> (`5319b7e159dd0e581846631efcfab6441443a50ec7b3d452541493cd7d815eb4`).

From [docs/history/runtime-before-end-state/dynamic-memset-metric.md](../../../docs/history/runtime-before-end-state/dynamic-memset-metric.md):

> Raw paired and combined coverage, compiler logs, compressed KVM consoles,
> host fixture, and counts: `results/r-dynamic-memset-20261003/`.

Recorded command/input/tool observations:

- `r-dynamic-memset-20261003/control-guest.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `r-dynamic-memset-20261003/candidate/work/12526/codegen-memset.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/12526/memset.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/12526.o
- `r-dynamic-memset-20261003/candidate/work/12526/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/12526/irq.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/12526.o
- `r-dynamic-memset-20261003/candidate/work/12676/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/12676/irq.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/12676.o
- `r-dynamic-memset-20261003/candidate/work/14059/codegen-memset.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/14059/memset.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/14059.o
- `r-dynamic-memset-20261003/candidate/work/14059/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/14059/irq.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/14059.o
- `r-dynamic-memset-20261003/candidate/work/14060/codegen-memset.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/14060/memset.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/14060.o
- `r-dynamic-memset-20261003/candidate/work/14060/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-memset/pilot/candidate/work/14060/irq.bc -o /workspaces/repository/.build/r-memset/pilot/candidate/objects/14060.o

Observed results (source statements, including failed attempts):

- `r-dynamic-memset-20261003/control-coverage.tsv`: counts.first_failure.builtin_memcpy=5
- `r-dynamic-memset-20261003/control-coverage.tsv`: counts.first_failure.=1
- `r-dynamic-memset-20261003/control-guest.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-dynamic-memset-20261003/control-guest.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-dynamic-memset-20261003/control-coverage.tsv`: numeric.internal_calls.count=6
- `r-dynamic-memset-20261003/control-coverage.tsv`: numeric.donor_calls.count=6
- `r-dynamic-memset-20261003/control-coverage.tsv`: numeric.indirect_calls.count=6
- `r-dynamic-memset-20261003/control-guest.log.gz`: Command line: console=ttyS0 init=/init panic=-1
- `r-dynamic-memset-20261003/control/work/14061/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@_raw_spin_lock'
- `r-dynamic-memset-20261003/control/work/14061/codegen-asm.log`: error: /workspaces/repository/kernel/fs/d_path.c:51:3: in function prepend i1 (ptr, ptr, i32): A call to built-in function 'memset' is not supported.
- `r-dynamic-memset-20261003/control/work/14062/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-dynamic-memset-20261003/control/work/14062/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/r-memset/pilot/control/work/14062/irq.bc'.
- `r-dynamic-memset-20261003/control/work/14062/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@_raw_spin_lock'
- `r-dynamic-memset-20261003/control/work/14062/codegen-asm.log`: error: /workspaces/repository/kernel/fs/d_path.c:51:3: in function prepend i1 (ptr, ptr, i32): A call to built-in function 'memset' is not supported.

The extract contains 34,544 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 186 regular files and read 184 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-dynamic-memset-20261003.tar.gz.key-001.csv](r-dynamic-memset-20261003.tar.gz.key-001.csv), [r-dynamic-memset-20261003.tar.gz.key-002.csv](r-dynamic-memset-20261003.tar.gz.key-002.csv), [r-dynamic-memset-20261003.tar.gz.key-003.csv](r-dynamic-memset-20261003.tar.gz.key-003.csv), [r-dynamic-memset-20261003.tar.gz.key-004.csv](r-dynamic-memset-20261003.tar.gz.key-004.csv).

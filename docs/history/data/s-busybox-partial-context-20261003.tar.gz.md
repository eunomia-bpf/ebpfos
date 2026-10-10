# s-busybox-partial-context-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-partial-context-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 4,210,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Host regressions cover preserved fitting graphs, opaque leaves at exhausted
> keys, real nested children, genuinely insufficient keys, scalar-only wide
> objects and oversized typed objects. Every source body stays unchanged.
> Existing committed graph, pointer-select, field and required-input tests
> pass. A preceding partial-constant inference trial passed host checks but
> its focused KVM pair was **12/9 → 12/9**; that rule was removed. Its raw
> evidence is `results/s-busybox-partial-context-20261003/`.

Recorded command/input/tool observations:

- `s-busybox-partial-context-20261003/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-partial-context-20261003/control-shared/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-partial-context-20261003/control-shared/work/12217/abi.bc -o /workspaces/repository/results/s-busybox-partial-context-20261003/control-shared/objects/12217.o
- `s-busybox-partial-context-20261003/control-shared/work/12139/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-partial-context-20261003/control-shared/work/12139/abi.bc -o /workspaces/repository/results/s-busybox-partial-context-20261003/control-shared/objects/12139.o

Observed results (source statements, including failed attempts):

- `s-busybox-partial-context-20261003/control-shared/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `s-busybox-partial-context-20261003/control-shared/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `s-busybox-partial-context-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `s-busybox-partial-context-20261003/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=12
- `s-busybox-partial-context-20261003/pilot.log`: DONE control-shared compiled= 12 verified= 9
- `s-busybox-partial-context-20261003/pilot.log`: DONE candidate-shared compiled= 12 verified= 9

The extract contains 1,065 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 418 regular files and read 386 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-partial-context-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [s-busybox-partial-context-20261003.tar.gz.001.csv](s-busybox-partial-context-20261003.tar.gz.001.csv).

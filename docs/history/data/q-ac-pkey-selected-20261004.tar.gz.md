# q-ac-pkey-selected-20261004.tar.gz

Recorded 2026-10-10 from `results/q-ac-pkey-selected-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 11,284,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Three matching-image cuts exposed the remaining hub failures. The
> `switch_mm_irqs_off` cut lowered five sites and left six unmapped; codegen
> failed on `mov r8,%cr3` (0/1 objects, no verifier run). The two access-control
> roots also produced 0/2 objects: `handle_mm_fault` hit unsupported memcpy and
> named-register failures, while `arch_set_user_pkey_access` hit a WRPKRU
> `{ax}` constraint. Raw outputs are in
> `results/q-switch-mm-selected-20261004/run/` and
> `results/q-ac-pkey-selected-20261004/two-roots-coverage.tsv`.

Recorded command/input/tool observations:

- `q-ac-pkey-selected-20261004/invpcid-capability-command.txt`: qemu-system-x86_64 -enable-kvm -cpu host,+invpcid -smp 4 -m 128M -S -display none -nodefaults -monitor none -serial none
- `q-ac-pkey-selected-20261004/run/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-ac-pkey-selected-20261004/run/work/1404/codegen-unoptimized.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-ac-pkey-selected-20261004/run/work/1404/inline.bc -o /workspaces/repository/results/q-ac-pkey-selected-20261004/run/objects/1404.o

Observed results (source statements, including failed attempts):

- `q-ac-pkey-selected-20261004/arch-before-coverage.tsv`: counts.first_failure.llvm_error=1
- `q-ac-pkey-selected-20261004/two-roots-coverage.tsv`: counts.first_failure.llvm_error=1
- `q-ac-pkey-selected-20261004/arch-before-coverage.tsv`: rows=1
- `q-ac-pkey-selected-20261004/arch-before-coverage.tsv`: numeric.internal_calls.count=1
- `q-ac-pkey-selected-20261004/two-roots-driver.log`: total=2 bpf=0 verified=0
- `q-ac-pkey-selected-20261004/driver.log`: guest=1 verified=1
- `q-ac-pkey-selected-20261004/driver.log`: total=1 bpf=1 verified=1

The extract contains 13,198 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 138 regular files and read 89 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [q-ac-pkey-selected-20261004.tar.gz.001.csv](q-ac-pkey-selected-20261004.tar.gz.001.csv), [q-ac-pkey-selected-20261004.tar.gz.002.csv](q-ac-pkey-selected-20261004.tar.gz.002.csv).

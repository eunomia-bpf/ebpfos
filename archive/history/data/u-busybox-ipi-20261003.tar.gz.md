# u-busybox-ipi-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-ipi-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 283,824,128 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The selection is exactly the 990 names traced during the BusyBox workload in
> `results/u-busybox-ipi-20261003/trace-final/executed-functions.tsv`.
> The trace, compilation IR and all load guests use image SHA-256
> `6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`.
> This is the newer set, not the older 1,021-name trace from another image.
> Compiler: Ubuntu Clang/LLVM 18.1.3. Guest: Linux 7.1.8, real KVM,
> `-enable-kvm -cpu host -smp 4`, stock verifier and its upstream budget.

Recorded command/input/tool observations:

- `u-busybox-ipi-20261003/candidate-two/guests/0/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 04:11:36 UTC 2026
- `u-busybox-ipi-20261003/candidate-two/work/2080/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-ipi-20261003/candidate-two/work/2080/abi.bc -o /workspaces/repository/results/u-busybox-ipi-20261003/candidate-two/objects/2080.o
- `u-busybox-ipi-20261003/candidate-two/work/2081/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-ipi-20261003/candidate-two/work/2081/abi.bc -o /workspaces/repository/results/u-busybox-ipi-20261003/candidate-two/objects/2081.o

Observed results (source statements, including failed attempts):

- `u-busybox-ipi-20261003/candidate-two/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-ipi-20261003/candidate-two/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-ipi-20261003/candidate-two/whole-forms.tsv`: counts.kind.module_asm=15464
- `u-busybox-ipi-20261003/candidate-two/whole-forms.tsv`: counts.kind.asm=32504
- `u-busybox-ipi-20261003/candidate-two/whole-forms.tsv`: counts.kind.intrinsic=4611
- `u-busybox-ipi-20261003/candidate-two-btf/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-ipi-20261003/candidate-two-btf/machine-table.tsv`: counts.call_kind.module=384
- `u-busybox-ipi-20261003/prejoin.md`: | Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |

The extract contains 130,936 observation/field/table rows from 265 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,730 regular files and read 7,529 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-ipi-20261003.tar.gz.001.csv](u-busybox-ipi-20261003.tar.gz.001.csv), [u-busybox-ipi-20261003.tar.gz.002.csv](u-busybox-ipi-20261003.tar.gz.002.csv), [u-busybox-ipi-20261003.tar.gz.003.csv](u-busybox-ipi-20261003.tar.gz.003.csv), [u-busybox-ipi-20261003.tar.gz.004.csv](u-busybox-ipi-20261003.tar.gz.004.csv), [u-busybox-ipi-20261003.tar.gz.005.csv](u-busybox-ipi-20261003.tar.gz.005.csv), [u-busybox-ipi-20261003.tar.gz.006.csv](u-busybox-ipi-20261003.tar.gz.006.csv), [u-busybox-ipi-20261003.tar.gz.007.csv](u-busybox-ipi-20261003.tar.gz.007.csv), [u-busybox-ipi-20261003.tar.gz.008.csv](u-busybox-ipi-20261003.tar.gz.008.csv), [u-busybox-ipi-20261003.tar.gz.009.csv](u-busybox-ipi-20261003.tar.gz.009.csv), [u-busybox-ipi-20261003.tar.gz.010.csv](u-busybox-ipi-20261003.tar.gz.010.csv), [u-busybox-ipi-20261003.tar.gz.011.csv](u-busybox-ipi-20261003.tar.gz.011.csv), [u-busybox-ipi-20261003.tar.gz.012.csv](u-busybox-ipi-20261003.tar.gz.012.csv), [u-busybox-ipi-20261003.tar.gz.013.csv](u-busybox-ipi-20261003.tar.gz.013.csv), [u-busybox-ipi-20261003.tar.gz.014.csv](u-busybox-ipi-20261003.tar.gz.014.csv).

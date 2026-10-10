# p-call-abi-kvm-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-call-abi-kvm-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 6,565,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/call-abi-frontier/kvm.md](../../../docs/history/retired-experiments/p-planner/call-abi-frontier/kvm.md):

> Raw baseline/compiler logs, transformed IR, object, image hashes, initramfs,
> and serial console: `results/p-call-abi-kvm-20261002/`.

Recorded command/input/tool observations:

- `p-call-abi-kvm-20261002/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `p-call-abi-kvm-20261002/baseline.log`: error: <unknown>:0:0: in function sum7 i64 (ptr, i64, i64, i64, i64, i64, i64): stack arguments are not supported
- `p-call-abi-kvm-20261002/baseline.log`: error: <unknown>:0:0: in function entry i32 (ptr): 0x589433d90cd0: i64 = GlobalAddress<ptr @sum7> 0 too many arguments
- `p-call-abi-kvm-20261002/kvm/qemu-exit-code.txt`: 1
- `p-call-abi-kvm-20261002/kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `p-call-abi-kvm-20261002/kvm/guest.log`: [    0.028506] Kernel command line: console=ttyS0 init=/init panic=-1

The extract contains 4 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 22 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-call-abi-kvm-20261002.tar.gz.key-001.csv](p-call-abi-kvm-20261002.tar.gz.key-001.csv).

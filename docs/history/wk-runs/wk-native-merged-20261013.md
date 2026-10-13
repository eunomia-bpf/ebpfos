# Merged native-image handoff

Raw: `results/wk-native-merged-20261013/`; [key CSV](wk-native-merged-20261013.csv).

The next-boundary image includes all **26 registered imports** from kernel
`0d1a9d8a0`: the previously queued twenty, P's original `native_irq_enable`,
and SC's five original APIC EOI/native-EOI/ICR bindings. It reuses V's retained
kernel objects, including the approved generic fixed-interior-pointer checks
(`f014c2159`), and rebuilds the two native registration/template objects and
the BTF resolver against the frozen list. The base verifier object stays
byte-identical; all twenty prior prototypes and declaration tags remain
unchanged after discarding numeric BTF IDs for comparison. LLVM 18.1.3,
pahole 1.31, and zero canonical configuration differences. No canonical
IR/BTF/image is copied.

Image SHA256: `57f7ab4a0c858960b4e9b80d6b760d6b9685f38b4c17ed43ae28534e373713fc`;
descriptor ELF: `252dd9efe9daa3b88704c53558980e85ea43df724c28e4f0f3f2aeb0777bdb2e`.
Matching libbpf is the retained V archive (`e69a0fa5f77b`). Frozen list and
inline template identities are in the CSV and `image-readback.json.gz`.

Two real KVM guests use four CPUs/1024 MiB and unchanged verifier limits.
The final **20-case load-only cohort passes**: thirteen APIC acceptance,
destructive-capability and ordinary-import controls; three IRQ-family load
and permission controls; exact/wrong-offset/wrong-parent global argument
controls; and the original `ack_lapic_irq` object. That original receives its
named global-subprogram success, with seven processed instructions (limit
1,000,000). No BPF program or native boundary executes here. P's earlier IRQ
execution and SC's earlier APIC checks retain their separate evidence; this
handoff supplies no new whole-image admission or replacement count.

The first guest's container-positive fixture fails at its diagnostic entry's
context write, before the global body's independent validation. It was loaded
with `BPF_F_EBPFOS_COMPONENT`, whereas V's original generic SYSCALL protocol
uses the ordinary context. Repeating the exact same three object bytes in
ordinary mode admits `read_task_offset` independently (37 instructions),
while wrong offset and wrong parent still reject their declared contracts.
Both guest archives are retained: **23 loads, 22 expected outcomes and one
initial fixture-context failure**. The component restriction remains enforced;
the native controls and original `ack_lapic_irq` retain component mode. This
is a fixture-context correction, not an ordinary-mode admission claim for
WK component bodies.

After those checks, 25 unused derived native link files are removed,
releasing **314,585,088 allocated bytes** on host scratch. Finished image,
descriptor ELF and inline template hashes stay unchanged. Compressed raw
and control inputs remain until this analysis/CSV are pushed; scoped load
objects and unused raw then retire. The image consumes the retained V build's
headers/tools/library in place, so that base must remain available.

Only `.build/wk-whole-kernel/guest-refresh.json` changes the queued guest.
`wk-20261012T212637Z` continues on its frozen eleven-import image. The sole
controller adopts this merged guest after the current full-run audit, using
four CPUs/4096 MiB, four compiler/KVM workers, six preparation workers and
batch size 128, with budgets unchanged. Whole-image and BusyBox admission
deltas are pending.

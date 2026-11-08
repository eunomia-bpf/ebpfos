# Raw tracepoint field declarations (2026-10-05)

The C++ authority build can emit field candidates for the unified route's
`RAW_TRACEPOINT` programs. Kernel `7ac606953` lets those component programs
provide their per-program scalar field declarations at `BPF_PROG_LOAD` and
uses the same BTF access callback as syscall components. The callback still
requires the component flag, a trusted non-null pointer, and an exact BTF
type ID, offset and size; the normal BTF walker checks the scalar member.
Unrelated raw tracepoint programs gain no field-write permission.

The focused load-only probe used the rebuilt U image in a four-vCPU KVM
guest. It obtained a trusted `task_struct *` through the standard helper,
read its scalar `flags` field, and wrote the same value back in BPF bytecode.
Without a declaration the stock verifier rejected the program (`fd=-13`);
with the exact guest BTF declaration (type 46244, offset 44, size 4) it
admitted the program (`fd=3`). The program was never attached or executed,
so this is an admission result, not evidence of object ownership or live
composition. Guest reboot and QEMU exit were clean. Raw build and guest log:
`results/u-raw-field-20261005/` and
`results/u-audit-20261005/raw-field-kernel-build.log`.

The canonical cut remains **891 compiled / 224 admitted** on its pinned
image; the new unified end-to-end round has not completed, so composed and
running-count change are unmeasured. The new hook supplies a required L1
capability for the C++ field table but does not itself grant M3's candidate
fields to any component. Arena compatibility provides isolation, not
verification.

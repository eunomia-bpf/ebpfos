# Arena atomic read/modify/write feasibility

This isolated experiment asks whether a component program can apply atomic
increments and decrements to an arena word with the available BPF compilers,
and separately whether they can compile an atomic-only load. It changes no
kernel or product code.

Run with `sh experiments/arena-atomic-rmw/run-kvm.sh .build/kernel-x86_64
results/arena-atomic-rmw-<name> clang-18` (or `clang-19`). The script records
compiler diagnostics, the exact kernel and binary hashes, and the complete
four-vCPU KVM console. A guest exit through `isa-debug-exit` returns QEMU
status 1 for success.

On 2026-10-01, both Ubuntu Clang 18.1.3 and 19.1.1 compiled the provider.
The guest's component program allocated one arena page, initialized its word
to 11, performed two `__sync_fetch_and_add(word, 1)` operations and one
`__sync_fetch_and_sub(word, 1)`, and read the final word. Both KVM runs
reported `first=11 second=12 after_add=13 old_sub=13 final=12` and
`ATOMIC_RMW_PASS`. The exact guest kernel reported
`7.1.8-00170-g000254318882-dirty`; the image, vmlinux, BPF object, and
runner hashes are in each result's `identity.txt`.

The separate `__atomic_load_n(..., __ATOMIC_RELAXED)` probe failed in both
compiler backends with `Cannot select: ... AtomicLoad`; its source and raw
compiler failures are kept with each result. That compiler failure does not
imply that an ordinary arena load or an atomic read/modify/write is rejected
by the verifier. The BPF object disassembly contains an `atomic_fetch_add`
instruction for the increment and decrement (with a negative operand for the
decrement).

Raw runs: `results/arena-atomic-rmw-clang18-final-20261001/` and
`results/arena-atomic-rmw-clang19-final-20261001/` (untracked). This is a
serial one-word feasibility check, not a concurrent refcount correctness
test, a Linux object takeover, or a general compiler fix. Arena isolation is
not verification.

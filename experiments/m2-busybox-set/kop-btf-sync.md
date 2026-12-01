# KOperation proof image BTF offsets

The matching-image BusyBox census had seven `func_info BTF section doesn't
match subprog layout` stops. All seven objects contain KOperation calls.
The pinned kernel expands each KOperation's verifier proof before its regular
BTF function-layout check. That expansion updates subprogram starts, while
the submitted FUNC records still use the pre-expansion offsets. The L1 fix
checks every original FUNC offset against its original subprogram start before
expansion, then aligns the temporary FUNC offsets with the proof image. The
normal verifier check still runs; its final BTF adjustment restores offsets
for the final emitted program. No verifier limit or instruction rule changed.
The kernel fix is `f1b88ef8f` on `ebpfos/v7.1.8`.

In a real four-vCPU KVM guest, a Clang LTO image built from the pinned
`860ca4a0` source plus this L1 change (SHA-256
`92ffda1197afd10c259539bf72367a4b0e6dfb897a9a8dd1cad1d12eead69656`)
loaded the same 17 BPF objects: all ten previously admitted objects remained
admitted; all seven former function-info stops reached later verifier checks.
Of those seven, one reached a line-info stop, one an invalid pointer access,
and five a later verifier rejection. **No new admission is claimed.** The
image's KOperation BTF IDs matched the original image exactly.

The shared kernel source also completed `scripts/build-busybox-kernel.sh`
with this verifier patch in a separate output directory. That compile ran
while another workstream had unrelated uncommitted kernel files; the KVM evidence
above uses the isolated pinned-source build described here.

A separate guest diagnostic changed one submitted FUNC start for
`vma_wants_writenotify` from 64 to 65 while leaving its instructions intact.
The new original-layout check rejected that request with `-EINVAL` before
instruction verification. This request mutation was diagnostic only and is
not part of the compiler or runtime.

The guest completed all 17 load cases; its minimal kernel lacks `ioperm`, so
the `/f-exit` helper failed after `F_GUEST_END` and QEMU exited 0. Raw build,
KVM and malformed-request logs: `results/m2-kop-funcinfo-20261002/`.
Arena compat isolation is not verification; these results are verifier
admission only, not component execution.

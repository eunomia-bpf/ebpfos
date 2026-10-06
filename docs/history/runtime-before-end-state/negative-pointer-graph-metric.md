# Constant negative offsets in diagnostic pointer graphs

The entry-root graph now models a bounded negative constant offset by
allocating a prefix before the pointer passed to the compiled function.
The caller copies unknown scalar bytes from a checked map into the whole
stack object, then stores any inferred child pointers at their source
offsets. It passes an interior pointer to the original source body. The
body, its loads, and its branches are unchanged. Dynamic offsets, excessive
extents, recursion, and unsupported calls still retain the prior fallback.
This is a diagnostic input layout, not a native-object ownership proof.

The committed same-image graph control at
`results/s-busybox-pointer-graph-context-20261003/candidate-shared/coverage.tsv`
has **220/993 BPF compiled and 64/993 stock-verifier admitted**. The full
candidate rebuilt every preflight-cleared root and loaded all 221 emitted
objects in three real four-vCPU KVM guests. It has **221/993 compiled and
65/993 admitted: +1 compiled / +1 admitted**, with no losses among prior
compiled or admitted IDs. `pid_delete_dentry` is the new admission; its
source call reaches an interior proc-inode layout. `___task_rq_lock` is the
new BPF object but stops at missing BTF for the native contention tracepoint.
The paired two-root control reproduced both previous failures on the same
image and plugins. These are synthetic-entry load results; BusyBox did not
execute either function in compiled form.

Raw full coverage and all guest logs are in
`results/r-negative-root-20261003/full/`; the two-root control is in
`results/r-negative-root-20261003/control-pair/`. Each candidate guest
records four CPUs, `F_GUEST_END`, QEMU exit 0, Linux 7.1.8's unchanged stock
verifier, and matching bzImage SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Compilation used Ubuntu Clang/LLVM 18.1.3. The linked IR and bzImage were
reused; no kernel rebuild or image copy occurred. Intermediate IR and guest
initramfs stayed outside `results/` and are disposable.

The host graph test includes a negative child offset, checks its prefix and
unaltered source bodies, and retains the existing fallback cases. Host tests
are structural checks, not verifier or execution evidence. Arena isolation
is not verification.

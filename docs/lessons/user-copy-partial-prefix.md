# A user-copy helper loses the native partial prefix and byte count

The syscall-user-memory prototype ran eight-byte copies across a readable
page and a `PROT_NONE` page in KVM. With one through seven readable bytes,
native Linux `copy_from_user` retained all those bytes, zeroed the remaining
tail and returned seven through one uncopied bytes. The compiled component's
stock `bpf_copy_from_user` helper instead returned `-EFAULT` and cleared all
eight destination bytes. All seven inputs exposed a difference, even after
the native carrier normalized its error to `-EFAULT`.

This is the wrapper's documented source behavior, confirmed by execution:
the helper calls `copy_from_user`, then clears the entire destination after
any nonzero result. A helper name or Boolean error comparison cannot justify
replacing a native copy whose caller may observe a partial prefix or count.

Evidence: [the prototype](../../experiments/proto/syscall-user-memory/README.md)
and `results/px3-syscall-user-memory-20261010-03/`, including complete verifier
logs and all 48 native/BPF cases. Native controls and helper components are
small diagnostics; no original Linux copy closure was compiled or admitted.

The source-preservation contract is already in
[user-copies.md](../idioms/user-copies.md) and [design.md](../design.md) P4.
The experiment adds evidence, not a new rule. A helper can be appropriate
only when the source does not observe its lost information. Preserving
arbitrary native short-copy behavior requires the source copy and fault
recovery paths, rather than a broader helper substitution. Cost of that
compiled closure remains unmeasured.

# Reconcile source effect tags with the loaded image (2026-10-06)

On the pinned `9acfc86b3` image, source BTF has acquire/release FUNC tags
for `_raw_spin_lock`, `_raw_spin_unlock`, and their `_irq` variants. Rebuilding
that same source and config with generated import wrappers produces an
instrumented image whose FUNC records retain the signatures but lose those
tags and their parameter names. The previous final-image generator therefore
emitted **zero** pairs even though its source-image bootstrap emitted two.

The C++ generator now reads effect tags from the pinned source BTF when the
runtime BTF differs. For each imported native name it requires exactly one
runtime FUNC, the same complete BTF prototype shape, a one-pointer/void
context signature, and the same unique struct layout version. A runtime
parameter name may differ: the source tag names the sole parameter, while
the runtime prototype checks its type. The generator carries tags on the
wrapper TU's native declarations as well, although the tested final BTF
still drops the native FUNC tags. The stock verifier sees the generated
`KF_ACQUIRE`/`KF_RELEASE` wrapper IDs; no verifier code or limit changed.

The final-image table now emits **two raw-spinlock pairs and four kfunc IDs**,
matching the generated definitions used for the instrumented image byte for
byte. The image SHA-256 is
`b52235807a62030c9f800fa9785af05dd21f60b30e9f4b75fbafd26e0a2e6cc1`.
Host evidence, BTF records, build command and logs:
`results/u-tagged-btf-fix-20261006.tar.gz`. The 981-root matching-image
codegen and four-vCPU stock-KVM admission are running separately in
`results/u-tagged-context-20261005/`; this step has **no measured admission
or composition delta yet**. The latest completed U round remains 761
compiled / 20 admitted / 17 clean running on the older 1,009-root dd9ff
cohort, which is not a same-image control for this change.

The split encodes each cut native call as an exact-address `inttoptr` call
with a `direct-native` target record. The initial context pass recognized
only a named declaration call, so it missed this cut form. It now checks the
recorded name and debug prototype against the declaration, and the call
address against the matching-image linker map before replacing a paired
lock/unlock. On the extracted `list_lru_del` unit, the old pass emitted zero
wrapper calls and the corrected pass emitted both acquire and release calls;
changing the lock address by one byte left both native calls untouched. This
is a host LLVM check, not stock admission. Raw symbol tables and image hash:
`results/u-cut-direct-pairs-20261006.tar.gz`. A same-image corrected cohort
run is in `results/u-tagged-fixed-20261006/`.

Tracing the same cut form past entry construction exposed a second mismatch:
the entry pass clones the debug type nodes, so the inventory and declaration
prototype nodes are structurally equal but no longer pointer-identical. The
context pass now compares their BTF-named struct type, size and member layout
before using the exact native address. After BTF type recovery, entry,
publish, early section and machine passes, `___task_rq_lock` changes from
zero to two wrapper calls. Changing the image address still leaves both native
calls intact. Host LLVM evidence is in
`results/u-context-shape-20261006.tar.gz`; the full same-image candidate was
restarted with this final pass and its guest count remains pending.

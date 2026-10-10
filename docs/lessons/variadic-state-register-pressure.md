# The variadic state pointer exceeded the call-register limit

WK's `110731` compilation checkpoint loses `chr_dev_init`, `unix98_pty_init`
and `vcs_init`: their `device_create` calls acquire a sixth fixed argument.
The source has four data pointers and an integer; lowering varargs adds the
list pointer. A separate scalar packet would then require a sixth register.
These callers previously compiled but were unmeasured at stock verification
because dependencies were unavailable. [Checkpoint and CSV](../history/wk-runs/wk-20261010T110731Z-compiler-checkpoint.md).

The compiler now appends fixed integer words after the existing 24-byte native
list prefix when there are four fixed pointers. All pointers stay in
registers; original GP offsets and overflow positions still count the source
fixed arguments. The same call-local lifetime covers the enlarged record.
Source types remain separately retained, physical debug parameters are
remapped, and the existing linker ABI marker records field indices, widths
and extension attributes. No pointer-read or write contract changes.

[Evidence and CSV](../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md)
restore all three compilations in scoped before/after checks. The actual
`device_create` body still fails at its separate seven-argument
`device_create_groups_vargs` call. Eight host scalar-width profiles give
2,136 matching pairs; separate native/eBPF KVM boots give 4,096 matching pairs
and two independently verified scalar exports. WK admission remains pending.

Check the physical call after all argument transformations: the generic
before diagnostic unexpectedly emits because an existing address-read rule
reduces its register pointer count. Its successful codegen is retained in
`results/v-varargs-fixed-20261010.tar.gz` (`generic-before.ll` and logs), not
reported as a rejection. The real WK caller failures establish this regression.
Sharing existing scalar storage costs one eight-byte field per fixed scalar
and avoids another packet pointer; it does not solve five real pointer inputs
or prove returned-pointer use. The rule lives in
`tools/componentizer/idioms/native_varargs.h`; the architecture remains in
[design.md](../design.md).

# Inlined parameter container views, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

C++ LLVM/libbpf rule `e0b6ed10` recovers enclosing read views retained only
in an inlined callee's source parameters. Paired stock KVM loads remain
**790 built / 22 accepted**: **zero additional functions pass load or run
composed**. Candidate first-failure classes (a)/(b)/(c) are **69/45/654**,
versus **71/45/652** for the control. Two first container failures clear;
their next failures remain visible and are not admission gains.

The enclosing-read pass previously excluded every source parameter from
its debug-value analysis. After LLVM inlining, a callee's parameter is a
local view in the containing definition. Optimization can preserve the
container conversion only in that parameter's constant debug expression.
Excluding it loses source type information that still exists in LLVM and BTF.

LLVM API inspection of `mnt_put_write_access` shows its own parameter as
`arg=1, inlined=0`, and the enclosing `mount` view as `arg=1, inlined=1`,
with `DW_OP_constu 32, DW_OP_minus, DW_OP_stack_value`. The read at child
offset 56 is at parent offset 88 after the −32 container conversion.
An initial TBAA investigation found no alias metadata on the inspected kernel
loads; no TBAA recovery rule was added.

The pass now considers a parameter view only when LLVM records an inlined
location and its source subprogram differs from the current definition's.
The definition's own parameter descriptions remain excluded. All existing
conditions remain: a complete uniquely matched enclosing BTF record, exact
available source layout/qualifiers/tags, a known native member origin,
constant offset, an actual embedded-record relation and an exact accessible
field. Ambiguous views, unsupported expressions, scalar roots, narrowing,
variable offsets, atomics and invalid embedding remain excluded.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-inline-containers-6531-20261006.tar.gz](../../results/v-inline-containers-6531-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-inlined-containers).

# W1 fop_flags_t declaration port for c642 (RQ2)

The exact cause is a declaration relocation,not absence of this type in
v7.1.8. Its include/linux/fs.h:1924 defines unsigned int __bitwise
fop_flags_t and file_operations.fop_flags uses it. The c642 header retains
that declaration at1931. The selected branch removes it from fs.h and
expects the identical typedef in include/linux/types.h:156. The frozen
v7.1.8/c642 types.h does not have the moved typedef. Since types.h is not
changed by the110-patch series,it was absent from the changed-file overlay.
The new fs.h plus old types.h therefore loses the definition.

Primary retained references: baseline-fop-declaration.txt,manifest.json,
and [the upstream relocation patch](https://lists.openwall.net/linux-ext4/2026/06/16/23),
with [the exact branch types.h](https://raw.githubusercontent.com/neilbrown/linux/d92c3d7e9857cdb53fd59d527bd345d50e77335b/include/linux/types.h).
No claim that the scalar type or this field's representation changed is
needed to explain the compiler error.

Fop-flags.patch adds only that original typedef back before file_operations
in the candidate fs.h. It changes no field,check,runtime instruction,
image,kernel or Native source. Existing input-only projection code applies
this retained patch in1428 and keeps all131 source provider mappings;
only the fs.h path changes. Its exact forward patch result is retained.
No type is guessed or diagnostics suppressed.

The unchanged producer1429 reruns26 candidate TUs/1293 original roots
with four TU workers. Current frontend logs pass the fop_flags_t site and
expose separate later-baseline API gaps: lockref_is_dead in dcache,
LEASE_BREAK_DIR_CREATE in namei and FD_FAILFS_ROOT in open. Other TUs
proceed into lowering. No completed component or runtime result is claimed
while this trial runs; final per-root results remain its own producer output.
Those independent dependencies are still part of the W1 porting task.

This closes the named fop typedef input defect. The full W1 layout/protocol
and composition task remains open. Image CC/LD/AR0/0/0,guest0. Continue
untimed production of the14 item21 candidates instead of waiting for this
Source trial or1400; retain their actual errors and package outcomes.

The completed1429 result is retained in producer-1429:655 compiled/619
producer_error/19 source_missing of1293. No fop_flags_t errors remain.
Eight independent later API/header dependencies are named with full logs;
no composed/runnable W1 component is claimed. Image CC/LD/AR0/0/0.

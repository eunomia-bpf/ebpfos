# Two additional retained sysfs bodies

WK subsequently retains two more original bodies from the frozen unpriced set:
__kernfs_setattr and kernfs_activate_one. Both emit, load, activate together and
restore on the existing WK image. Four native/compiled KVM pilot boots pass all
four control windows. Only __kernfs_setattr has actual calls: 128 native and 128
compiled samples, one common argument class, observed medians 30/40 ns.
kernfs_activate_one has zero calls and receives no price.
[Preparation sources](preparations.csv), [pilot functions](pilot-functions.csv),
[pilot counts](pilot-summary.csv), [checked windows](pilot-workloads.csv).

The C++ control workload sets CPU3's online sysfs file to its existing mode 128
times, checking the mode, uid and gid each time. This changes no CPU online
value. It also retains the earlier 128 unchanged pipe-size writes/readbacks and
kernel-log seeks. Pointer arguments match only their NULL state; mutable inode
and attribute contents are not equated. This is a pilot with one window, rather
than the final two-order comparison. No source annotation, compiler rule, native
registration or verifier budget changes. A longer comparison is running and is
not included in this pilot's claims.

Raw evidence is `results/u-overhead-kernfs-20261019/`: `entry/` has preparation
diagnostics; `pilot/` has exact source/inputs/commands, four KVM serial/output
archives and checked outputs, all compressed. `derived-inputs.zip` retains both
selected lowered bodies, their source permissions and prepared objects/IR/tables;
full CRC readback passes. Canonical full IR, BTF and image are referenced in
place, using the same tools/image and repaired NULL pass as the preceding study.

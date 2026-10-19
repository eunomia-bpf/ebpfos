# Two additional retained sysfs bodies

**The completed two-order comparison adds __kernfs_setattr, taking common body
classes without task suspension to 187/266.** Eight KVM boots pass all 24
control windows; both bindings activate and restore. __kernfs_setattr has 768
native and 768 compiled retained samples, six common classes, zero observer
recursion losses and rounded class medians 30/30 ns in both repeats.
kernfs_activate_one still has no calls and no price.
[Functions](scale-functions.csv), [counts](scale-summary.csv),
[each repeat](scale-function-repeats.csv). The separate protocol union is now
207 active, 192 sampled and 187 with common body classes. Seventy-nine still
lack such prices: 59 inactive, 15 without completed samples and five without
common non-suspended classes. [Remaining per-protocol stops](remaining-stops.csv) covers all 79 names.
Two of those five have separately reported
[wall spans across task suspension](../scale-suspended/analysis.md).

Ordinary whole-control ratios compiled/native are 1.527 and 0.891, reversing
between repeats; observed ratios are 0.302 and 0.980.
[All checked windows](scale-workloads.csv), [ratios](scale-workload-ratios.csv).
Equal rounded body medians and reversing whole-job rankings do not establish
zero overhead or a speedup. The job includes the pipe-size/kernel-log controls
and unchanged-mode sysfs requests, rather than only the source body. Source
pointer contents and live inode timestamps are not equated between boots.
Actual roots grow from 49 instructions/156 bytes to 169/623, seven to 19
conditional branches and two explicit NULL guards, with one native helper
boundary, no generated loop context and no JIT loop check.
[Code counts](scale-code-counts.csv), [edges](scale-code-edges.csv).
These counts identify added work without charging every added instruction a
measured nanosecond price. The boundary entry jump remains outside the body
bracket; probes are included and their cost is not subtracted.

All 14 report CSVs and both code CSVs replay exactly; derived archive CRC and
14 report controls pass. [Readback](readback.csv). Raw comparison output is
`primary/` under the root below. The main comparison/diagnostic total becomes
60 KVM boots/996 passing workload windows, excluding pilots, admission and
refused task-context attempts. No source annotation is added.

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
than the final two-order comparison above. No source annotation, compiler rule,
native registration or verifier budget changes. The pilot's prices and counts
remain separate.

Raw evidence is `results/u-overhead-kernfs-20261019/`: `entry/` has preparation
diagnostics; `pilot/` has exact source/inputs/commands, four KVM serial/output
archives and checked outputs, all compressed. `derived-inputs.zip` retains both
selected lowered bodies, their source permissions and prepared objects/IR/tables;
full CRC readback passes. Canonical full IR, BTF and image are referenced in
place, using the same tools/image and repaired NULL pass as the preceding study.

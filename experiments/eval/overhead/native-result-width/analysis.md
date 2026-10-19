# Preserve the defined bits of narrow native results

| Compiler rule | Source result | Differential test |
|---|---|---|
| Materialize bool/byte/short result width at every typed native call | Fixes the failed first sysfs-node activation; no new admission or whole-image acceptance claimed | Four separate native/compiled KVM boots, four passing windows, eight mouse rebinds and checked files/pipes/processes per window |

The RQ2 workload found a correctness bug before obtaining a price. Native
kernfs_active returns a C boolean in AL while leaving other return-register
bits unchanged. The BPF caller tested EAX without narrowing it. A false result
could therefore appear true, skip the node's active-count update and leave new
sysfs nodes unreadable. Actual native/JIT disassembly preserves this difference.
The original native boot passes; the compiled boot fails its first rebind.
A second compiled boot with check diagnostics confirms bind returns success but
the new driver link and input node cannot be read. Both failed bindings restore;
there is no kernel crash and neither failed run receives timing credit.
[All seven boot outcomes](attempts.csv).

The generic C++ rule applies to typed native declarations returning i1, i8 or
i16, preserving the declaration, call, field authority and logical result type.
A register mask materializes only the defined low bits before consumers see
the result. It survives ordinary LLVM simplification. Ignored results, unmarked
calls and 32/64-bit results are unchanged. Repeated lowering inserts no duplicate
mask. Whole-image BPF instruction selection and ordinary component ELF
preparation both invoke the same rule; direct code generation from the original
prepared IR reproduces the separately normalized object exactly. Neither the
verifier nor its budgets change. Source annotations added: **0**.

Twenty C++ compiler controls cover widths, boundary selection, unused results,
prototype preservation and idempotence. [Controls](compiler-controls.csv).
The first control build fails on a C++ conditional expression between different
instruction pointer classes; its diagnostic remains compressed and the explicit
Value pointer conversion fixes the test. It made no KVM call.
A focused scan covers 227 previously prepared component graphs from the frozen
266-name scope, not the whole image: eight graphs/nine call sites need masks.
Seven have earlier timing rows (arch_align_stack, io_serial_in,
need_active_balance, prb_next_seq, uprobe_munmap, dput, inode_update_time); the
eighth is kernfs_activate_one. [Every scanned graph](affected-components.csv).
Earlier price columns remain historical measurements of the earlier compiler;
they are not silently relabeled as measurements of this repair. A focused
multi-function differential and new timings follow separately. Containing WK
acceptance remains pending.

The corrected single-function pilot passes all eight disconnect/rebind cycles
in every boot, compares the input name, driver link and restored automatic-bind
mode, then completes 256 file roundtrips, 4,096 pipe messages and 128 process
creations. Both bindings activate/restore; 113 call samples have zero observer
recursion losses. Sampling is one in four entries. [Pilot counts](pilot-summary.csv),
[entry counters](pilot-counter-totals.csv), [checked windows](pilot-workloads.csv).
Its probe-including spans and ratios are pilot observations, separate from the
main RQ2 comparison totals. The test uses the guest's unused PS/2 mouse through
Linux's drvctl sysfs interface; the serial console stays available.

Raw: `results/u-overhead-serio-20261019/{pilot,diagnostic,fixed-pilot}/`, plus
compiler build/control/integration logs, manifests and `compiler-source.tar.gz`
in the parent. Sources and inputs consumed by each boot are frozen with it.
The eight-graph candidate passes all 44 pilot windows under `affected-pilot/`.
Its [two-order comparison](../scale-serio/analysis.md) then passes 264 windows
and refreshes seven common-class prices. The [serial/kernel-log comparison](../scale-serial-controls/analysis.md)
then supplies the remaining prb_next_seq comparison: all eight affected names
have [fresh matched classes](fresh-comparisons.csv) without pooling profiles. Prepared source IR and authority remain in the earlier
scale/kernfs/arrivals archives. Canonical whole IR, BTF and images are referenced
in place. These are partial-kernel checks, not an internal-state proof or a
completed eBPF-kernel measurement.

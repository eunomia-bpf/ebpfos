# One combined explicit-check scheduler census

The combined mode admits **285/827 original bodies**, against150 in the
retained matched reference without inserted NULL/backedge passes. It adds12
to the preceding273 control, with zero losses: four global-word cases, six
load-average/PELT array cases, dirty_sched_domain_sysctl and
account_system_index_time. All12 are scheduler logic/initialization. The full
split is778 compiled,285 admitted,338 rejected,155 unexamined and49 uncompiled.
[Names](gains.csv), [all827](functions.csv), [counts](counts.csv).

Raw: `results/proto-sched-composed-checks-20261016-01/`. Its
`identity.json.gz` records frozen WK062409Z/fab7fa73a inputs, compiler tools,
LLVM18.1.3/BPFv4, image4523b5a21be1 and prototype source hashes. `rows/`,
`shape/` and `control-shape/` cover all778 units. `before/` and `after/`
retain exact ELF objects, preparation receipts and five `kvm/*.tar.gz`
archives each. Outputs and retained units are compressed; only active
compiler/guest inputs remain raw. Canonical IR/BTF/images are read in place.
No whole-image batch runs. This is composition of existing C++ rules, not a
new individual guard or a repetition of their isolated measurements.

Both forms use the same actual compiled providers, generated caller, exact
7,019-entry native boundary and original source write declarations. The
candidate supplements only ten declarations that the existing frozen writer
compiler derives from its actual per-CPU instruction form, before loading.
Both keep the compiler's NULL checks/backedge budgets. The control additionally
keeps the preceding terminal array and loaded-object word rules; the candidate
uses all seven rules. [C++ order](compose.cpp), [sites](sites.csv),
[compiler-derived declarations](authority.csv).

The composition changes69 units relative to the control; their283 affected
linked roots retain15 identical __sched_setscheduler interface preparation
failures per form. The remaining268 objects per form receive536 fresh ordinary
KVM loads in10 groups. Every old before status reproduces. Unchanged complete
program witnesses are retained and changed-program witnesses invalidated;
this is not827 fresh loads or a fresh no-check compilation. Seven real-unit
controls show the C++ alias and explicit ordered pipeline produce identical
bitcode and diagnostics. No excluded attempt or load retry occurred.
[Controls](controls.csv), [preparation](preparations.csv).

Only **0→5 affected programs load completely**. The12-gain count includes
independent named globals checked before a later program failure; it is not
12 complete replacements or source executions. All420 instruction-stat
records keep the million limit, with maxima352 before/29,325 after and zero
truncated logs. Both arms have at most58 ELF functions, below upstream256;
the unchanged image's historical2048 cap is unused. Existing generic typed
store/argument checks remain. No verifier, JIT, kernel or product change.
[Verification scope](verification-scope.csv), [loads](loads.csv).

## Compiler shape for U and V

Use the order in compose.cpp once, after the frozen normal checked lowering:
integer-return fixed arrays, global words, per-CPU operand NULLs, lowered
bit/atomic words, per-CPU constant instruction offsets, other-interface fixed
arrays, then loaded-object words. The seven rules cover184 original access
sites in80 units:61/68/30/5/1/18/1, respectively. Array selection produces
888 integer cases,210 terminal cases and ten per-CPU instruction-offset cases.
The compiler's previously measured compiled-root1997 NULL sites/215 backedge
budget edges remain; those are separate from these184 prototype sites.

Keep every memory access width, volatility, ordering, stored value, pointer
tag and normal continuation. Constant selection changes addresses/offsets,
not ownership. The per-CPU rule keeps the original template and instruction
operation/flags/register constraints, selecting payload149408+8*i for i0..9.
Its ten exact8-byte write declarations name existing type31811; the original
task-field write remains. There is no private map or manually supplied
permission. These seven rules introduce no loop cut or saved continuation record and
replay no source work.
Each individual pass's README retains its exact failure edge and exclusions.
Integer errors and Boolean/void terminal exits still need source caller
propagation/cleanup policies; load admission is no proof of Linux completion
or workload non-failure at those exits.

The no-inserted-NULL/backedge reference150 and intermediate272/273 retain the
same compiler/loading recipe. The separate older five-rule283 table differs
at sched_getaffinity, housekeeping_test_cpu, cpufreq_default_governor and
tl_pkg_mask. The first is the earlier preparation correction, the second is
the measured loaded-object guard, and the last two become examined refusals.
Do not attribute that cross-preparation difference to a new guard.
[Reference differences](reference-deltas.csv).

## Cost evidence for P

Published KVM fixtures, linked by [prior-check-costs.csv](prior-check-costs.csv),
measure added paired medians: NULL0.3125ns; global word0.625ns; fixed-array
selection0.625–1.875ns; per-CPU selection0.234375–1.171875ns. Atomic-word net
changes0–0.078125ns also include removed address work. The older budget result
13.4–24.5ns covers16–128 iterations on another image. These window averages
are not individual-call tails, additive prices for all checks or native
scheduler body costs. This run introduces no timing study and executes no
original scheduler body. The per-call cost of this exact composition remains
unmeasured.

Actual ELF sizes show where further compiler work matters: the PELT segment
body grows33→404 slots, __update_load_avg_cfs_rq236→831 and
__update_load_avg_se254→847. build_sched_domains grows2129→3198 without
admitting. [Every changed root](code-deltas.csv). Counts do not price execution.
U should reuse real source bounds and the previously measured immutable-table
lowering where available, or share a checked selector across accesses, while
retaining required checks. Do not delete the selector just because its index
looks small. No new spill or JIT claim follows from these ELF sizes.

## Remaining scope for WK

This supplies one frozen combined285 table for the hedge, not a current WK
production count. UNKNOWN pointer contracts remain the largest first-stop
class(72 bodies); other stops still require real object origins, trusted
lifetimes, writable destinations and compatible physical interfaces. Existing
boundary prototype checks remain; this composition adds no new runtime
boundary type-check rule. A numeric/NULL guard cannot establish those facts.
The missing set_load_weight aggregate-assignment write declaration and
per-CPU instance origins remain separate compiler work.
[Remaining first stops](remaining-stops.csv). Real entries activated0;
BusyBox execution0; full closure and production integration remain with WK/U/V.


After analysis and CSV push `1a7d986bb`, the completed raw tree was retired
(7,765 files; 1,079,373,824 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).

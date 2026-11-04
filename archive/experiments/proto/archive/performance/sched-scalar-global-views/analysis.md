# Representation and checks

The previous ten-body measurement found1.25–1.56ns excess in two scalar getters.
Both contain one volatile scalar read from a statically allocated Linux object.
Their ordinary kernel-record pointers make the normal JIT add an address-range
check. The proposed representation has no runtime dispatch or helper call:

```text
housekeeping.flags, offset32, size8
    -> read-only8-byte view at &housekeeping +32
__sched_clock_stable.key.enabled.counter, offset0, size4
    -> read-only4-byte view at &__sched_clock_stable
```

`shape.cpp` finds constant-offset integer loads from external `.ksyms` globals.
It resolves each containing native VAR, unique allocated ELF symbol and exact
scalar BTF leaf. It refuses init/exit/per-CPU storage, pointer traversal,
bitfields, unions, misalignment, incomplete extents and non-scalar leaves.
The source's `ebpfos.btf.access` record/offset/type and LLVM allocation size must
match that native field. It changes only the load's pointer operand; its width,
volatile flag, ordering, predicate and surrounding control flow remain intact.
Original global declarations and their normal libbpf type matching remain.

The image link adds two ELF address aliases, with no allocated bytes. The C++
metadata helper independently checks each scalar leaf, then appends two BTF
VAR descriptions naming those aliases. All59969 original native type records
and1100707 original string bytes remain identical. Linked alias addresses equal
owner+offset exactly. The original machine object's19752 executable sections
remain byte-identical, including the existing timing carrier; all ten measured
native function bodies remain byte-identical after linking. No kernel source
or executable implementation changes.

For the aliases, the ordinary verifier produces `rdonly_mem(sz=8)` and
`rdonly_mem(sz=4)`. It proves each constant-offset scalar load within that
extent and denies stores. Pointer-valued fields have no such view, so no typed
pointer capability is granted or turned into an untyped writable region.
The source allocation has static lifetime; the linker refuses init/exit/per-CPU
storage rather than guessing a producer or retaining a freed object.
Structured writes still use the original typed object and original authority.

All135 original bodies remain independently checked in the full153-function
object. Slots3533,processed15,517,writer rows842 are unchanged. Only
`housekeeping_enabled` changes bytecode bytes (field offset32→0 at the alias);
`sched_clock_stable` changes its relocation target with identical instruction
bytes. The other133 originals are untouched. The normal JIT's getter sizes are
82→43 and75→43 bytes; each loses one conditional range-check branch. Whole JIT
size falls22874→22803 bytes. Existing source NULL checks, loops, native calls,
spills and arithmetic remain intact.

# KVM result

Raw `03-negative/negative/` contains three separate normal load refusals,
all−EACCES: stores through each alias reject at3 processed instructions, and
an8-byte read through the4-byte alias rejects at2. The normal1,000,000 limit
is unchanged. No refused program executes. Four host controls reject an
unaligned, zero-size, over-wide or wrongly typed view before output.

Raw `04-native/native/`, `05-baseline/baseline/` and `06-views/views/` use the
same derived image, actual TSC before/after, four CPUs/2GiB and CPU0. The native
arm runs the original native functions separately; neither compiled arm runs
the diagnostic root. Three complete compiled copies per form stay resident.
The exact prior carrier prepares32 independent native C objects outside each
timer and compares every complete object afterward. All67680 windows/759600
timed source calls match; all135 originals check on each of six positive loads.
The ten functions, four input labels and sample protocol are unchanged from
the state study. Constructors/global defaults repeat identical state; only
completion counts and CFS weighted sums have four distinct cases.

Separate-guest32-call medians give housekeeping4.38→3.13ns and clock4.38→3.44ns,
native2.81ns for each. However an unchanged arithmetic control moves by as much
as1.25ns across those guests. Code placement and host activity therefore limit
attribution from that contrast alone.

Raw `08-paired/paired/` tightens the comparison: keep three copies of each full
object resident in one guest; alternate form order for every trial; bind outside
the timer, warm both compiled/native paths, then record both directions on the
same input. Only the two getters and unchanged `avg_vruntime`/`init_dl_bw`
controls are timed here. Six further full-object admissions,18048 windows and
202560 timed calls pass complete state checks. Both getters' median paired
32-call savings are0.94ns across all four labels. Individual copy medians
span0.63–0.94ns. Native-control paired medians are zero. `init_dl_bw` has zero
median change; unchanged `avg_vruntime` still ranges−0.63..+0.63ns across copies.
The result supports the measured getter improvement, not a universal price for
one branch or a guarantee independent of placement.

The paired getter times are4.38→3.44ns. Same-guest native controls are2.50ns
for housekeeping and2.81–3.13ns for clock; the separate native oracle remains
2.81ns. Timer floor, loop/result recording and prologues are included, with no
floor subtraction. Individual-call p50/p99 remain roughly20/30–40ns; they do
not resolve a0.94ns difference. Complete per-copy tails/outliers remain in CSV.

The final constructor additionally checks exact source-field metadata and
re-emits the measured entire ELF byte-for-byte, SHA-256
`d8d2e65f4a20d3b2a9a071ae41f542586da3e4bf1c2104813314ea6d93385165`;
`reproduction.json.gz` retains that comparison. Initial and final sources/build
logs remain compressed. No new KVM verdict is inferred from a host build.

# Scope

This answers one representation question on RT's retained135-original linked
object, not the later WK206-body emission. Its ten timed names remain admitted
in WK142559Z. The transform is prototype C++ only. U/P must integrate creation
of exact field aliases into normal image/compiler linking, then rerun against
their actual source/BTF inputs. Blindly marking a record pointer trusted or
removing JIT instructions would not preserve the checks tested here.

The prior wide-division and checked-input prototypes remain the demonstrated
large and small compiler improvements in their own cohorts. These scalar views
add another measured small-body improvement; they do not rank every untimed
body, establish a spill or saved-state price, or publish real scheduler entries.
All actual in-place switching/BusyBox/quiescence/journal evidence stays RT's.


Retained artifacts: `results/proto-sched-scalar-global-views-20261015-01/work-retained.tar.gz` preserves 122 regular files and 10 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore the prior state fixture and this work tree from their archives before reproduction.

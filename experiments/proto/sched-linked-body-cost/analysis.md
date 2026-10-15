# Complete-object direct body costs, October15

Final paired evidence is raw`attempts/10-native/10-native/` and
`attempts/11-compiled/11-compiled/` under
`results/proto-sched-linked-body-cost-20261015-01/`. Both guests use image
`guests.csv`'s identical SHA, four CPUs/2GiB, CPU0 and actualTSC before/after.
Native Linux runs separately. The shared ELF is RT's
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`;
the table is`664d52253a081177d3ed9cff4f045f4b12bd2a0220b63faf642edb903c712b3c`.
There is no extraction, adapter recompilation or mutation of its BPF bodies.

`inspect.cpp` reads that library and the execution-image BTF/ELF. It selects
the prior63 names only after checking their current definitions: no source
memory effects, stack allocations, external calls or used pointer formals.
Unsigned min/max intrinsics remain ordinary arithmetic. The generated native
declarations retain register widths, result width and unused pointer positions;
unused pointer inputs areNULL. The native symbols must exist uniquely outside
discarded sections. These conditions describe the fixture, not arbitrary
scheduler callers. All63 match the separate native oracle on four inputs.

Every compiled load retains153 JIT functions,3,533 instructions and all842
source-write declarations. Full level2 logs explicitly record successful
independent checking of each135 original; processed15,517, unchanged limit
1,000,000. Three bad-final-index requests refuse before any patch. Each positive
request binds all63 fixture sites under one caller mutex, outside complete
batches, then restores all63 before closing its parent. Switching those sites
takes8.27–8.98ms, outside timed calls. This does not test RT's real-entry group
or its rollback journal.

There are63 individual-call and31 thirty-two-call windows per input, direction
and copy. Direction order alternates. Each interval has two ordered TSC reads;
no clock estimate is subtracted. There are no source-call counters, observers,
lookups, locks, atomics or reference operations between those reads. Mutex,
preemption/IRQ setup and output transport surround the whole interval.
`latency.csv` retains each copy, both native control call sites, all negative
differences and outliers. `comparison.csv` summarizes the three copy medians.
Its single-call p99 is nearest-rank over63 observations per copy; the32-call
p99 concerns window means over31 observations, not individual-call tails.
For example, PELT delta63 single-call median/p99 is20/30ns native and30/80ns
compiled; a`calc_load_n` input has a634ns compiled window-mean p99 outlier.
These coarse/noisy tails cannot establish equality within a few nanoseconds.

Across these63 bodies, generated arithmetic/branches supply the largest
measured excess: PELT costs an extra2.19–3.44ns across its inputs. All59
constant/empty bodies have32-call median differences in[−0.31,+0.31]ns.
There are no spills, inserted NULL checks, native boundary calls or saved
loop records in that timed selection. `calc_load_n` has a natural arithmetic
loop and is50.31ns compiled versus52.19ns native on the longest input; this
is not a continuation-state result or a general speedup.

The complete135-original census, rather than the newer198-source cohort,
finds48 NULL sites in37 functions; nine native boundary sites in five source
bodies; four looping source bodies; and nine LLVM spill slots/72 bytes in two
bodies (`cputime_adjust`56B,`vruntime_eligible`16B). These are static counts,
not prices or a runtime ranking of the72 untimed bodies. The library's private
support functions account for additional calls beyond those original-body
counts. The previous arithmetic/NULL prototypes remain separate measurements.

The diagnostic image adds only native callers to RT's retained machine object.
`audit.py` compares19,752 original executable section prefixes/4,165,610 bytes,
all63 native functions outside original ELF relocation fields, and all2,599,655
existing BTF bytes. All agree. The base machine object is a temporary extraction
of RT's derived retained archive, not a canonical IR/BTF/image copy.

Retained failures: initial C++ incomplete-type include; an unexported BTF-name
helper during module preparation; attempt03's real guest cannot load modules
(RT image disables them); attempt05 stops on`tsc-early` before source calls;
attempt06 has the unchanged verifier refuse a global store after the normal
image helper reapplies VAR alias normalization. The final built-in fixture
preserves RT's BTF with`retain_btf.cpp`. Attempts04/07/08 are earlier diagnostic
input/log/image controls, not the final reported pair. Level1 success logs
retain only the last function; full level2 logs are required for this named
independent-check extract. Neither setup repair changes a safety check.


Retained artifacts: `results/proto-sched-linked-body-cost-20261015-01/work-retained.tar.gz` preserves 198 regular files and 20 symbolic links. Every regular-file hash and link target was read back before removing only this prototype's scratch directory, after its analysis and CSVs were pushed. [Retention sizes and archive hash](retention.csv). Raw guest logs, object extracts and receipts remain in place; borrowed inputs were not deleted.

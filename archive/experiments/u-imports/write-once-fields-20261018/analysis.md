# Write-once proof work and the joined-store regression

The new write-once field attempt runs from **2026-10-18 10:52:36 UTC to
16:52:36 UTC**. At the11:19 checkpoint it is **unaccepted**: no field has a
closed initialization, publication, all-writer and replacement proof, and no
read fact is promoted. The preceding mutable-field attempt remains failed.
This checkpoint fixes a newly reported regression first; it does not count
that repair as field-hint acceptance.

Raw inputs, compiler diagnostics and actual KVM receipts:
`results/u-write-once-fields-20261018/`. Small complete extracts are adjacent.
No whole-image compilation/admission batch ran. The only whole-image work in
this workstream was a C++ read-only source/effect analysis of the borrowed canonical
IR; original bodies were extracted only for the scoped checks below.

## Checked regression repair

WK's10:40 report adds five U regressions beyond the preceding fourteen.
The current checked interfaces already recover both refcount helpers and both
ACPI helpers. `ec_parse_io_ports` still rejects: its original source merges
addresses of `acpi_ec.data_addr` and `acpi_ec.command_addr`, but the source
aggregate fallback loses both destinations at that merge. Its second original
formal is `void *`; an aggregate GEP retains the complete actual source record.

The generic source-access analysis now follows PHI/select alternatives and
fixed offsets above a merge. Every new alternative must identify a complete,
matching source/BTF record and access span. Symbol-backed alternatives retain
their allocation, mutability and actual VAR-binding checks. Unknown, NULL,
poison, out-of-object and crossing alternatives grant no partial union. Offset
accumulation checks signed overflow. Existing direct aggregate declarations
remain available, including the previously declared direct GEP in a cyclic
source graph. Such a declaration says where this particular store writes; it
proves no pointer validity, cycle bound, all-writer closure or read fact.

Only the original function's exact store destinations enter its pre-load
write-authority table. The instruction graph, actual registers, stored values,
nullability, address spaces and lifetime checks are unchanged. This fallback
remains outside the bounded all-writer inference path.

The frozen complete cause group contains **95 authority failures**. Together
with all19 U regressions, its union is109 original bodies. Both analyzers are
built from the same captured compiler tree, differing only in the measured
source-access header. Existing compiler binaries are retained from the
preceding shared-pipeline archive; the real-storage plugin includes000585556.
Every source and BPF object is byte-identical across this comparison. Exactly
one authority table changes: the affected function gains `(37528,16,8)` and
`(37528,24,8)`. **Advanced1, admitted1, lost0**; all17 previous complete loads
remain, with18 final complete loads. [Every pair](paired-functions.csv).

The same affected object rejects when either destination is removed or the
rows are assigned to another function. The two partial tables reject at the
opposite missing field; the other-function table rejects at16. These are three
actual KVM refusals, not host predictions. [Negative controls](negative-controls.csv).
The class uses221 load attempts over113 distinct object/authority pairs; the
initial19-regression check adds19 actual loads of retained pairs. The3 iterator
regressions now stop at their global untrusted-pointer return ABI, rather than
unreleased iterator references; they remain rejected. [Regressions](regressions.csv).

Thirteen paired source-address controls retain eight ordinary scalar,
pointer/nullability and generated writer/fact tables byte-for-byte. Twenty-four
existing source-argument controls also pass. The initial cycle test wrongly
expected the older direct aggregate declaration to be absent; its oracle was
corrected and that existing declaration retained. Neither arm promotes a cycle
to a proof. [Joined controls](host-controls.csv).

The shared `tools/rt.py run` transport additionally compares2,048 representative
selected-store cases in separate native and compiled KVM boots, with no
mismatches. Both choices, the untouched neighbor and full returned checksum
participate. This private-stack/map fixture checks ordinary compiler behavior;
it does not execute the real ACPI callback or establish a kernel-object hint.
The initial fixture build's license-symbol refusal remains compressed; the
corrected fixture uses a distinct C symbol for its license section.

## Named linking and the remaining entry refusal

All18 complete admissions were offered through the common `tools/rt.py source`
entry preparation. Eleven emit and link together using the existing named
service: **11→0→11→0**, with55 actual entry readbacks,22 decoded compiled
branch targets, five compiled workload windows equal to the separate native
baseline, and no command/restoration errors. Removable counters attach to all
11; they observe6 compiled calls to `__kthread_bind_mask`. The other ten
entries have0 sampled calls. No forced-failure guest or atomic multi-function
switch is claimed. [Checked common receipts](live/readback.csv).

`ec_parse_io_ports` now verifies but its entry adapter refuses
`emitted_native_contract_argument_1`: the original native `void *` does not
supply the checked record pointer required by the compiled writer. Both
refcount helpers lack an entry trace site. The existing task/trace entry
refusals also remain. No per-function adapter or unchecked cast was added.
[All18 entry results](entry-results.csv).

All11 linked names already occur in the frozen named union. **New replaceable
in place0; scheduler linked in place296/827, gain0; whole image3,293/20,965,
gain0; BusyBox163/1,012, gain0.** These are joined scoped receipts, not one
joint whole-image residence. The saved827-body scheduler join leaves376
compiled but unlinked. Its top three stops are **89 native pointee contracts,
82 admissions without a link receipt, and32 pointer trust requirements**.
Only actually rechecked scoped admissions override saved body receipts; this
is not a new scheduler-wide verifier run. [Every gap](scheduler-gap.csv),
[counts and owners](scheduler-gap-classes.csv).

## Narrowed write-once class

The read-only C++ source analysis visits49,866 globals, of which49,479 have
observed accesses/address uses. It identifies **2,239 candidate allocations**
with direct reads or record layouts and at least one of: an LLVM constant
initializer, an existing after-init read-only section, or direct stores only
in initialization sections. These overlapping observations include1,371 LLVM
constants,221 existing after-init section allocations and836 nonconstant
allocations whose direct stores all occur in initialization functions.
There are1,242 record candidates. None of these observations is itself a
write-once proof. [Complete candidate table](write-once-candidates.csv),
[counts](hint-summary.csv).

Five configured scheduler operation tables are present: fair, idle, rt,
deadline and stop. Each has0 direct stores, but its address has additional
uses, including publication through other objects. A table's C/LLVM `const`
spelling, lack of direct stores or initialization section cannot discharge
unknown aliases, native writers, assembly effects or later replacement.
[Actual table observations](scheduler-operation-tables.csv).

The existing instruction-effect proof distinguishes value-preserving assembly
rather than labeling every assembly instruction a writer. Even after that
classification,55,397 source calls still require their writer proof. This
aggregate includes unresolved calls and non-read-only intrinsics/assembly;
it is not a count of writes to any one candidate. The source image also has
573 indirect calls and unresolved ordinary/numeric destinations. The analysis
has not established that these effects exclude the candidate fields, or that
all initialization precedes their first publication. Thus it emits **0 closed
read hints from inference,0 from Linux annotations,0 from proposals**, and
**0 newly verified functions from hints**. No unchecked read consumer or
native-effect assumption was introduced. [Hint sources](hint-sources.csv).
The remaining proof work is closure of those address/publication and writer
effects for the narrowed family; candidate counts do not satisfy PoC#1.

## Identities, cost and storage

Actual verifier: L1 Linux7.1.8#6, built with LLVM18.1.3, containing the approved
typed-store/global-argument checks. BPF target is LLVM18.1.3/BPFv4. This image
already has the2048 subprogram allowance (upstream256); instruction limit
1,000,000 and all existing budgets are unchanged. No kernel/image change was
made. Seven real KVM boots cover three scoped admission guests, the separate
representative pair and the separate named-runtime pair.

New Linux/checked invariant annotations0; existing total1. New runtime
checks0; existing checked NULL paths remain. The authority repair adds no BPF
instructions and no call-path mechanism; actual per-call latency is unmeasured.
PoC#3 remains unaccepted. [Checks and counts](checks.csv).

Canonical IR, BTF and images were borrowed in place. Compiler rule
`b652600f99dbc16f042862e6f5c679076b9fa5df` is pushed. The owned build is
below0.5GB. The two [archives](archives.csv) retain its exact source, binaries,
selected original units and raw KVM receipts:173,687,490 build bytes and
29,569,164 evidence bytes. All12,156 archive members match the still-live
files/links. Eighteen admitted-object handoffs (108 compressed files) also stay
directly accessible. No build or raw output has yet been retired at this
archive checkpoint; retirement follows its pushed analysis and a second full
readback. No foreign or canonical file is removed.

After archive-record `e115c2f06710d50156f94efc26b6c9713099f9ba` was pushed,
a second full archive/live readback preceded deletion of11,975 owned regular
files and73 links:382,571,816 logical bytes (418,627,584 allocated file bytes).
Both archives,108 direct compressed handoffs and late retirement receipts
remain. No foreign or canonical path was removed; U build trees0. These byte
counts do not claim a measured filesystem free-space delta. Thirteen
[post-deletion checks](post-retirement.csv) replay all12,156 archive members,
109 original source/object hashes,221 paired raw kernel result triplets,
19 initial regression results, the1/1/0 delta, all3 negative refusals,2,048
separate-native pairs, five native-equal named windows,11 common links/55
entry readbacks and zero closed read hints. No new guest was run for cleanup.

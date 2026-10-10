# Source writers and native node states

Raw run: `results/proto-list-tree-writer-phases-20261010/`. The canonical
`20261006-2d3e88d9f` IR/BTF/image are read in place. Product files and the
shared kernel checkout are not modified by this prototype. C++/LLVM performs
the source analysis and extracts three native bodies; Python orchestrates
and reports. There are two native KVM guests, no BPF load and no WK rerun.

The first guest's [1,476 observations](native-first.csv) and the second guest's
[1,548 observations](native.csv) retain the same 36 inputs separately.
[Attempt counts](attempts.csv) preserve zero check failures in both; `prev`
during sort is unmeasured in the first and explicitly observed in the second.

## What the census covers

[Coverage](coverage.csv) records all 20,965 source functions, 60,035 direct
stores/atomic writes and 5,555 memory intrinsics. The BTF resolver follows
constant offsets from matched original arguments/globals and pointer cells;
it supplies layout, never live-pointer trust. Nested structs and arrays are
walked to the seven pointer fields and the packed parent integer. Original
global aggregates, including implicit zero initializers, are visited too.
Source inline debug scopes provide descriptive operation families. Construction
style means an INIT-style operation, not proof of fresh exclusive ownership.
A label can be ambiguous; unmatched operations remain `unclassified`.

The resulting [identified writer groups](writers.csv) contain 2,086 direct
write sites, 152 full-field bulk events and 7,186 initializer slots. The 2,238
non-initializer events occur in 569 functions; initializers occur in 870
globals. Events can share an instruction, and array initializers can repeat
a type/field; neither is a distinct-object or executed-write count. Groups
retain every identified function/global, field, operation class, value class
and multiplicity. Full instruction ordinals and source locations remain in
`writers.tsv.gz`; selected NULL/poison/sort [source sites](source-sites.csv)
are committed too. [Phase totals](phases.csv) retain their binding category.
`writers.tsv.audit.tsv.gz` retains every counted direct write and opaque-call
instruction by function/ordinal, plus unresolved mutable globals/initializers;
these broad unknown-writer classes are retained individually, not only as totals.

Source-family totals for **identified** events are 7,186 initializers,
500 construction style, 1,013 link, 408 unlink, 167 poison, eight tree updates,
two sorting and 140 unclassified. Literal poison is recognized as an integer
address, not a verified pointee. Other integer addresses and scalar encodings
remain unproved. `nonnull_candidate` is LLVM's syntactic nonzero result;
it provides neither type/lifetime nor a checked published-field guarantee.

Small constant bulk ranges up to 256 bytes are expanded into complete eight-byte
field events. This is a reporting limit, not a source execution bound. Their
NULL/byte/copy distinctions are retained. Larger, dynamic or partial operations
(2,031 events) remain unexpanded; another 3,404 have no resolved target slot.
The 283 candidate bulk field events come from 120 instructions, of which 152
have BTF source-layout identity. Zeroing actual tree children therefore remains
visible without pretending that every bulk alias is solved.

**No exhaustive all-writer proof:** 26,158 non-stack direct writes have no
matched BTF address binding; 57,346 opaque call events can also write memory.
There are 208 externally defined mutable globals and 5,751 mutable initializer
events without a matched layout. The 11,376 stack stores are counted; their
LLVM-only matches remain candidates. The 20,415 BTF spans without a single
target include other fields and unresolved cross-field/aggregate accesses;
they are not proof that no node field was touched. Partial writes, byte GEPs,
erased pointers, aliases, assembly and dynamic ranges can still hide a target.
These overlapping event counts are not distinct affected functions and are
not added to WK failures. Every field remains nullable or unproved.

## A layout spelling lost the source field identity

The initial fallback resolved a typed LLVM GEP by matching its record name
and byte layout to BTF. It generated 1,654 non-stack candidates, 509 stack
candidates and 131 bulk candidates. All 2,294 now live separately in
[layout-candidates.csv](layout-candidates.csv), excluded from
[field facts](fields.csv). The raw provisional counts are retained too.

The lazy named inspection in `layout-counterexample.gz` shows that LLVM's
`struct.hlist_node` is absent and `struct.list_head` has layout `{ptr, ptr}`.
At instruction 43 in `__vector_schedule_cleanup`, a volatile store uses
`getelementptr ... %struct.list_head ... i32 1`. Its retained source scope is
`hlist_add_head`, line 1075: `first->pprev = &n->next`. The source field is
`hlist_node.pprev`, not `list_head.prev`. [Counterexample](layout-counterexample.csv).
Opaque-pointer record layout sharing explains why equal byte layout is not
source field identity. The prototype preserves both observations instead of
turning this fallback into authority. Debug scope interpretation here is
manual evidence for this case, not a general scope-name recovery rule.

## Separate native KVM control

LLVM lazily extracts `list_sort`, `rb_insert_color` and `rb_erase`, including
actual direct callees if present; in this image their required algorithms
are already in these three bodies. The derived module is 9.4 KiB and has no
undefined object symbols. Unrelated module assembly, declarations/exports
and debug metadata are removed from this native-only test. No source
algorithm, list store, NULL store or poison store is changed.

The C++ driver calls those native bodies. A C wrapper compiles unmodified
Linux inline helpers from seven small copied headers. Private compatibility
includes supply types and sequential volatile loads/stores; they do not model
SMP/RCU barriers. Native C is used only for these original Linux headers;
the analyzer and test driver are C++. The sorted-list comparator observes
all initialized private nodes without altering them. Poison and inactive
tree links are never dereferenced.

`kvm.serial.gz` retains the actual QEMU `-enable-kvm` command, one vCPU,
4 GiB and Linux 7.1.8 #10 SMP PREEMPT banner (October 6, 18:08:32 UTC).
Thirty-six cases use three key orders and sizes 0, 1, 2, 3, 4, 7, 8, 16,
31, 32, 64 and 127. Each guest studies 885 node instances; the follow-up has
1,548 [observations](native.csv), adding just the `prev` sorting observations.
Stable ordering, bidirectional circular links, empty heads after removal and
tree child/parent count controls report `failures=0`; the native process exits
zero. These are bounded native checks, not a verifier proof or BPF differential.

All 4,053 sorting callbacks in each guest observe at least one NULL `next`
after original list insertion. The follow-up also observes NULL `prev` in
3,513 callbacks, covering all thirty nontrivial input cases. Both circular
list fields therefore need sorting-phase obligations. Sorted lists return
to circular non-null links. Every one
of the 885 removed nodes contains `0xdead000000000100` in `next` and
`0xdead000000000122` in `prev`: non-null addresses with no live-pointee proof.
Reinitialization restores self links. Linked hlists have one NULL tail per
nonempty case; removed nodes regain NULL `next`/`pprev` and empty heads are NULL.
Linked trees have 489 NULL left and 429 NULL right children, 918 in total,
plus one masked NULL parent in each of the 33 nonempty trees. The actual parent
storage is an unsigned-long packed color/address, not a BTF pointer field.
Erasure can leave inactive node fields intact; RB_CLEAR_NODE marks empty by
encoding self, without establishing a live parent.

## What this supplies to U

Construction alone does not imply a permanent non-null invariant.
Both circular list fields also need a checked exclusive sorting phase,
construction and inactive-node obligations. An annotation
cannot turn poison into a typed live pointee or reject a legitimate source
NULL writer without a faithful phase model. `hlist_node.next`, `hlist_head.first`
and both tree children are legitimately NULL in live structures.
`hlist_node.pprev` distinguishes hashed from constructed/unhashed states;
a stronger linked-node fact would require checked insertion/removal and
publication obligations. The packed tree parent needs separate provenance
and tag handling. Unresolved writers still block every whole-image fact.

No safety annotation is added, and none of these observations implements or
relaxes U's strict rule. U owns that decision. The immediate compiler question
is recovering exact source field identity and all bulk/alias writes before
checking phase-specific obligations; a record-spelling fallback is insufficient.

## Diagnostics and retention

[Host measurements](host.csv) keep the BTF-only, LLVM-layout candidate, small
bulk expansion and full writer-audit stages. The bulk expansion takes 17.575
seconds and 1,372,260 KiB peak RSS; the final audit repeats identical field/count
output and adds the individual unresolved-event records. Those are compiler diagnostics, not
kernel runtime costs. Retained initial build failures include missing libbpf
headers, two invalid LLVM alias-list API attempts, missing constant headers,
an absent compatibility declaration and an incomplete Module include in the
inspection tool. An attempted `/usr/bin/time` invocation found no executable;
the final runner measures the child using Python resource accounting.
All these precede the affected successful host commands; no guest failure or
admission is inferred from them.

The README and this analysis cover the one raw root and both guests. All key CSVs together are
below 1 MB. Sources, failed and successful commands, provisional/final writer
tables, selected native objects and KVM serial remain compressed. Only own
byte-exact archived scratch duplicates retire after analysis/extract publication.

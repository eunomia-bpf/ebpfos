# First differing pair and nested name resumption

Completed WK `163930Z` selects `trace_probe_compare_arg_type` as a jump-limit
blocker on 841 overlapping BusyBox paths. Native-aware admission/ranking is
pending. This is selection evidence, not a recovered admission count.
The next unmeasured scheduler candidate is `pick_earliest_pushable_dl_task`;
its completed-WK loop-bound row also blocks 841 overlapping paths.

`results/proto-trace-arg-20261013-preflight/` retains recursive extraction of
one comparison and the actual Linux `strcmp` from canonical IR read in place.
`results/proto-trace-arg-20261013-01/` retains frozen sources and unchanged cut,
derived IR/objects, compiler commands, source loop analysis and compressed KVM
output. Only this function's recursive unit is compiled; no whole-image batch.
Two separate four-vCPU, 1-GiB guests use the existing #63 dirty image identified
in the README and command records. This differs from pristine upstream and
WK's current L1 image; verifier/JIT and budgets remain unchanged.

The canonical body compares unsigned counts first and returns smaller-plus-one
on inequality. Equal zero counts return zero. Other cases test type identity,
then element count, then call Linux `strcmp`. C++ inlines the actual helper and
reuses the existing cut without changing carried-state representation. The
source's redundant per-pair length check is already removed in canonical IR;
the measured body uses its captured count. No source reads or effects are
removed by this prototype.

The uncut fixture rejects with `The sequence of 8193 jumps is too complex.`,
-7, 196,619 processed instructions, max states per instruction 5, 2,074 total
and 2,073 peak states. The step admits at 388 processed, 29 total/peak states;
the group at 451, 37 total/peak. Both named globals are independently checked
at the unchanged 1,000,000-instruction limit. Loads and executions occur in
real KVM; helper/address transport is private fixture data, not a native body
used by compiled code.

Both forms have the same 248-byte record and 25 demoted values. Source loop
analysis gives array depth 1 and string depth 2; the resulting step has no
loop. The README gives U the exact two cut locations, saved state and
resumption, including immediate completion paths and result bit widths.

The native guest runs 1,158 original calls and observation clones against an
independent first-difference model. The compiled guest makes 2,316 comparisons,
with 755,112 ordered reads, all matching and zero errors. Every original,
observation and compiled call preserves the entire input byte image.
Forty-two unequal-count cases read only the count pair; two results preserve
the source i32 high-bit patterns. Equal oversized arrays are not tested.

The extraction independently consumes each native trace in source order.
A differing type stops before either element count; a differing count stops
before either name pointer. Name comparisons stop at unequal bytes or equal
NUL. Later differences are decoys; NULL names at metadata mismatches remain
unread. Equal type identities may be NULL, and type objects are not read.
Shared root/name cases retain their actual repeated read addresses. Embedded
NUL cases ignore later differing bytes; all nonzero byte values and long
common prefixes retain their ordering and first-difference results.

Native trace reconstruction recovers 12,278 array advances and 134,816 string
continuations. Every single-step phase agrees. One-step pending returns total
147,094; grouped pending 8,928, maxima 6,143/383. All 156,022 pending prefixes
retain ordered reads and an unpublished result sentinel. Done/invalid re-entry
preserves complete record and input. Diagnostic trace capacity and the host
run guard are checked, never used to truncate source completion.

The 823,328-byte diagnostic map is mostly traces, not a live runtime state-size
measurement. No timing, live object authority, registration, product change,
new KOperation, whole-image gain or BusyBox execution is established.
The native-set plan is read but no entry changes. Live probe/name lifetime,
locking, typed field/caller access and compiled runtime entry remain open.

Frozen execution sources match the publication and the shared cut matches its
committed bytes. Scripts parse; repeated extracts are byte-identical and each
CSV is below 1 MiB. Expanded work is removed. The borrowed unused parser main's
existing non-void-return warning is retained and never invoked. No build,
guest or extract fails; the uncut admission failure is preserved honestly.

[Measurements](measurements.csv), [comparisons](cases.csv), [native](native.csv),
[coverage](coverage.csv), [native edges](native-edges.csv), [boundaries](boundaries.csv),
[priority](priority.csv). Python extraction uses `--raw
results/proto-trace-arg-20261013-01`.

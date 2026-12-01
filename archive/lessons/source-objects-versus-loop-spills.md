# An original source object is not a demoted loop value

The [ACPI argument prototype/CSV](../../experiments/proto/acpi-argument-local-prefix-boundary/README.md)
retains `results/proto-acpi-argument-20261013-02/`. Its original eight-byte
alloca is used for stack-address bookkeeping. A lifetime end dominates the
only argument-loop header, but the generic cut enumerates that object with
its newly created SSA spills and aborts with `Unexpected spill user` for both
requested forms. No split module or resumption is produced.

The cut's load/store replacement is suitable for demoted values. This original
allocation also has lifetime and address uses; changing its storage address
would change a real source global before opcode validation. Lifetime ending
before a cut establishes neither permission to drop those effects nor a
need to encode the object as carried state. Separating original storage from
compiler-created spill slots is the unresolved structural question; it is
not a measured change to the representation of carried values.

The first attempt also passes the source stack pointer through a scalar-only
observer and rejects at 17 processed instructions. Preserving that typed store
in its fixed fixture slot exposes the real uncut jump-limit failure at 114,674.
Both attempts keep the prefix; 4,776 original native cases pass on each.
There are zero compiled executions, no product fix and no admission gain.

Inspect source object uses and lifetime relative to cut edges separately from
SSA spill users. Preserve original static allocation placement and address
identity; see [fixed storage](static-helper-scratch-allocation.md). A structural
construction repair would still need its own verifier and semantic evidence.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged limits and honest execution scope.

U's [construction repair/CSV](../archive/experiments/u-imports/prefix-locals-20261013.md)
keeps a fixed source object separate from demoted values only after checking
every address use against reachability from every resume header and a complete
dominating lifetime end. Its allocation moves to the physical entry; lifetime
and address effects stay on the initial path. Three host variants each complete
1,200 cases, with six refusal cases. The actual ACPI body, using the prototype's
diagnostic memory transport, emits a 64-byte record; step/group each match 7,960
separate-native KVM results. Stored stack addresses remain opaque observations,
without numerical cross-guest equality or a live-pointer proof. Six priority
loop implementations also retain named KVM admission. Original-entry completion
and WK acceptance are pending; original/BusyBox gains 0.

The first reader attempt in that repair rejects an unbounded map offset at
183/262 processed instructions. The fixture now uses an exact 32-bit offset
with truncation rejection for its smaller-than 32-bit array, then passes; this
is a diagnostic reader calculation, with no pointer or field permission.

The [October 14 ACPI name parser/CSVs](../experiments/proto/archive/loops/acpi-name-length-verified-steps/README.md)
uses that unchanged landed `prefixLocal` predicate for a second source body.
Its original eight-byte stack object and bookkeeping remain on the initial
path, separately from30 demoted values across three root/parent/segment cuts.
The conservative record is288 bytes. Separate KVM matches432 native originals
and864 compiled comparisons, including every one of55360 pending records.
The postprefix pointer remains distinct from the final scan position, while
count writes stay before suspension. Stack values remain opaque observations
at0/all-ones thresholds, not numerical cross-guest equality or live-pointer
authority. Raw `results/proto-acpi-name-length-20261014-05/` retains that scope;
no product predicate, original admission or live replacement gain is added.

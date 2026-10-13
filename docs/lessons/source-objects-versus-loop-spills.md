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
[AGENTS.md](../../AGENTS.md) owns unchanged limits and honest execution scope.

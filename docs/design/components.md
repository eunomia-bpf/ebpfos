# Components

A component is the named unit a user replaces. Functions and types remain
the safety units. A component is the tuple (members, entry points, owned
types, bindings), computed automatically from the image.

## Discovery

1. **Seeds.** Use Linux's static operations-table instances (`*_operations`,
   `*_ops`, `sched_class`, `proto`, …) and their methods, syscall groups,
   and the object files of a Kconfig feature or driver. Subsystem directories
   provide candidate groups.
2. **Members.** Seeds dominate a member in the call graph: every path from
   outside to it passes through those seeds. Resolve indirect edges to their
   target sets for this analysis. A helper shared by several components
   stays outside them, bound globally.
3. **Entry points.** Include seeds, members called directly from outside,
   and outside callers that inline members, unless the boundary is moved to
   include those callers.
4. **Owned types.** Include types whose fields only members write, or whose
   objects members allocate. Other components use typed pointers to them.
5. **Refinement.** Start with the deterministic, linear-time dominance
   partition, then use partition heuristics weighted by call frequency and
   shared-type writes. Keep seeds, hot edges inside, and reduce entry points
   and shared written types. A large component can split at an internal
   operations table. This is not an exact balanced-partition solver.

## Versions and operations

A version selects its member implementations and each owned type's layout
version. [Program tiers](staged-plan.md#program-tiers) apply to the members.
The BPF object packaging and entry link are defined once in
[linking.md](linking.md).

Users can list components, load a version, link or unlink it, bind it globally
or to a cgroup or newly created object, update it atomically, and migrate its
owned layouts. A transaction covers its entry points and table bindings.
Its closure must be complete or bound to declared native code; co-running
versions must agree on shared types; layouts must match or migrate.

## Switch points and coverage

Switch only component entry points: operations-table methods, syscall entries
and functions called directly from outside. Internal members are copies
inside the component version and call one another directly. Selection per
process or object uses these same entry points. Inlining across a boundary
makes the caller an entry point or moves the boundary.

Report replaceable components and the functions they cover. Keep the
function-level relinkable count as a secondary continuity measure.

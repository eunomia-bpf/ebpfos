# Components

A component is the unit a user replaces. Each function starts as its own
component; functions that cannot be replaced alone join the component they
are attached to. Functions and types remain the safety units. A component is
the tuple (members, entry points, owned types, bindings), computed
automatically from the image.

## Discovery

1. **Members.** Start with one function per component. Callers holding inline
   copies join the component of the inlined function. `noinstr` functions
   and functions without a patchable entry join their caller's component.
   Apply these attachments transitively.
2. **Entry points.** Include operations-table methods, syscall entries and
   members called directly from outside the component. Internal members
   need no separate patchable entry.
3. **Owned types.** Include types whose fields only members write, or whose
   objects members allocate. Other components use typed pointers to them.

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
process or object uses these same entry points. Callers holding inline
copies are members of the same component.

Every function compiled to eBPF must be dyn-linkable through its component.
Report functions compiled to eBPF first, then verified, trusted and native;
report component coverage through its entry points.

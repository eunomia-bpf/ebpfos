# Components

A component is the unit a user replaces. Each function starts as its own
component; functions that cannot be replaced alone become private copies in
each component that calls or holds them. Functions and types remain the safety
units. A component is the tuple (members, entry points, owned types, bindings), computed
automatically from the image.

## Discovery

1. **Members.** Each function with a patchable entry stays its own component.
   Inline, `noinstr` and unpatchable functions become private members of each
   caller or holder, transitively; they never merge their callers. A native-only
   holder or an unpatchable entry makes only its own component non-replaceable.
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

Users can list components, load a version, link or unlink it, select it with a
binding rule (global, per cgroup, per object and so on), update it atomically, and migrate its
owned layouts. A transaction covers its entry points and table bindings. A
new version of a shared member republishes every component holding it in one L1 transaction.
Its closure must be complete or bound to declared native code; co-running
versions must agree on shared types; layouts must match or migrate.

## Switch points and coverage

Switch only component entry points: operations-table methods, syscall entries
and functions called directly from outside. Internal members are copies
inside the component version and call one another directly. Selection per
process or object uses these same entry points. Each caller holding an inline
copy carries its own private member.

Every function compiled to eBPF must be dyn-linkable through its component.
Coverage is the six numbers of [measurement.md](../measurement.md); live-replaceable
counts replacement through component entry points.

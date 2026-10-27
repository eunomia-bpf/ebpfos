# Components

This section builds on "Components, data and versions" above. The function stays the unit of compilation and verification. The component is the unit a user replaces.

- **What a component is.** A named set of functions, formed automatically from what Linux declares:
  - the implementation of an operations table, meaning every static instance of an `*_operations`, `*_ops` or `sched_class` structure together with the functions stored in it;
  - a syscall group;
  - the object files of one Kconfig feature or driver;
  - a subsystem directory.

  Hot call edges are kept inside a component. A component also lists the types whose fields its functions own.
- **Component version.** For each member function, one of three versions: the original native one, a verified eBPF one, or a staged native one built from changed source. Each owned type carries its layout version.
- **Operations.**
  - list components;
  - load a version (compile and verify, or a native build);
  - link it, which is one transaction over every member entry and its operations-table bindings;
  - bind it globally, per process (a cgroup) or per object (at creation);
  - update it atomically;
  - unlink it;
  - change a layout through the migration epoch for its owned types.
- **Aligned with eBPF.** A component version is one BPF object with one program per member, opened through a libbpf skeleton.
  - Linking creates one multi-target bpf_link, like `kprobe_multi`, that wraps the journal. Its update is `BPF_LINK_UPDATE`, it detaches like any link, and it can be pinned in bpffs.
  - Per-process selection is a cgroup attachment.
  - Per-object binding is an operations-table object typed automatically from the Linux structure's BTF, in the style of struct_ops but with no hand-written interface.
  - bpftool lists components, versions and bindings.
  - Native versions use the same interface, are marked as staged exceptions and need privilege.
- **Checks at link time.**
  - Each member gets the existing checks.
  - The component as a whole must have its closure complete or bound to native code.
  - Co-running versions must be compatible on the types they share.
  - Owned layouts must match, unless a migration epoch runs.

The interface is defined in [linking.md](linking.md).

## Switch points are component entry points (supplement, 2026-10-27)

Operator: "我们的切换点应该不需要任意函数, 而是 component 吧? 不需要强迫所有都能切换?"

- **Where switching happens.** Only at a component's entry points. These are:
  - its operations-table methods;
  - its syscall entries;
  - the functions that code outside the component calls directly.

  Most of these are already dispatched indirectly (syscall tables, operations tables) or already carry the ftrace entry NOP.
- **Internal functions.** A component's internal functions are not switched one by one. A component version contains its own copies of them, called directly inside the version. A `notrace` or `noinstr` internal function, or one that was inlined, needs no entry NOP of its own.
- **Inlining across components.** When code outside the component inlined one of its functions, the inlining caller becomes an entry point of the component, or the boundary is drawn so that it includes that caller.
- **Per-process and per-object selection.** This happens at the same entry points, so internal direct calls need no per-process mechanism of their own.
- **Coverage.** Coverage is reported per component: how many components are replaceable, and how many functions they cover. The function-level relinkable count stays as a secondary number, for continuity.

## Defining a component (supplement, 2026-10-27)

A component is the tuple (members, entry points, owned types, bindings), computed from the image without anything written by hand.

1. **Seeds.** Seeds come from what Linux declares:
   - each static instance of an operations structure (`*_operations`, `*_ops`, `sched_class`, `proto`, …) together with the functions stored in it;
   - each syscall group;
   - the object files of one Kconfig feature or driver.
2. **Members.** A function belongs to the component when every path to it from outside passes through the component's seeds. Formally, the seeds dominate it in the call graph, with indirect calls resolved to their target sets. A helper reached from several components belongs to none of them. Such helpers stay shared and are bound globally.
3. **Entry points.** The entry points are:
   - the seeds;
   - any member called directly from outside the component;
   - any caller outside the component that inlined a member, unless the boundary is moved to include that caller.
4. **Owned types.** A component owns the types whose fields are written only by its members, or that its members allocate. Other components read those types through typed pointers.
5. **Granularity.** Hot call edges are kept inside a component. A component that is too large can be split at an internal operations table.

**Boundary refinement (supplement, 2026-10-27).** Dominance gives the first partition. It is linear-time and deterministic. Boundaries are then adjusted the way a constrained minimum cut would place them:
- the edges cut are weighted by call frequency and by writes to shared types;
- each component keeps its seeds;
- the objective is fewer entry points and fewer shared written types.

This uses standard partition heuristics, not an exact solver. Balanced partitioning is NP-hard. Maximum cut is not the relevant problem.

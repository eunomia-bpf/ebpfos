# Shared data

Shared data is unchanged from the design ("Components, data and versions", "Per-process kernels"):
- Data stays where it is, in one memory, typed by BTF. Every version reads and writes the same objects.
- A type's version is the hash of its BTF layout, and each shared type has one live version. Linking refuses a version compiled against another layout.
- A version's write authority is the set of fields its own source writes.
- Globals and per-CPU data are accessed in place, through typed globals and the per-CPU KOperations. They are never copied.

In the staged plan:
- Layout changes are required, through the design's epoch-with-migration path:
  1. quiesce the functions that touch the layout;
  2. migrate every live object with the BTF-generated migration;
  3. publish every function compiled against the new layout together;
  4. roll back on any failure.

  For large populations, migration runs per object on first access, using a version tag. The path is not implemented yet. Until it is, a layout change is refused at link time.
- For a changed version, the differential contract requires that every effect that depends on the change stays within the original's effects.
- Versions that run at the same time, per process or per object, must agree on the locks, RCU, reference counts and field invariants of the objects they share. The co-running compatibility check refuses a binding that does not.

## When a shared layout must change (supplement, 2026-10-27)

Most versions change no layout: data stays in place and nothing moves. When a new version needs a shared type to change, the options are tried in this order:

1. **Same fields, different offsets** (a version compiled against an older or newer layout). The field accesses are relocated at load time against the running kernel's BTF, using standard CO-RE relocations from libbpf. A native version is simply rebuilt against the current headers.
2. **Added fields.** The new fields go into a side table keyed by the object, like livepatch shadow variables, so existing objects are not moved. They are created on first use and freed with the object.
3. **Changed meaning or representation.** The migration epoch runs: quiesce, migrate every live object with the BTF-generated migration, publish every user together, and roll back on failure. For large populations, objects are migrated one at a time on first access, with a version tag.
4. **Otherwise** the link is refused.

Only steps 2 and 3 do any work at run time, and only at link or update time or on an object's first access. Nothing is added to ordinary calls.

## Why objects are accessed in place and not through maps (supplement, 2026-10-27)

A replaced function must act on the kernel's own objects (`task_struct`, `inode`, `sock`, …). Native code and other components hold pointers to those objects, and the objects embed locks, list links and reference counts.
- **Maps would copy them.** Copies lose aliasing: two pointers to one inode would lead to two copies. Locks and list links cannot be copied. Every boundary would need copying in and out, and the copying would be wrong and slow. Our earlier representation of Linux globals as private map memory was exactly this failure, and it was the largest failure class until it was removed.
- **Accessor calls cost too much.** Calling a native getter or setter for every field access is safe, but it adds a call per access, which violates P6.

So access is in place, and the verifier carries the safety:
- **Reads** are typed loads within the BTF layout. A pointer whose validity is not proved is read with the stock fault-handled load (option A), so a read never crashes.
- **Writes** are allowed only:
  - through a trusted pointer of the exact BTF type, inside the field;
  - with a value of the field's type;
  - to fields in the function's write authority, taken from the original source (option F widens this to the type level).
- **Locks, allocation and reference counts** go through the native primitives as kfuncs, with acquire and release pairing checked.
- **Atomics and ordering** keep the source memory model.

Proving pointer origin, nullness, lifetime and write authority is what makes verification hard. This is the research problem; it cannot be avoided without giving up in-place replacement. Maps are used only for side tables that hold added fields.

## Hybrid object access (decision, 2026-10-27)

Operator: "那就混合方案, 尽量保证最小修改".

- **Scalar fields of owned types.**
  - The rule applies to the types a component owns (components.md, Defining a component).
  - The verifier treats a trusted pointer to such an object as a bounded region of `sizeof(type)`, and scalar loads and stores anywhere inside it are allowed. No per-field type match and no copy are needed; access stays direct.
  - Write authority for these fields is type-level (option F).
- **Pointer fields** keep the typed rules:
  - a load yields a typed pointer;
  - a store must write a pointer of the field's type, or NULL.
- **Object lifetime** keeps the existing RCU and reference-count rules.
- **The change is minimal.** It adds one generic verifier rule that reuses the existing bounded-memory checking, keyed by a BTF tag on owned types that the compiler emits. Nothing is added at run time, and no other verifier logic changes.

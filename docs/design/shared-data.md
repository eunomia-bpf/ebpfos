# Shared data

Shared objects follow the frozen design, with the current scope and layout rules below:
- Data stays where it is, in one memory, typed by BTF. Every version reads and writes the same objects.
- A type's version is the hash of its BTF layout, and each shared type has one live version. Linking refuses a version compiled against another layout.
- A version's baseline write authority is the set of fields its source writes; [option F](verifier-scope.md) widens it to those types, including the owned-scalar rule below.
- Globals and per-CPU data are accessed in place, through typed globals and the per-CPU KOperations. They are never copied.

Changed versions satisfy the differential effects contract: every effect
depending on the change stays within the original's effects. Co-running
versions must agree on locks, RCU, reference counts and field invariants;
incompatible bindings are refused.

## When a shared layout must change

Most versions change no layout: data stays in place and nothing moves. When a new version needs a shared type to change, the options are tried in this order:

1. **Same fields, different offsets** (a version compiled against an older or newer layout). The field accesses are relocated at load time against the running kernel's BTF, using standard CO-RE relocations from libbpf. A native version is simply rebuilt against the current headers.
2. **Added fields.** The new fields go into a side table keyed by the object, like livepatch shadow variables, so existing objects are not moved. They are created on first use and freed with the object.
3. **Changed meaning or representation.** The migration epoch runs: quiesce, migrate every live object with the BTF-generated migration, publish every user together, and roll back on failure. For large populations, objects are migrated one at a time on first access, with a version tag.
4. **Otherwise** the link is refused.

Only steps 2 and 3 do any work at run time, and only at link or update time or on an object's first access. Nothing is added to ordinary calls.

## Why objects are accessed in place and not through maps

A replaced function must act on the kernel's own objects (`task_struct`, `inode`, `sock`, …). Native code and other components hold pointers to those objects, and the objects embed locks, list links and reference counts.
- **Maps would copy them.** Copies lose aliasing: two pointers to one inode would lead to two copies. Locks and list links cannot be copied. Every boundary would need copying in and out, and the copying would be wrong and slow. Our earlier representation of Linux globals as private map memory was exactly this failure, and it was the largest failure class until it was removed.
- **Accessor calls cost too much.** Calling a native getter or setter for every field access is safe, but it adds a call per access, which violates P6.

So access is in place, and the verifier carries the safety:
- **Reads** follow the typed-pointer and owned-scalar rules. Option A permits stock fault-handled BTF loads when validity is not proved; it does not prove a live object.
- **Typed writes**, except owned scalar fields covered below, are allowed only:
  - through a trusted pointer of the exact BTF type, inside the field;
  - with a value of the field's type;
  - to fields in the function's write authority, taken from the original source (option F widens this to the type level).
- **Locks, allocation and reference counts** go through the native primitives as kfuncs, with acquire and release pairing checked.
- **Atomics and ordering** keep the source memory model.

Proving pointer origin, nullness, lifetime and write authority is what makes verification hard. This is the research problem; it cannot be avoided without giving up in-place replacement. Maps do not replace kernel objects; side tables hold added fields.

## Hybrid object access

- **Scalar fields of owned types.**
  - The rule applies to the types a component owns ([component discovery](components.md#discovery)).
  - The verifier treats a trusted pointer to such an object as a bounded region of `sizeof(type)`, and scalar loads and stores anywhere inside it are allowed. No per-field type match and no copy are needed; access stays direct.
  - Write authority for these fields is type-level (option F).
- **Pointer fields** keep the typed rules:
  - a load yields a typed pointer;
  - a store must write a pointer of the field's type, or NULL.
- **Object lifetime** keeps the existing RCU and reference-count rules.
- **The change is minimal.** It adds one generic verifier rule that reuses the existing bounded-memory checking, keyed by a BTF tag on owned types that the compiler emits. Nothing is added at run time, and no other verifier logic changes.

## Implementation evidence

The epoch is required as part of dyn link. Current
[V migration results](../../experiments/v-linking/composition-20261028/analysis.md)
and [RT callback results](../../experiments/rt-linking/results.csv) are scoped
fixture evidence. Complete source/shared-type and owned-layout admission,
dynamic or pointer populations, per-object/cgroup layouts and first-access
migration remain open. Refuse a requested layout change outside implemented
and checked support; do not infer general migration from a fixture.

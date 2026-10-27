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

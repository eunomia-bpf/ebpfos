# Retarget an operations store in an original constructor

`ops_constructor.cpp` is a C++ LLVM transformation. Given one original Linux
definition and a typed projection supplied by an object owner, it replaces
stores of a constant operations table with the owner's table address.
The projection is inlined at each selected store. No wrapper calls the original
constructor and then overwrites its result.

```sh
clang++-18 -O2 ops_constructor.cpp \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    transformutils linker ipo analysis) -std=c++17 -o ops-constructor
./ops-constructor --input original.bc --projection owner.bc \
  --lens owner_operations --name bound_constructor \
  --out bound.bc --report bound.json
```

The input contains one extracted definition and a constant record table
definition. Its ordinary native dependencies remain declarations resolved by
the image linker; the output does not emit another copy of the original table.
The compiler selects the unique definition and constant record table stored
into its arguments. `--function` and `--table` can select them explicitly;
automatic selection refuses multiple candidates. Every selected table store
must address a constant, complete direct field of an argument's source record.
The field must be a pointer to the table's declared record type. Casts into
scalar storage, another record pointer, an interior byte or a dynamic offset
refuse even when the constructor and table are selected explicitly.
Modules containing module assembly require the normal closure compiler and are
refused. The original constructor's arguments are pointers; the projection has
the same arguments and returns the address of a record field. It is one basic
block containing only pointer loads, GEPs, bitcasts, debug intrinsics and return.
Atomic/volatile loads, calls, writes, arbitrary computations and projections
rooted in globals are refused. Source record declarations must have the same
nominal identity and size, and LLVM must unify their layouts at linking.
Equal opaque pointer widths alone do not establish that identity.

The owner supplies a real C projection using the same configured headers as
its allocation, or a [BTF-generated field path](ops-projection.md). It establishes that the returned table is already bound and
that normal object references keep the table and immutable view alive. The
constructor arguments and original table store must be valid under that
contract. This transformation does not discover ownership, grant pointer or
write authority, validate arbitrary source/header mixtures, close an assembly
dependency or prove an ops-table identity classification safe to change.

The projection executes only where the original store executes. All original
branches, calls and other stores remain; function memory effects include the
projection reads. The destination must be unpublished, or protected by its
existing publication protocol. Ordinary calls through the finished operations
table have no new instructions.

`test_ops_constructor.py` builds host C/LLVM fixtures and compares original
and transformed behavior over 64 cases, including a NULL owner on the original
refusal path. It also rejects another equally sized record, a writing lens and
a global-rooted lens. `test_ops_publication.py` also retains four inputs the
previous compiler accepted, checks their refusal in both selection modes and
in the projection compiler, and compares inferred/explicit bitcode. These are host diagnostics. The PP
[KVM analysis](../../../archive/experiments/pp-process-versions/constructor-analysis.md)
uses the original Linux mmap constructor, a native diagnostic file owner and
verified per-process policy graphs. Admission of the constructor as eBPF,
general owner lifetime and selection across unextracted modules remain open.
The [publication KVM analysis](../../../archive/experiments/pp-process-versions/publication-analysis.md)
uses source-selected constructor and table names as well as the source-derived
owner association; the factory entry itself is still supplied explicitly.

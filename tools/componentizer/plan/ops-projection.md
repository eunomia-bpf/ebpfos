# Compile an owner field path from BTF

`ops_projection.cpp` generates the read-only LLVM projection consumed by
[`ops_constructor.cpp`](ops-constructor.md). The constructor argument's source
declaration identifies the starting record. Each named path member must be a
complete ordinary pointer field; its source offset and pointee identity must
match the input BTF. The final owner contains the selected operations record.
The generated code loads the pointer fields and takes that embedded record's
address. It contains no function or member cases specific to Linux.

With `--owner-source factory.bc --factory source_factory`, the compiler derives
the path, owner record and operations member instead of taking `--path`,
`--owner` and `--member`. It joins a source pointer declaration, a direct
`noalias` allocation with a constant `allocsize` extent, an embedded table
address and a pointer publication store in the selected factory. A factory
inlined into another function is selected through its source debug scope.
The constructor's actual pointer loads supply the route to the publication
record. It does not search every possible path through the kernel type graph.
Multiple associations refuse; the association establishes no lifetime proof.

```sh
clang++-18 -O2 ops_projection.cpp -I /path/to/linux/tools/lib \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter) \
  -std=c++17 /path/to/libbpf.a -lelf -lz -lzstd -o ops-projection
./ops-projection --input original.bc --function source_constructor \
  --table original_operations --btf source-image \
  --owner-btf owner.btf --argument 0 --path file.private_data \
  --owner policy_file --member mapping_operations --name owner_operations \
  --out owner.bc --report owner.json
```

The source bitcode has debug type declarations and a constant record table.
As in the constructor pass, `--function` and `--table` may be omitted for a
unique constructor definition and constant table publication. Both passes
share the source-field selection code in `ops_publication.h`; each publication
must target a constant, complete pointer field of the table's source type.
The source-image BTF describes the same source ABI. Owner BTF comes from the
object implementing its allocation; the owner member has the source table's
nominal identity and size, and the projection uses its actual LLVM record type.
The owner name and field path are supplied explicitly or derived from that
source association; allocation and lifetime correctness still follow the owner.
A final `void *` may bridge to that declared owner; a typed pointer must match
the owner name and size. This does not establish lifetime,
nonnullness, or that another source/header combination is safe.

Missing/ambiguous records or members, pointer-to-pointer roots, scalar paths, bitfields, incomplete
pointer storage, source/BTF offset drift, volatile/restrict/type-tag contracts
and a different target record refuse. Loads use byte alignment. The constructor
pass still checks the projection's instructions and argument origin and inlines
it only where the original store executes. Ordinary policy calls are unchanged.

`test_ops_projection.py` includes a same-size source/BTF offset disagreement
and 64 host comparisons of original and generated constructors, including a
NULL owner on the source refusal path. These are host diagnostics. The PP
[KVM analysis](../../../archive/experiments/pp-process-versions/projection-analysis.md)
reports the native diagnostic constructor with verified per-process policies;
it gives no eBPF admission credit to the constructor or projection.
`test_ops_owner.py` additionally checks allocation/publication associations,
ambiguous table fields, metadata isolation and original constructor effects.
The [source-discovery KVM analysis](../../../archive/experiments/pp-process-versions/owner-analysis.md)
retains its failures and results.

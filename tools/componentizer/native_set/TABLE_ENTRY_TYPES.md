# Retaining callable table-entry types

`complete_table_entry_types.cpp` takes `native.bc actual-vmlinux out.btf report.json`.
Build it with LLVM core/IRReader/Object and libbpf. Pass its output BTF to the
existing native-image relinker before component intake. No function list is
required: it scans homogeneous pointer arrays with a retained BTF VAR and
FUNC_PROTO, including exact offset-zero single-field storage wrappers.

Optimized wrappers can inherit an inlined callee's DISubprogram instead of their
own callable signature. The tool only appends a missing FUNC when the actual
ELF table cell names the same function and the original LLVM definition has the
same physical C ABI. Used pointer arguments, pointer results and hidden ABI
arguments require further source obligations and are refused. Existing type IDs
and strings stay byte-identical. New FUNC records alone grant no kfunc
registration, verifier admission or runtime publication; those checks still run.
The syscall-table probe and controls are recorded in
[the sleeping-frame experiment](../../../experiments/rt-live/task-sleeping-analysis.md).

The component linker's cold ABI audit also accepts a wholly unused erased i64
address of a complete object when its nominal type, qualifiers, tags and complete
allocation extent agree. It does not require unrelated nested field layouts to
agree for a register that has no uses. Any executable use retains the full
existing checks. The audit neither rewrites IR nor grants pointer access. Field
authority and the kernel verifier remain authoritative for all accesses.

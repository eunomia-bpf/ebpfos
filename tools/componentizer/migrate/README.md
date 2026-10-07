# BTF migration compiler

`version_pass.cpp` reads old/new BTF through libbpf and emits
`gm_migrate_generated` as LLVM bitcode. It copies unchanged byte-aligned
fields and zeros added fields. Unsupported layout changes are refused.

Build with `build-version-pass.sh OUTPUT`. Test with
`python3 test_version_pass.py OUTPUT`. Native execution in this test is a
host diagnostic of the generated algorithm; end-state migration must be
compiled to eBPF and admitted with its complete runtime closure.

The caller must establish allocation extents, object identity and lifetime.
The component runtime must quiesce every function touching the changed type,
migrate all live objects, publish one layout version, and roll back on failure.
This compiler alone establishes none of those runtime obligations.

Native arena migration/accessor routes have been removed. Their recorded
measurements remain in `docs/history/`; see [design](../../../docs/design.md).

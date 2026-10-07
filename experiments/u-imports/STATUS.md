# U — whole-image effect rules, 2026-10-07

| Rule / step | Whole-image output | Newly admitted | Differential test |
| --- | --- | --- | --- |
| Exact scalar field declarations from IR/BTF | 9,323 stores / 2,725 functions; table not wired into WK | Unmeasured | 25 host controls; no new admission claim |
| Late `cttz` expansion after O2 bitmap recognition | Core RCU example reaches later assembly failures | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 4 values, zero mismatches; unchanged `_find_first_bit`; canonical load passes |
| Late ordinary dynamic `memcpy` / `memset` expansion after O2 loop recognition | Exact same `slab_alloc_node` unit: baseline unsupported `memset` → BPF object emitted | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 160 bytes, zero mismatches; both transfer bodies admitted; canonical load passes |

- Memory rule: [compiler](../../tools/componentizer/idioms/memory_loops.cpp),
  [host controls](../../tools/componentizer/idioms/test_memory_loops.py).
  Ten shape controls and 16,705 host byte cases pass before/after/O2.
  Constants, volatile transfers and overlapping `memmove` keep their existing lowering.
  Raw: results/u-memory-late-20261007.tar.gz (commands, identities, both KVM logs,
  canonical load, exact core before/after, rejected first test-harness attempt).
  Transfer-family execution is private caller context; no allocator execution claim.
- Bitmap raw: results/u-cttz-late-20261007.tar.gz;
  [compiler](../../tools/componentizer/whole_kernel/lower_cttz.cpp).
- Field table raw: results/u-field-write-table-20261007.tar.gz;
  [consuming API](../../tools/componentizer/idioms/field-write-table.md).
  Unioning linked functions' declarations would violate per-function write authority.
- Current whole-image admitted and closure-complete counts: pending WK's first full
  load result. Neither codegen improvement is credited as an admission increase.
- Native coexistence removal is complete; [inventory](../../docs/history/2026-10-06-transitional-removal.md).
  Earlier scoped closure results remain historical, outside the WK gradient.

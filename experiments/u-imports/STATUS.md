# U — whole-image effect rules, 2026-10-08

| Rule / step | Whole-image output | Newly admitted | Differential test |
| --- | --- | --- | --- |
| Exact scalar field declarations from IR/BTF | 9,323 stores / 2,725 functions; table not wired into WK | Unmeasured | 25 host controls; no new admission claim |
| Late `cttz` expansion after O2 bitmap recognition | Core RCU example reaches later assembly failures | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 4 values, zero mismatches; unchanged `_find_first_bit`; canonical load passes |
| Late ordinary dynamic `memcpy` / `memset` expansion after O2 loop recognition | Exact same `slab_alloc_node` unit: baseline unsupported `memset` → BPF object emitted | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 160 bytes, zero mismatches; both transfer bodies admitted; canonical load passes |
| LLVM overlap-aware dynamic `memmove` expansion | 113 move sites expanded in the whole IR; core `record_print_text` and `widen_string` now emit | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 80 bytes, both overlapping directions, zero mismatches; canonical load passes |
| Constant `memcpy` / `memset` larger than 1,024 bytes become LLVM loops | Whole IR: 37 copies / 40 clears; same `early_ioremap_init` unit changes unsupported `memset` → emitted BPF | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 2,208 bytes, zero mismatches; both transfer bodies admitted; same object passes canonical stock load |

- Memory rule: [compiler](../../tools/componentizer/idioms/memory_loops.cpp),
  [host controls](../../tools/componentizer/idioms/test_memory_loops.py).
  Twenty shape controls and 33,922 host byte cases pass before/after/O2.
  Small constants, constant moves, volatile transfers and non-default-address-space moves retain their lowering.
  Raw: results/u-memory-late-20261007.tar.gz (commands, identities, both KVM logs,
  canonical load, exact core before/after, rejected first test-harness attempt).
  Move raw: results/u-memmove-20261007.tar.gz (whole-image pass, core before/after,
  host controls, native/BPF execution and fresh canonical admission).
  Constant-transfer raw: results/u-memory-constants-20261007.tar.gz (same-input
  before/after, whole-IR pass, host controls, separate KVM runs, canonical load).
  The first loader attempt overflowed its 4 MiB diagnostic buffer; a 32 MiB
  test-runner buffer admits identical bytecode, with verifier budgets unchanged.
  Transfer-family execution is private caller context; no allocator/printk execution
  claim. Dynamic pointer-order comparisons still need a stock-verifiable form.
- Bitmap raw: results/u-cttz-late-20261007.tar.gz;
  [compiler](../../tools/componentizer/whole_kernel/lower_cttz.cpp).
- Field table raw: results/u-field-write-table-20261007.tar.gz;
  [consuming API](../../tools/componentizer/idioms/field-write-table.md).
  Unioning linked functions' declarations would violate per-function write authority.
- Current whole-image admitted and closure-complete counts: pending WK's first full
  load result. No codegen improvement is credited as an admission increase.
- Native coexistence removal is complete; [inventory](../../docs/history/2026-10-06-transitional-removal.md).
  Earlier scoped closure results remain historical, outside the WK gradient.

# U — whole-image effect rules, 2026-10-08

| Rule / step | Whole-image output | Newly admitted | Differential test |
| --- | --- | --- | --- |
| Exact scalar field declarations from IR/BTF | 9,323 stores / 2,725 functions; table not wired into WK | Unmeasured | 25 host controls; no new admission claim |
| Late `cttz` expansion after O2 bitmap recognition | Core RCU example reaches later assembly failures | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 4 values, zero mismatches; unchanged `_find_first_bit`; canonical load passes |
| Late ordinary dynamic `memcpy` / `memset` expansion after O2 loop recognition | Exact same `slab_alloc_node` unit: baseline unsupported `memset` → BPF object emitted | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 160 bytes, zero mismatches; both transfer bodies admitted; canonical load passes |
| LLVM overlap-aware dynamic `memmove` expansion | 113 move sites expanded in the whole IR; core `record_print_text` and `widen_string` now emit | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 80 bytes, both overlapping directions, zero mismatches; canonical load passes |
| Constant `memcpy` / `memset` larger than 1,024 bytes become LLVM loops | Whole IR: 37 copies / 40 clears; same `early_ioremap_init` unit changes unsupported `memset` → emitted BPF | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 2,208 bytes, zero mismatches; both transfer bodies admitted; same object passes canonical stock load |
| Scalar 32/64-bit `ctlz` expansion, including after O2 | Whole IR: 67 sites; identical-input replay of all eight WK `ctlz` failures: 0 → 8 emitted, including core `seq_put_hex_ll` | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 4 values, zero mismatches; count and hexadecimal-width family; same object passes canonical stock load |
| MC-decoded LOCK arithmetic with zero/sign output, separate effect lowering | Whole IR: 3 newly lifted flag sites in `prepare_kernel_cred`, `rcu_barrier`, `rcu_barrier_tasks`; 186 volatile atomic sites across 129 functions | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 40 values and 40,000 concurrent calls, zero mismatches; same object admitted on canonical image |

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
- Leading-count raw: results/u-ctlz-20261008.tar.gz; 16 shape controls and
  279,152 host value cases; zero-defined and zero-poison forms. No execution
  claim for the eight original bodies. The memory-cluster replay, recorded in
  results/u-memory-cluster-20261008.tar.gz, clears the first memory blocker in
  132/210 rows (five core functions), with no compilation regressions.
- Field table raw: results/u-field-write-table-20261007.tar.gz;
  [consuming API](../../tools/componentizer/idioms/field-write-table.md).
  Unioning linked functions' declarations would violate per-function write authority.
- LOCK raw: results/u-locked-effects-20261008.tar.gz;
  [effect lowering](../../tools/componentizer/idioms/x86_locked_effects.h),
  [controls](../../tools/componentizer/idioms/test_x86_locked_effects.py).
  Twenty shapes / eight exclusions / 2,002,000 host comparisons pass. One
  exact-width `atomicrmw volatile seq_cst` supplies both the memory effect and
  the wrapping result's flags; no racing reload. P owns MC decoding. Aligned
  32/64-bit accesses only; unsupported flags, subword, GS and unaligned forms
  remain explicit failures. The first KVM harness hit an unrelated array-bound
  rejection, retained in raw evidence; corrected input indexing passes. These
  are instruction-family executions, not executions of the three kernel bodies.
- The opcode cluster contains 130 `CTTZ_ZERO_UNDEF` rows covered by the landed
  late expansion, 149 `RETURNADDR`, nine `FRAMEADDR`, and one `CTLZ_ZERO_UNDEF`.
  Return/frame addresses need a compiled call-frame/code-address contract;
  replacing them with zero or native-caller helpers would change semantics.
  The ctlz/eight-failure work is finished at `061415c8`; no further replay work.
- Latest WK full result (`5e5fe1f5`): 13,623 compiled, 391 admitted and 294
  closure-complete / 20,965. Its isolated mutable globals were private during O2;
  the new full run preserves shared-state visibility. Rule-specific admission
  changes remain unmeasured; codegen improvements are not admission increases.
- Native coexistence removal is complete; [inventory](../../docs/history/2026-10-06-transitional-removal.md).
  Earlier scoped closure results remain historical, outside the WK gradient.

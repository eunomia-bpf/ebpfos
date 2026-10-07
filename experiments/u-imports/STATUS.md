# U — whole-image effect rules, 2026-10-07

| Rule / step | Whole-image output | Newly admitted | Differential test |
| --- | --- | --- | --- |
| C++ exact scalar field declarations, including loaded BTF pointer-field paths | 9,323 stores / 2,725 functions | Unmeasured; WK's first full table not yet published | 25 host controls; no new KVM/admission claim |
| Late `cttz` lowering after O2's bitmap-scan recognition | Removes recreated 32/64-bit intrinsics; core RCU example reaches later assembly failures | Pending next full WK run; candidate, not accepted | Separate four-vCPU native/BPF KVM: 1,024 pairs, 4 values each, zero mismatches; unchanged `_find_first_bit` body; fresh canonical load passes |

- Late rule: [compiler](../../tools/componentizer/whole_kernel/lower_cttz.cpp),
  [8 host controls](../../tools/componentizer/whole_kernel/test_cttz.py).
  Raw results/u-cttz-late-20261007.tar.gz. Same representative object fails
  baseline codegen at LLVM opcode 191, then compiles and loads with this rule.
- WK's interrupted diagnostic prefix had 70 such first errors among 7,580
  measured rows. This is neither a full-image count nor 70 admissions.

- [Build output and consuming API](../../tools/componentizer/idioms/field-write-table.md).
  All 20,965 canonical IR functions processed once; 65,590 write sites.
- 2,569 exact source-global stores and 14,006 stack stores reported separately;
  39,692 sites unresolved. Tables preserve the supplied BTF IDs.
- Source stores, atomics, volatility, addresses and control flow are unchanged.
  No pointer trust/lifetime, runtime bounds check, native import or verifier change.
- WK does not consume the table yet: L1 permissions are per program; merging
  linked functions' declarations would violate per-function authority.
- Kernel/native coexistence removal remains complete at `f8a56e728`;
  [inventory](../../docs/history/2026-10-06-transitional-removal.md).
- Earlier private write/counter evidence remains 73 compiled/admitted/running;
  [linear result](KFIFO-LINEAR-CLOSURES.md). This is historical scoped coverage,
  not the new WK gradient or arbitrary-context admission.
- The unsigned-minimum prototype was reverted: zero admission gain and
  32-byte FIFO verifier work 25,093→86,849 instructions. Its 16-byte caller
  still rejects. Raw results/u-kfifo-minimum-20261007.tar.gz; unused build removed.
- Current whole-image admission and closure-complete headline: pending WK.
  No effect rule is accepted without a whole-image increase plus separate
  native/BPF KVM differential evidence. No new closure fixture is being built.
- Whole-image raw: results/u-field-write-table-20261007.tar.gz.
  Retained outputs/tool: .build/u-field-write-table/; canonical inputs referenced.

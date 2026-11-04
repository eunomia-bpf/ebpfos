# Native struct-pointer types across global BPF calls, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ BTF pass now preserves named native struct-pointer parameters across
generated global export calls with the stock `arg:untrusted` declaration tag.
In the paired KVM load, this adds **one admission**, `vruntime_eligible`:
**150 compiled / 7 accepted**, versus 150 / 6 without the call-type rule.
No composed execution was measured.

The stock tracing context supplies a typed `sched_entity` pointer, but the
generated global export's plain pointer prototype becomes `PTR_TO_MEM` in
stock global-call checking. The caller then attempts a 256-byte generic
memory access and fails at its embedded `load_weight`, before verification
reaches the source body. The ordinary BTF struct prototype alone does not
preserve that native pointer kind across the global call.

The compiler now attaches `arg:untrusted` to the generated parameter's normal
LLVM debug annotation. LLVM emits a standard BTF DECL_TAG. The stock checker
resolves the native struct type and checks the caller and body against that
untrusted pointer contract. It grants no pointer trust, ownership, allocation
proof or write permission. The source body, executable sections, checker and
limits are unchanged.

Eligibility requires a generated native-ABI export with its matching stock
fentry admission root, a unique native BTF function, the actual LLVM ABI, and
a complete matching source/native parameter graph. Existing argument
contracts are preserved. Unknown/void, incompatible and anonymous pointees
are skipped. An intermediate tag on `__file_ref_put`'s anonymous record
exposed a stock native-type resolution failure; the final rule skips that
case and retains its preceding rejection. Normal source definitions are not
rewritten from a guessed type.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-export-20261005.tar.gz](../../results/v-btf-export-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-call-types).

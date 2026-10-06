# Dynamic memset lowering: BusyBox set result

LLVM 18's BPF backend rejects a runtime-length `llvm.memset`. The compiler
driver now retries that exact backend failure with LLVM's
`expandMemSetAsLoop` utility, which emits an equivalent byte-store loop and
removes the original intrinsic. Constant-length stores and successful BPF
objects keep their original path. The generated loop has no imposed length
cap; the stock verifier decides whether a particular use is admissible.

| Same-image BusyBox set | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Latest 999-function baseline | 248 | 80 |
| With dynamic memset retry | 251 | 81 |
| Change | **+3** | **+1** |

The latest complete baseline is
`results/p-tzcnt-20261003/full/candidate-shared/coverage.tsv`. All five
selected functions with the backend's `memset` error were recompiled in
paired arms from its linked IR. Three new objects and the `rw_verify_area`
control were loaded in a real four-vCPU KVM guest on the matching image
(SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`).
Both guests reached `F_GUEST_END`. The control object matches the baseline
byte-for-byte (SHA-256 `7be487d80b1cb76a7fadaaa47b2fa72e46220411f1c4cd0368980f8014c535e8`).
The other 993 rows and their previous guest admissions are retained in the
combined 999-row table. This is incremental recomputation, not a fresh
999-function compilation.

`prepend` is the new admission. `prepend_name` emits BPF and fails a verifier
memory-access check; `prepend_path` emits BPF and fails external BTF
resolution. `d_path` advances to an indirect-call assembly blocker;
`kmem_cache_alloc_from_sheaf_noprof` still has another backend failure.
A host fixture checked lengths 0 through 512, including both surrounding
guard bytes, and the lowered fixture emitted BPF assembly. No verifier rule
or budget changed. Admission is a synthetic load check, not live BusyBox
execution or composed substitution.

Raw paired and combined coverage, compiler logs, compressed KVM consoles,
host fixture, and counts: `results/r-dynamic-memset-20261003/`.

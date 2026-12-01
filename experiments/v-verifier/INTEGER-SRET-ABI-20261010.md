# Integer records with native hidden result storage

| Generic compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Make an integer record's existing native `sret` argument explicit; preserve logical return types, physical storage and parameter indices | Scoped canonical stock: `build_open_how` independently admitted. Both it and `rtc_ktime_to_tm` now compile. WK containing-run delta pending | Actual `build_open_how`: 4,096 separate native/eBPF KVM pairs, all 24 returned bytes equal; 2,056 records, 1,247 nonzero modes, both flag paths |

WK `110731` reports zero admission losses; its successor remains active.
The two eligible direct compile barriers were selected from WK `132432`'s
per-function compiler checkpoint. Its other remaining aggregate records carry
pointers or have preceding register-fragment rules awaiting a containing run.
No additional pointer-provenance or kernel-object write contract is introduced.

LLVM rejects the hidden result convention even with a void IR return. The
compiler retains all original output writes and call operands, removes that
native ABI attribute on both endpoints and emits the exact compiler-owned
result extent in BTF. Extracted declarations retain the original C result.
Host checks cover 24/36-byte records, unchanged native ABI, repeat lowering,
seven exclusions and separate-unit logical/physical mismatch refusals.
Existing integer-register controls still pass.

Canonical stock/native Linux 7.1.8 #10; separate eBPF execution on Linux
7.1.8-00303-g48cdc9785170 #108. LLVM 18.1.3/BPF v3; verifier rules and limits
unchanged. No full-image run or RTC execution was performed by this workstream.
[Key CSV](INTEGER-SRET-ABI-20261010.csv). Raw:
`results/v-sret-results-20261010.tar.gz`, including stock logs, both sampled
corpora, build failures, corrected recipes and host diagnostics. Archive hash
and size are in the CSV; canonical IR/BTF/images remain referenced in place.

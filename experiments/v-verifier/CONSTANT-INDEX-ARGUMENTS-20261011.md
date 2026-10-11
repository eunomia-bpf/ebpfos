# Literal index-table arguments

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind immutable index-table arguments in private `fastcc` helpers before address transport; retain the actual body and remap its debug prototype | Pending WK's next containing run; targets `uuid_parse`, `guid_parse` | 8,192 separate-native/eBPF KVM pairs, six observed words, zero differences; five independently checked BTF helpers plus entry admitted |

WK `175901` still rejects both targets with `mem_size=16 off=0 size=256`. Specializing their actual 16-byte permutation tables lets existing table folding and writer analysis derive 16-byte output parameters instead of 256. Four affected source/helper bodies emit; 20 existing ABI controls and seven table controls pass. Larger core candidates retain producer/callee obligations. All four historical V repairs remain admitted in WK; `is_x86_event` retains its nullable construction-phase PMU failure.

Raw: `results/v-constant-index-arguments-20261011/raw.tar.gz`; [key data](CONSTANT-INDEX-ARGUMENTS-20261011.csv). LLVM 18.1.3; frozen WK `175901` lowering stages; L1 `3fde97bea` image and separate canonical native image, both reused in place. Initial driver-section and optional-BTF attempts are retained and excluded. Ordinary dead-declaration/debug cleanup preserves both executable sections byte-for-byte. No original-body load or full-image run was launched. The representative supplies bounded execution evidence; whole-image admission credit remains WK's.

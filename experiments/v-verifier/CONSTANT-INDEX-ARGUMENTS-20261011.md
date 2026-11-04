# Literal index-table arguments

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind immutable index-table arguments in private `fastcc` helpers before address transport; retain the actual body and remap its debug prototype | 0 in containing WK `210138`; four affected original callers | 8,192 separate-native/eBPF KVM pairs, six observed words, zero differences; five independently checked BTF helpers plus entry admitted |

WK `175901` still rejects `uuid_parse` and `guid_parse` with `mem_size=16 off=0 size=256`. Specializing their actual 16-byte permutation tables lets existing table folding and writer analysis derive 16-byte output parameters instead of 256. Four scoped source/helper bodies emit; 20 existing ABI controls and seven table controls pass. Larger core candidates retain producer/callee obligations. All four historical V repairs remain admitted in WK; `is_x86_event` retains its nullable construction-phase PMU failure.

Raw: `results/v-constant-index-arguments-20261011/raw.tar.gz`; [key data](CONSTANT-INDEX-ARGUMENTS-20261011.csv). LLVM 18.1.3; frozen WK `175901` lowering stages; L1 `3fde97bea` image and separate canonical native image, both reused in place. Initial driver-section and optional-BTF attempts are retained and excluded. Ordinary dead-declaration/debug cleanup preserves both executable sections byte-for-byte. No original-body load or full-image run was launched. The representative supplies bounded execution evidence; whole-image admission credit remains WK's.

WK `210138` records four original callers of the two specializations: `uuid_parse`, `guid_parse`, `acpi_run_osc`, and `acpi_osc_handshake`. All six named units have successful types/codegen records. The ACPI callers previously stopped at unresolved `__uuid_parse`, rather than the UUID/GUID buffer-size rejection. The [prepared inventory/CSV](../../archive/history/wk-runs/wk-20261011T210138Z-prepared-inventory.md) supplies the containing snapshot and complete caller set. These are compiler observations; the completed admission readback follows below.

Completed WK `210138` admits none of these four callers. UUID/GUID advance
to `Caller passes invalid args` at the specialized helper; the two ACPI
callers remain unchecked at the specialized extern binding. The earlier
16-byte emission/differential result remains valid, but the rule is not
accepted as an admission gain. [Exact readback/CSV](WK-TYPE-READBACK-20261012.md).

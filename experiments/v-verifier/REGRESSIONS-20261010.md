# Type ABI regressions

WK `wk-20261010T001808Z` reports four V-owned admission losses. This step
repairs late builtin reads after address-argument lowering and stale integer
return metadata on an actual LLVM `void` body. Whole-image acceptance awaits
WK's next full run; these are focused checks of the four reported functions.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve real calls after read-address lowering; expand enabled fixed equality builtins before that lowering, including defined targets | Focused independent bodies restored: `regsafe`, `regs_exact`. WK delta pending | Generic retained comparison and seven-argument discarded-result control: 4,096 native/eBPF KVM pairs, zero differences across six output words; 2,580 distinct results |
| Describe the physical void result while retaining the logical source prototype | Focused `map_lsapic_id` independent body and complete load restored, 100 processed instructions. WK delta pending | Same control; binary BTF void result, native ABI unchanged and idempotence checks pass |

`regsafe` and `regs_exact` still fail later in `check_ids` with an access
beyond `struct bpf_idmap`. Their own named global checks succeed. The old
scalar-address rejection in `acpi_pnp_match` is removed, but **its regression
remains open**: the unchanged resulting object reaches 1,000,001 processed
instructions. A stock statistics-only re-load confirms `E2BIG` after the
verbose diagnostic saturated; no budget was raised. No new cluster rule is
claimed while this loss remains.

The generic pointer baseline rejects `R6 invalid mem access 'scalar'` at 87
processed instructions. The earlier void-metadata baseline rejects
`R0 !read_ok` at 44. The final control admits in 516 processed instructions.
Defined and declared equality controls each pass 5,376 host checks;
disabled builtins and observed comparison magnitudes retain real calls.

LLVM 18.1.3; native oracle boots separately from
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`. BPF checks boot
`.build/kernel-x86_64/arch/x86/boot/bzImage` (stock verifier, #108,
`48cdc9785170`). Canonical IR/BTF are referenced in place. The frozen WK
pipeline is used with the three repaired plugins; the selected Linux
extraction retains actual `acpi_pnp_device_ids` and `_ctype` initializers.
This is no whole-image round and establishes no Linux closure execution.

Raw: `results/v-wk-regressions-20261010/`, retained compressed as
[v-wk-regressions-20261010.tar.gz](../../results/v-wk-regressions-20261010.tar.gz).
[Key data](REGRESSIONS-20261010.csv) covers the final checks, isolated
baselines, earlier control revisions, host tests and incomplete diagnostics.
The archive retains commands, exact bitcode, images' hashes and full logs.

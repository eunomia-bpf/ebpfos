# Uniform pointer union loads

| Generic rule / group | Functions checked | Newly admitted | Differential test |
|---|---:|---:|---|
| Preserve the pointee when every union alternative is the same complete pointer | 464: all 423 BusyBox writers + 105 indirect roots, overlapping | 0 | Not run; source-analysis change |

Paired C++ queries recover 20 pointer identities in eight scheduler functions
and one callback field, `sched_class.update_curr`, in `dl_server_start`.
All 2,820 pointer loads, 3,380 stores and 199 indirect sites are compared;
no previous pointer identity or callback field disappears, and every store
classification stays unchanged. Source operands remain identical. Unknown
writers still prevent target-set closure; WK barrier/closure acceptance is pending.

The existing object-type suite and 14 new controls pass; the baseline fails
at the actual union-load assertion. Scalar, void, conflicting, shifted and
partial alternatives refuse. The first control stopped at invalid BTF setup;
its failure is retained separately from the corrected semantic check.

[All functions, sites and control verdicts](UNIFORM-POINTER-UNIONS-20261014.csv).
Coherent compiler base `aa9e169951f0`, LLVM 18.1.3; prepared WK blob
`4ba598f642f2` and canonical BTF read in place. No new KVM or whole-image run.
Compressed sources, commands, paired outputs and failures:
`results/sc-uniform-pointer-unions-20261014/evidence.tar.gz`.

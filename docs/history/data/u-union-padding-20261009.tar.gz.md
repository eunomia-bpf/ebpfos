# Scalar union padding: historical control

Raw: `results/u-union-padding-20261009.tar.gz`. [Earlier key selection](u-union-padding-20261009.tar.gz.key.csv) preserves original positional evidence and diagnostics; [source-defined tables and saved comparisons](u-union-padding-20261009.tar.gz.schema.csv) preserve the actual writer, named cells, saved summaries and earlier technical report. No compiler, verifier or guest is launched.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Scalar union write spans intersect actual alternative extents; shorter alternatives contribute padding | Paired original `fpstate_init_user`: compiled 1→1, admitted 0→1; full WK delta pending in this snapshot | Saved separate native/eBPF four-vCPU KVM: 4,096 pairs, zero differences; exact executed object canonically admitted |

## Current result and open problems

The saved LLVM 18.1.3 control preserves original executable bytes, the final execution object and native body. Its native CPU-feature input is a private source-sized object pinned to the archived feature vector. Whole-image interface changes and cluster interfaces are source-contract observations; they are separate cohorts, with no summation into admissions. Host union/padding exclusions and observation-domain checks remain separate diagnostics. Zero-gain integer-store and bitfield product probes were reverted.

The actual archived `artifacts/profile.cpp` writer defines every unnamed interface table: LLVM function name, zero-based argument index, writable source-record size in bits divided by eight, then `optional` or `nonnull` according to the corresponding source predicate. These are source contracts, not verifier verdicts. The supplemental extract includes the first record of each table and checks before/after sets against saved whole-image and cluster gains and losses. It preserves intermediate bitfield and zero-store tables without turning them into final deltas.

All six table-schema holds are resolved. Prior reader limitations remain labelled historical alongside the original cells. Identities, initial failures and saved comparison fields retain their original scope; missing evidence stays unknown. Repeated log observations preserve selected source coordinates and occurrence counts rather than full ordering. Bounded paired agreement establishes no all-input equivalence, concurrent correctness or boot/BusyBox; today's completed [WK join](../../../experiments/m2-busybox-set/STATUS.md) has no per-rule attribution.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `aaa377aa`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.

# Sequence cursor caller: historical regression repair

Raw: `results/v-seq-cursor-regression-20261009.tar.gz`.
[Key CSV](v-seq-cursor-regression-20261009.tar.gz.001.csv) retains the exact saved recipe, commands, identities, complete stage logs, summary and previous technical observations. M2 launched no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Preserve required memory null exclusion through constant offsets and pointer joins; retain bounds | Historical WK `181325` restores `seq_put_decimal_ull`; no isolated rule delta or new admission here | Shared cursor control: 4,096 native/eBPF KVM pairs, zero differences; not another experiment |

## Current result and open problems

The archived recipe links `seq_put_decimal_ull` with WK `151459`'s real dependencies and frozen stage order. Baseline rejects the types stage: `put_dec` calls `put_dec_full8` through `buffer + 8`, and the checker cannot prove a non-null object. The repaired pipeline reaches ordinary BPF codegen. Compilation is not stock admission.

The summary labels the existing repair `480d7d97`; its actual recipe takes the repaired subprograms plugin from the cursor-member archive and links other WK binaries. Both recipe and recorded compiler identity are preserved rather than assuming the label describes every binary.

The archived summary's pending admission is superseded by the [V history](../2026-10-10-v-verifier-rounds.md): completed WK `181325` restores this caller body, but a separate callee, `seq_put_decimal_ull_width`, still rejects nullable memory. No closure gain or core execution follows.

Shared [cursor analysis/source CSV](v-cursor-member-regression-20261009.tar.gz.md) preserves the actual completed paired guest control and its rejected variants, compiler context and out-of-object negative. Its raw has been retired after publication. This sequence archive has no new execution; the shared pair is counted once. Boot/BusyBox, general concurrency and semantic equivalence remain unproved.

## Reader correction

`logs/types.gz` and other compressed stage logs have no inner `.log` suffix. The old reader skipped them and the summary retained only the final stack-dump tail; neither implied a missing invocation. Reader version 10 recognizes this saved log layout. The corrected single-archive inspection recovers the original command/exit records and root diagnostic. Every stage log is preserved in the CSV with original coordinates. Earlier selected repetition counts do not preserve full repetition order.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `a2ff65dc`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.

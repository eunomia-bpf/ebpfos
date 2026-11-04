# px1-work-prefix-cancel-20261011b: cancellation preserves completed pipe effects

Raw `results/px1-work-prefix-cancel-20261011b/` is analyzed in the [producer report](../../../experiments/proto/archive/runtime/work-prefix-cancel/analysis.md). The [native history](px1-work-prefix-cancel-20261011b.native-history.csv) preserves this attempt's observations. The real native KVM run completes. A running reader consumes A before a private-gate sleep. Cancellation removes its pending successor but lets the entered body consume B; the client reads the exact residual C/D through EOF. Flush instead executes the successor and consumes C/D. Neither API restores the consumed prefix.

The extractor was read and replayed to a temporary CSV, with its full result compared to the producer's published measurements. Its exact console-insertion repairs apply only to the parsing copy; original serial bytes stay unchanged. The failed first extraction, interrupted first attempt and completed guest remain separate outcomes. The existing [serial-record lesson](../../lessons/interleaved-serial-records.md) owns this recurring report trap.

The executed setup uses the existing native Linux 7.1.8 #63, GCC/G++ 13.3.0 and four-vCPU QEMU 8.2.2 KVM image, without copying it. The known RCU root is joined, a real timer queues the same work while its entered body sleeps, timer shutdown suppresses rearming, and a separate native drain thread joins cancel/flush. The private gate supplies the sleep; already-present pipe bytes mean the kernel reads themselves do not block. Work API completion supplies the join, while pre-return markers alone do not. Post-join task-state samples do not establish completed kernel exit. Timings include deliberate holds and scheduling.

The conclusion still holds for this finite source history: cancellation changes future pending work without rolling back completed pipe consumption. There is no inverse transaction, code retirement, compiled runtime, migration proof or verifier admission. A safe component switch must preserve the source's completed progress and remaining effects.

CSV extracts: [px1-work-prefix-cancel-20261011b.001.csv](px1-work-prefix-cancel-20261011b.001.csv), [px1-work-prefix-cancel-20261011b.002.csv](px1-work-prefix-cancel-20261011b.002.csv), [px1-work-prefix-cancel-20261011b.native-history.csv](px1-work-prefix-cancel-20261011b.native-history.csv).

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.

# Completed SHA inlining and private-frame-cell trials retain backend failure

Recorded from `results/p-sha-inline-20261010.tar.gz`. LLVM 18.1.3 uses frozen WK `132432` stages on the newly lifted caller-qualified SHA-NI body, with canonical inputs read in place. The outlined baseline is compared with always-inlined local opcode computation helpers and bounded i64 cells for indexed private-frame bytes. The latter uses existing bounds/initialization facts; neither trial becomes a product rule.

The [trial outcomes and retained checkpoint observations](p-sha-inline-20261010.tar.gz.trial-outcomes.csv) show inlining removing a helper packet and cell storage removing a native local allocation, while both increase spills and retain the unchanged stack-limit rejection. Fewer source allocations/calls do not establish a smaller allocated frame. The original C caller still needs unsupported stack arguments; no object reaches stock admission. Archived backend budget/storage suggestions are diagnostics, not approved fixes.

The [producer report](../../../experiments/p-asm-files/BATCH.md) and [stack/vector lesson](../../lessons/assembly-stack-and-vectors.md) retain these withheld trials, candidate sources, MIR and failures. Their separate WK compiler checkpoint records missing MOV64 recovery and typed CPU-storage bindings, with admission/closure attribution pending at that boundary. This data review reads the copied checkpoint report, never active WK raw.

Current assessment: the host no-gain conclusion holds for these representations. No original SHA body executes, no fresh KVM differential or whole-image backend run occurs, and there is no new stock verdict, runtime cost or WK gain. The [preparation record](p-sha-inline-20261010.md) remains a distinct earlier snapshot; producer archiving resolves its hold without DA deletion credit.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.

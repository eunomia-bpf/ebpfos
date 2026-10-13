# IRQ family source-frame repair

Raw: `results/p-irq-family-20261013/` (compressed, retained).
[Functions CSV](irq-family-20261013.csv), [pairs CSV](irq-family-20261013-pairs.csv),
[summary CSV](irq-family-20261013-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Match complete native frames per block; distinguish inline-asm tail hints from C tail transfers | WK pending; five additional originals compile in the isolated pair | Fresh IRQ family: 4,096 compiled observations match 1,024 native cases; 28 focused host controls pass |

One scoped run covers all 128 original CLI/STI blockers plus 11 compiler
callbacks. Existing registrations compile 93 originals/seven callbacks. The
isolated matcher comparison adds `calibrate_APIC_clock`,
`active_load_balance_cpu_stop`, `prb_reserve_in_last`, `prb_reserve`,
`perf_lock_task_context`, and four callbacks. The resulting products cover
98 originals/11 callbacks; remaining failures are 27 CPU/context bindings,
one far jump and two C-call/DF obligations. No CLI/STI refusal remains.

SC's concurrent shared-file commit `108723b46` included the matcher hunks.
The paired plugins use its same complete source snapshot, differing only in
frame restoration. Caller branches remain, partial frames refuse unchanged,
and operands, clobbers, attributes, source identity and BTF ABI still match.
Changing only IRQ asm tail hints preserves all 1,546 x86 bytes of the original
APIC calibrator; that native object was not executed.

The fresh differential restores genuinely inlined CLI/STI frames. Separate
four-CPU, 1-GiB KVM boots compare IF, entry-state restoration and the data word.
Both owned 240-second guests complete and are reclaimed. Images/native bodies
stay unchanged; no new KOperation, kernel change or whole-image batch runs.
WK's newly completed `212637` wave predates this fix, so its counts are not
attributed here. WK retired its transient input directory during extraction;
the durable published original-name table supplies the final classification.

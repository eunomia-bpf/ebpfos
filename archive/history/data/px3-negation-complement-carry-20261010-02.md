# Equal negated integers with opposite carry consumers

Recorded from `results/px3-negation-complement-carry-20261010-02/`. Corrected GCC 13.3.0 native code runs NEG beside NOT/ADD 1 at 8/16/32/64 bits in four-vCPU KVM, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 with QEMU 8.2.2. Fresh arithmetic flags and complete-register inputs feed actual ADC carry consumers. Pinned task cases pair with hard-timer counterparts; short CASE/STATE/TAIL messages retain full observations.

The [case extract](px3-negation-complement-carry-20261010-02.cases.csv) preserves identical complete negated registers but opposite carry and auxiliary-carry flags. Actual following ADC receivers differ accordingly, including zero inputs reversing which sequence sets carry. Other arithmetic flags agree; narrow writes retain or clear upper bits according to operand width. The [terminal verdict](px3-negation-complement-carry-20261010-02.verdict.csv) reports passing independent value, flag, receiver and context checks. Timings include clocks, dispatch, flag capture and ADC, not instruction-cycle comparisons.

The [extraction notice](px3-negation-complement-carry-20261010-02.extraction-notice.csv) preserves a later CSV schema failure omitting literal setup fields. Corrected extraction uses the original archive without another guest. The [schema lesson](../../lessons/extract-schema-omitted-setup-fields.md) and owner [instruction lesson](../../lessons/negation-expansion-complements-carry-flags.md) distinguish that reporting repair from the measured semantic requirement. The [first build](px3-negation-complement-carry-20261010-01.md) remains failed.

Current assessment: integer equality alone does not justify negation expansion when flags reach later code. A faithful lowering needs NEG's subtraction flags or justified dead-flag use. Memory/LOCK forms, other processors and compiled replacements remain unmeasured; no BPF admission or WK gain follows. The producer [report](../../../experiments/proto/archive/native-abi/negation-complement-carry/README.md) preserves full scope.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

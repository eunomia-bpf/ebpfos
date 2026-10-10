# BEXTR start and length versus a shifted extraction

Recorded from `results/px3-bextr-start-length-domain-20261010-01/`. A native GCC 13.3.0 module executes actual BMI1 BEXTR beside BMI2 SHRX/BZHI in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. Saved setup verifies the instruction/SAHF features. Task cases are pinned/preemption-disabled, and paired hard-timer cases retain actual hard-IRQ and returned context.

The [case extract](px3-bextr-start-length-domain-20261010-01.cases.csv) preserves operand width, source patterns, start/length boundary pairs, different ignored high control bits and arithmetic flag seeds. BEXTR takes start and length from separate low control bytes, yields zero for invalid starts and clips valid extraction at the operand end. SHRX masks its shift count, then BZHI uses the separate length byte; that unconditional fold can wrap the start and return another value. Even matching final values can have different defined carry because BEXTR clears it and BZHI reports out-of-width lengths. Undefined BEXTR SF/PF/AF are excluded from its oracle and cross-sequence comparison.

The [terminal verdict](px3-bextr-start-length-domain-20261010-01.verdict.csv) reports the intended result/flag disagreements and no aggregate failure. Individual case lines are truncated at the native per-message logging limit: input/returned register and flag observations survive, but trailing error fields and timings are incomplete or absent. The extract marks that boundary and leaves missing cells unknown; the terminal aggregate cannot supply missing per-case fields. Captured full unwritten registers and before/after context values agree with their controls. Original extracts in the [index](INDEX.md) retain build and guest setup. No complete per-case latency claim follows from this first run.

Current assessment: the measured unconditional extraction fold is not equivalent across the start/length domain or defined flag uses. A faithful compiler needs those source semantics or justified narrower preconditions. The [count/flag lesson](../../lessons/bzhi-index-does-not-wrap-at-register-width.md) records this related trap. This native experiment supplies no compiler repair, stock BPF admission, instruction-cycle ranking or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

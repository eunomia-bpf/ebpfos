# p-asm-lifter-20261004.tar.gz

Recorded 2026-10-10 from `results/p-asm-lifter-20261004.tar.gz`. Run date 2026-10-04 (name); lane P; stored allocation 4,333,355,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The pinned-image cut diagnostic in
> `results/p-asm-lifter-20261004/xchg/canonical-cut/coverage.tsv` uses
> `cut_native_callees=true` and records its base driver revision as
> `b691a797`. It reports `switch_mm_irqs_off`, `flush_tlb_one_user`, and
> `flush_tlb_mm_range` as `unmapped_inline_asm`, each with
> `percpu_access:typed_pointer_proof_needed` among the remaining forms.
> `handle_mm_fault` first reports `backend_select`, with atomic and per-CPU
> forms still present. This is a cut-mode diagnostic from P's run, not a new
> Q compilation or verifier result. A new CR3, TLB or AC descriptor by itself
> would clear none of these four first failures in that run. The old
> 112/33/29 whole-closure counts are therefore upper bounds, not expected
> gains from the next system-opcode landing. **Movement attributable to this
> lane run: zero roots unblocked, zero additional BPF compilations, verifier
> admissions, or composed BusyBox functions.**

Recorded command/input/tool observations:

- `p-asm-lifter-20261004/gs-unary/canonical/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `p-asm-lifter-20261004/gs-unary/canonical/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `p-asm-lifter-20261004/gs-unary/canonical/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `p-asm-lifter-20261004/gs-unary/canonical/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-asm-lifter-20261004/gs-unary/canonical/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-asm-lifter-20261004/xchg-full-driver.log`: guest=1 verified=18
- `p-asm-lifter-20261004/xchg-full-driver.log`: guest=2 verified=38
- `p-asm-lifter-20261004/xchg-full-driver.log`: guest=3 verified=57
- `p-asm-lifter-20261004/gs-xadd/unlifted-opcodes.tsv`: counts.opcode.INVLPG=1
- `p-asm-lifter-20261004/gs-xadd/unlifted-opcodes.tsv`: counts.opcode.WBINVD=1
- `p-asm-lifter-20261004/gs-xadd/unlifted-opcodes.tsv`: counts.opcode.DIV64m=1

The extract contains 614,748 observation/field/table rows from 1430 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 165,024 regular files and read 148,305 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-asm-lifter-20261004/gs-unary/probe-before.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-asm-lifter-20261004/gs-unary/unlifted-opcodes.tsv: 12 rows disagree with the table header
- p-asm-lifter-20261004/gs-unary/probe.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-asm-lifter-20261004/gs-load/opcode-residue.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-asm-lifter-20261004/gs-load/mc-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-asm-lifter-20261004/gs-dynamic/opcode-residue.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-asm-lifter-20261004/gs-or/unlifted-opcodes.tsv: 11 rows disagree with the table header
- p-asm-lifter-20261004/dead-lea/unlifted-opcodes.tsv: 8 rows disagree with the table header

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-asm-lifter-20261004.tar.gz.001.csv](p-asm-lifter-20261004.tar.gz.001.csv), [p-asm-lifter-20261004.tar.gz.002.csv](p-asm-lifter-20261004.tar.gz.002.csv), [p-asm-lifter-20261004.tar.gz.003.csv](p-asm-lifter-20261004.tar.gz.003.csv), [p-asm-lifter-20261004.tar.gz.004.csv](p-asm-lifter-20261004.tar.gz.004.csv), [p-asm-lifter-20261004.tar.gz.005.csv](p-asm-lifter-20261004.tar.gz.005.csv), [p-asm-lifter-20261004.tar.gz.006.csv](p-asm-lifter-20261004.tar.gz.006.csv), [p-asm-lifter-20261004.tar.gz.007.csv](p-asm-lifter-20261004.tar.gz.007.csv), [p-asm-lifter-20261004.tar.gz.008.csv](p-asm-lifter-20261004.tar.gz.008.csv), [p-asm-lifter-20261004.tar.gz.009.csv](p-asm-lifter-20261004.tar.gz.009.csv), [p-asm-lifter-20261004.tar.gz.010.csv](p-asm-lifter-20261004.tar.gz.010.csv), [p-asm-lifter-20261004.tar.gz.011.csv](p-asm-lifter-20261004.tar.gz.011.csv), [p-asm-lifter-20261004.tar.gz.012.csv](p-asm-lifter-20261004.tar.gz.012.csv), [p-asm-lifter-20261004.tar.gz.013.csv](p-asm-lifter-20261004.tar.gz.013.csv), [p-asm-lifter-20261004.tar.gz.014.csv](p-asm-lifter-20261004.tar.gz.014.csv), [p-asm-lifter-20261004.tar.gz.015.csv](p-asm-lifter-20261004.tar.gz.015.csv), [p-asm-lifter-20261004.tar.gz.016.csv](p-asm-lifter-20261004.tar.gz.016.csv), [p-asm-lifter-20261004.tar.gz.017.csv](p-asm-lifter-20261004.tar.gz.017.csv), [p-asm-lifter-20261004.tar.gz.018.csv](p-asm-lifter-20261004.tar.gz.018.csv), [p-asm-lifter-20261004.tar.gz.019.csv](p-asm-lifter-20261004.tar.gz.019.csv), [p-asm-lifter-20261004.tar.gz.020.csv](p-asm-lifter-20261004.tar.gz.020.csv), [p-asm-lifter-20261004.tar.gz.021.csv](p-asm-lifter-20261004.tar.gz.021.csv), [p-asm-lifter-20261004.tar.gz.022.csv](p-asm-lifter-20261004.tar.gz.022.csv), [p-asm-lifter-20261004.tar.gz.023.csv](p-asm-lifter-20261004.tar.gz.023.csv), [p-asm-lifter-20261004.tar.gz.024.csv](p-asm-lifter-20261004.tar.gz.024.csv), [p-asm-lifter-20261004.tar.gz.025.csv](p-asm-lifter-20261004.tar.gz.025.csv), [p-asm-lifter-20261004.tar.gz.026.csv](p-asm-lifter-20261004.tar.gz.026.csv), [p-asm-lifter-20261004.tar.gz.027.csv](p-asm-lifter-20261004.tar.gz.027.csv), [p-asm-lifter-20261004.tar.gz.028.csv](p-asm-lifter-20261004.tar.gz.028.csv), [p-asm-lifter-20261004.tar.gz.029.csv](p-asm-lifter-20261004.tar.gz.029.csv), [p-asm-lifter-20261004.tar.gz.030.csv](p-asm-lifter-20261004.tar.gz.030.csv), [p-asm-lifter-20261004.tar.gz.031.csv](p-asm-lifter-20261004.tar.gz.031.csv), [p-asm-lifter-20261004.tar.gz.032.csv](p-asm-lifter-20261004.tar.gz.032.csv), [p-asm-lifter-20261004.tar.gz.033.csv](p-asm-lifter-20261004.tar.gz.033.csv), [p-asm-lifter-20261004.tar.gz.034.csv](p-asm-lifter-20261004.tar.gz.034.csv), [p-asm-lifter-20261004.tar.gz.035.csv](p-asm-lifter-20261004.tar.gz.035.csv), [p-asm-lifter-20261004.tar.gz.036.csv](p-asm-lifter-20261004.tar.gz.036.csv), [p-asm-lifter-20261004.tar.gz.037.csv](p-asm-lifter-20261004.tar.gz.037.csv), [p-asm-lifter-20261004.tar.gz.038.csv](p-asm-lifter-20261004.tar.gz.038.csv), [p-asm-lifter-20261004.tar.gz.039.csv](p-asm-lifter-20261004.tar.gz.039.csv), [p-asm-lifter-20261004.tar.gz.040.csv](p-asm-lifter-20261004.tar.gz.040.csv), [p-asm-lifter-20261004.tar.gz.041.csv](p-asm-lifter-20261004.tar.gz.041.csv), [p-asm-lifter-20261004.tar.gz.042.csv](p-asm-lifter-20261004.tar.gz.042.csv), [p-asm-lifter-20261004.tar.gz.043.csv](p-asm-lifter-20261004.tar.gz.043.csv), [p-asm-lifter-20261004.tar.gz.044.csv](p-asm-lifter-20261004.tar.gz.044.csv), [p-asm-lifter-20261004.tar.gz.045.csv](p-asm-lifter-20261004.tar.gz.045.csv), [p-asm-lifter-20261004.tar.gz.046.csv](p-asm-lifter-20261004.tar.gz.046.csv), [p-asm-lifter-20261004.tar.gz.047.csv](p-asm-lifter-20261004.tar.gz.047.csv), [p-asm-lifter-20261004.tar.gz.048.csv](p-asm-lifter-20261004.tar.gz.048.csv), [p-asm-lifter-20261004.tar.gz.049.csv](p-asm-lifter-20261004.tar.gz.049.csv), [p-asm-lifter-20261004.tar.gz.050.csv](p-asm-lifter-20261004.tar.gz.050.csv), [p-asm-lifter-20261004.tar.gz.051.csv](p-asm-lifter-20261004.tar.gz.051.csv), [p-asm-lifter-20261004.tar.gz.052.csv](p-asm-lifter-20261004.tar.gz.052.csv), [p-asm-lifter-20261004.tar.gz.053.csv](p-asm-lifter-20261004.tar.gz.053.csv), [p-asm-lifter-20261004.tar.gz.054.csv](p-asm-lifter-20261004.tar.gz.054.csv), [p-asm-lifter-20261004.tar.gz.055.csv](p-asm-lifter-20261004.tar.gz.055.csv), [p-asm-lifter-20261004.tar.gz.056.csv](p-asm-lifter-20261004.tar.gz.056.csv), [p-asm-lifter-20261004.tar.gz.057.csv](p-asm-lifter-20261004.tar.gz.057.csv), [p-asm-lifter-20261004.tar.gz.058.csv](p-asm-lifter-20261004.tar.gz.058.csv), [p-asm-lifter-20261004.tar.gz.059.csv](p-asm-lifter-20261004.tar.gz.059.csv), [p-asm-lifter-20261004.tar.gz.060.csv](p-asm-lifter-20261004.tar.gz.060.csv), [p-asm-lifter-20261004.tar.gz.061.csv](p-asm-lifter-20261004.tar.gz.061.csv), [p-asm-lifter-20261004.tar.gz.062.csv](p-asm-lifter-20261004.tar.gz.062.csv), [p-asm-lifter-20261004.tar.gz.063.csv](p-asm-lifter-20261004.tar.gz.063.csv), [p-asm-lifter-20261004.tar.gz.064.csv](p-asm-lifter-20261004.tar.gz.064.csv), [p-asm-lifter-20261004.tar.gz.065.csv](p-asm-lifter-20261004.tar.gz.065.csv), [p-asm-lifter-20261004.tar.gz.066.csv](p-asm-lifter-20261004.tar.gz.066.csv), [p-asm-lifter-20261004.tar.gz.067.csv](p-asm-lifter-20261004.tar.gz.067.csv), [p-asm-lifter-20261004.tar.gz.068.csv](p-asm-lifter-20261004.tar.gz.068.csv), [p-asm-lifter-20261004.tar.gz.069.csv](p-asm-lifter-20261004.tar.gz.069.csv), [p-asm-lifter-20261004.tar.gz.070.csv](p-asm-lifter-20261004.tar.gz.070.csv), [p-asm-lifter-20261004.tar.gz.071.csv](p-asm-lifter-20261004.tar.gz.071.csv), [p-asm-lifter-20261004.tar.gz.072.csv](p-asm-lifter-20261004.tar.gz.072.csv).

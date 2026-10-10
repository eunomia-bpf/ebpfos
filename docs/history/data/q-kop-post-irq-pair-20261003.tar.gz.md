# q-kop-post-irq-pair-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-irq-pair-20261003.tar.gz`. Run date 2026-10-03 (name); lane Q; stored allocation 4,136,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The parent `f740245e` matching-image canonical rerun produced 260/999 BPF
> objects and 94/999 ordinary coverage-parser admissions; the 81-function
> dead-entry retry added six. The raw `choose_idle_cpu` guest case in the
> ordinary run actually loaded and exited successfully, but an RCU stall
> interleaved serial text with the verifier PASS line, so the parser marked
> it `verifier_pointer_type`. An isolated four-vCPU replay of that same
> function at the same revision passed BPF codegen and the stock verifier,
> making the corrected total **260/999 BPF and 101/999 admitted**. The raw
> ordinary run, retry, replay, and their logs are in
> `results/q-kop-post-irq-pair-20261003/`,
> `results/q-kop-post-irq-pair-retry-20261003/`, and
> `results/q-kop-post-irq-pair-choose-idle-20261003/`.
> `results/p-kop-opcodes/irq-pair-function-delta.tsv` records the one parser
> classification difference from the previous comparable Q round. The
> pinned matching guest image has no new IRQ descriptors and P has not emitted
> this pair for the source forms, so this batch added zero verified or composed
> BusyBox functions. Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-irq-pair-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `q-kop-post-irq-pair-20261003/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `q-kop-post-irq-pair-20261003/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `q-kop-post-irq-pair-20261003/inventory/functions.tsv`: numeric.indirect_calls.count=20802
- `q-kop-post-irq-pair-20261003/guests/0/qemu-exit-code.txt`: 0
- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-irq-pair-20261003/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-irq-pair-20261003/machine-table.tsv`: counts.kind.asm=572
- `q-kop-post-irq-pair-20261003/machine-table.tsv`: counts.kind.intrinsic=2
- `q-kop-post-irq-pair-20261003/machine-table.tsv`: counts.kind.module_asm=384
- `q-kop-post-irq-pair-20261003/machine-table.tsv`: counts.call_kind.call=563
- `q-kop-post-irq-pair-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `q-kop-post-irq-pair-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 94,765 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- q-kop-post-irq-pair-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-irq-pair-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-irq-pair-20261003/guests/1/guest.log: 3700316 bytes of text not read
- q-kop-post-irq-pair-20261003/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-post-irq-pair-20261003.tar.gz.001.csv](q-kop-post-irq-pair-20261003.tar.gz.001.csv), [q-kop-post-irq-pair-20261003.tar.gz.002.csv](q-kop-post-irq-pair-20261003.tar.gz.002.csv), [q-kop-post-irq-pair-20261003.tar.gz.003.csv](q-kop-post-irq-pair-20261003.tar.gz.003.csv), [q-kop-post-irq-pair-20261003.tar.gz.004.csv](q-kop-post-irq-pair-20261003.tar.gz.004.csv), [q-kop-post-irq-pair-20261003.tar.gz.005.csv](q-kop-post-irq-pair-20261003.tar.gz.005.csv), [q-kop-post-irq-pair-20261003.tar.gz.006.csv](q-kop-post-irq-pair-20261003.tar.gz.006.csv), [q-kop-post-irq-pair-20261003.tar.gz.007.csv](q-kop-post-irq-pair-20261003.tar.gz.007.csv), [q-kop-post-irq-pair-20261003.tar.gz.008.csv](q-kop-post-irq-pair-20261003.tar.gz.008.csv), [q-kop-post-irq-pair-20261003.tar.gz.009.csv](q-kop-post-irq-pair-20261003.tar.gz.009.csv), [q-kop-post-irq-pair-20261003.tar.gz.010.csv](q-kop-post-irq-pair-20261003.tar.gz.010.csv).

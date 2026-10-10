# q-invlpg-scalar-canonical-20261004.tar.gz

Recorded 2026-10-10 from `results/q-invlpg-scalar-canonical-20261004.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 9,900,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The new 1,031-function canonical matching-image set was rerun at
> `fff43dcd` with the standard feature snapshot and lowering table. Three
> four-vCPU KVM batches admitted 95 ordinary programs; the defined 84-case
> BTF retry admitted six more. **265/1,031 compiled and 101/1,031 passed the
> stock verifier**, unchanged from the `b691a797` baseline, with zero
> function-level codegen, admission, or first-failure changes. Target-hub
> preflight membership also stayed identical: `switch_mm_irqs_off` 1,
> `flush_tlb_kernel_range` 39, `flush_tlb_mm_range` 47,
> `handle_mm_fault` 13, and `arch_set_user_pkey_access` 10 roots (membership
> counts can overlap). Raw output is under
> `results/q-invlpg-scalar-canonical-20261004/standard/`, with the exact
> function comparison in
> `results/p-kop-opcodes/invlpg-address-kvm/canonical-compare.txt`.
> This matching image predates the new INVLPG ABI and does not exercise the
> new descriptor. No new composed BusyBox function was measured.

Recorded command/input/tool observations:

- `q-invlpg-scalar-canonical-20261004/standard/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-invlpg-scalar-canonical-20261004/standard/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `q-invlpg-scalar-canonical-20261004/standard/guests/2/guest.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `q-invlpg-scalar-canonical-20261004/standard/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-invlpg-scalar-canonical-20261004/standard/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-invlpg-scalar-canonical-20261004/whole-forms.tsv`: rows=53395
- `q-invlpg-scalar-canonical-20261004/whole-forms.tsv`: counts.kind.module_asm=16233
- `q-invlpg-scalar-canonical-20261004/whole-forms.tsv`: counts.kind.asm=32547
- `q-invlpg-scalar-canonical-20261004/frontier/generator/lowering-table.tsv`: counts.call_kind.call=571
- `q-invlpg-scalar-canonical-20261004/frontier/generator/lowering-table.tsv`: counts.call_kind.callbr=11
- `q-invlpg-scalar-canonical-20261004/frontier/generator/lowering-table.tsv`: counts.call_kind.module=384

The extract contains 100,447 observation/field/table rows from 45 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 181 regular files and read 114 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- q-invlpg-scalar-canonical-20261004/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-invlpg-scalar-canonical-20261004/standard/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-invlpg-scalar-canonical-20261004/standard/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-invlpg-scalar-canonical-20261004/standard/section-features.tsv: 768 rows disagree with the table header
- q-invlpg-scalar-canonical-20261004/standard/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-invlpg-scalar-canonical-20261004.tar.gz.001.csv](q-invlpg-scalar-canonical-20261004.tar.gz.001.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.002.csv](q-invlpg-scalar-canonical-20261004.tar.gz.002.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.003.csv](q-invlpg-scalar-canonical-20261004.tar.gz.003.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.004.csv](q-invlpg-scalar-canonical-20261004.tar.gz.004.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.005.csv](q-invlpg-scalar-canonical-20261004.tar.gz.005.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.006.csv](q-invlpg-scalar-canonical-20261004.tar.gz.006.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.007.csv](q-invlpg-scalar-canonical-20261004.tar.gz.007.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.008.csv](q-invlpg-scalar-canonical-20261004.tar.gz.008.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.009.csv](q-invlpg-scalar-canonical-20261004.tar.gz.009.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.010.csv](q-invlpg-scalar-canonical-20261004.tar.gz.010.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.011.csv](q-invlpg-scalar-canonical-20261004.tar.gz.011.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.012.csv](q-invlpg-scalar-canonical-20261004.tar.gz.012.csv).

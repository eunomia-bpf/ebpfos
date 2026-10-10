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

- `q-invlpg-scalar-canonical-20261004/standard/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-invlpg-scalar-canonical-20261004/standard/guests/0/guest.log`: OPEN_FAIL -2
- `q-invlpg-scalar-canonical-20261004/whole-forms.tsv`: rows=53395
- `q-invlpg-scalar-canonical-20261004/whole-forms.tsv`: counts.kind.module_asm=16233
- `q-invlpg-scalar-canonical-20261004/whole-forms.tsv`: counts.kind.asm=32547
- `q-invlpg-scalar-canonical-20261004.tar.gz:artifact-counts`: regular_files=181
- `q-invlpg-scalar-canonical-20261004.tar.gz:artifact-counts`: member_bytes=71898722
- `q-invlpg-scalar-canonical-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=21

The extract contains 109,738 observation/field/table rows from 46 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 181 regular files and read 115 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-invlpg-scalar-canonical-20261004/standard/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-invlpg-scalar-canonical-20261004/standard/section-features.tsv: 768 rows disagree with the table header
- q-invlpg-scalar-canonical-20261004/standard/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-invlpg-scalar-canonical-20261004.tar.gz.001.csv](q-invlpg-scalar-canonical-20261004.tar.gz.001.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.002.csv](q-invlpg-scalar-canonical-20261004.tar.gz.002.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.003.csv](q-invlpg-scalar-canonical-20261004.tar.gz.003.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.004.csv](q-invlpg-scalar-canonical-20261004.tar.gz.004.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.005.csv](q-invlpg-scalar-canonical-20261004.tar.gz.005.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.006.csv](q-invlpg-scalar-canonical-20261004.tar.gz.006.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.007.csv](q-invlpg-scalar-canonical-20261004.tar.gz.007.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.008.csv](q-invlpg-scalar-canonical-20261004.tar.gz.008.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.009.csv](q-invlpg-scalar-canonical-20261004.tar.gz.009.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.010.csv](q-invlpg-scalar-canonical-20261004.tar.gz.010.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.011.csv](q-invlpg-scalar-canonical-20261004.tar.gz.011.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.012.csv](q-invlpg-scalar-canonical-20261004.tar.gz.012.csv), [q-invlpg-scalar-canonical-20261004.tar.gz.013.csv](q-invlpg-scalar-canonical-20261004.tar.gz.013.csv).

# q-kop-post-cr-reads-current-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-cr-reads-current-20261003.tar.gz`. Run date 2026-10-03 (name); workstream Q; stored allocation 4,063,232 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The canonical 999-function cohort was rerun at parent `ddf17dc8` with the
> published matching image, IR, CPU feature snapshot, bound pairs, and lowering
> table. Three four-vCPU KVM batches produced 260 BPF objects and 95 ordinary
> stock-verifier admissions. The published 81-function dead-entry retry was
> also rerun in four-vCPU KVM: 81 BPF objects and six admissions. Thus the full
> canonical total remains **260/999 BPF and 101/999 stock-verifier admitted**,
> the same as the `ad788e7a` round. All codegen and admission results match
> function by function; only `update_rq_clock` changed failure label from
> `libbpf_load_failed` to `verifier_pointer_type`. Raw output is under
> `results/q-kop-post-cr-reads-current-20261003/`,
> `results/q-kop-post-cr-reads-retry-20261003/`, and the corresponding
> `results/p-kop-opcodes/canonical-post-cr-reads-{current,retry}.log` files.
> The first diagnostic rerun with the older section-off table is preserved in
> `results/q-kop-post-cr-reads-20261003/`; its ordinary 260/95 result is not
> the comparison used here. The pinned guest image lacks the new CR descriptors,
> and P has not lowered these source forms to them; the attributable gain in
> verified or composed BusyBox functions is zero. Arena compat isolation is not
> verification, and no new composed BusyBox takeover was measured.

Recorded command/input/tool observations:

- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr-reads-current-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr-reads-current-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-cr-reads-current-20261003/whole-forms.tsv`: rows=52656
- `q-kop-post-cr-reads-current-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `q-kop-post-cr-reads-current-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `q-kop-post-cr-reads-current-20261003.tar.gz:artifact-counts`: regular_files=75
- `q-kop-post-cr-reads-current-20261003.tar.gz:artifact-counts`: member_bytes=29809435
- `q-kop-post-cr-reads-current-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10

The extract contains 34,984 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-post-cr-reads-current-20261003.tar.gz.001.csv](q-kop-post-cr-reads-current-20261003.tar.gz.001.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.002.csv](q-kop-post-cr-reads-current-20261003.tar.gz.002.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.003.csv](q-kop-post-cr-reads-current-20261003.tar.gz.003.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.004.csv](q-kop-post-cr-reads-current-20261003.tar.gz.004.csv).

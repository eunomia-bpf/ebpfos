# q-kop-rdtsc-canonical-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-rdtsc-canonical-20261003.tar.gz`. Run date 2026-10-03 (name); lane Q; stored allocation 12,689,408 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The exact 999-function canonical set was rerun with the pinned matching image
> and IR and the published baseline compiler flags at parent revision `9a0b2e08`.
> Raw output: `results/q-kop-rdtsc-canonical-20261003/comparable-fixed/` and
> `results/p-kop-opcodes/canonical-comparable-fixed.log`. Three four-vCPU KVM
> batches completed: 258 BPF codegen passes and 94 ordinary stock-verifier
> admissions. The published baseline was 257 and 94; the extra codegen pass was
> `___task_rq_lock`, which failed guest load with `unresolved_external_btf`.
> The same earlier rerun without a stable copy of `bound-pairs.tsv` had 81
> `cannot read generated import bindings` failures and is excluded. The pinned
> image predates RDTSC/RDTSCP/CPUID descriptors, and P does not yet emit them
> from those asm forms, so this rerun measures cohort stability rather than a
> new opcode admission. The canonical six dead-entry retries were not rerun;
> their published combined total is 100.

Recorded command/input/tool observations:

- `q-kop-rdtsc-canonical-20261003/comparable-fixed/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-rdtsc-canonical-20261003/comparable-fixed/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-rdtsc-canonical-20261003/comparable-fixed/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-rdtsc-canonical-20261003/comparable-fixed/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-rdtsc-canonical-20261003/comparable-fixed/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-rdtsc-canonical-20261003/whole-forms.tsv`: rows=52656
- `q-kop-rdtsc-canonical-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `q-kop-rdtsc-canonical-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `q-kop-rdtsc-canonical-20261003.tar.gz:artifact-counts`: regular_files=215
- `q-kop-rdtsc-canonical-20261003.tar.gz:artifact-counts`: member_bytes=100741627
- `q-kop-rdtsc-canonical-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=27

The extract contains 141,276 observation/field/table rows from 43 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 215 regular files and read 136 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-rdtsc-canonical-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-rdtsc-canonical-20261003.tar.gz.001.csv](q-kop-rdtsc-canonical-20261003.tar.gz.001.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.002.csv](q-kop-rdtsc-canonical-20261003.tar.gz.002.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.003.csv](q-kop-rdtsc-canonical-20261003.tar.gz.003.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.004.csv](q-kop-rdtsc-canonical-20261003.tar.gz.004.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.005.csv](q-kop-rdtsc-canonical-20261003.tar.gz.005.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.006.csv](q-kop-rdtsc-canonical-20261003.tar.gz.006.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.007.csv](q-kop-rdtsc-canonical-20261003.tar.gz.007.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.008.csv](q-kop-rdtsc-canonical-20261003.tar.gz.008.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.009.csv](q-kop-rdtsc-canonical-20261003.tar.gz.009.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.010.csv](q-kop-rdtsc-canonical-20261003.tar.gz.010.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.011.csv](q-kop-rdtsc-canonical-20261003.tar.gz.011.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.012.csv](q-kop-rdtsc-canonical-20261003.tar.gz.012.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.013.csv](q-kop-rdtsc-canonical-20261003.tar.gz.013.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.014.csv](q-kop-rdtsc-canonical-20261003.tar.gz.014.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.015.csv](q-kop-rdtsc-canonical-20261003.tar.gz.015.csv), [q-kop-rdtsc-canonical-20261003.tar.gz.016.csv](q-kop-rdtsc-canonical-20261003.tar.gz.016.csv).

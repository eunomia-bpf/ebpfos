# q-kop-post-clflush-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-clflush-20261003.tar.gz`. Run date 2026-10-03 (name); workstream Q; stored allocation 4,448,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> After the cache batches, the pinned 999-function cohort was rerun with parent
> revision `74a0f8c9` and the same matching image, IR, form table, BTF IDs,
> bindings, and baseline flags. Raw output:
> `results/q-kop-post-clflush-20261003/` and
> `results/p-kop-opcodes/canonical-post-clflush.log`. Three four-vCPU KVM batches
> again produced 258 BPF codegen passes and 94 ordinary verifier admissions.
> Four function-level codegen results changed in opposite directions, leaving
> the totals unchanged; none added a verified function. The later cache-variant
> commits through `e99d7b22` changed only the kernel gitlink, opcode generator,
> probe, docs, and runner wrapper, not the committed compiler passes or pinned
> test inputs. Thus this pinned-image measurement also applies to that batch.
> It still does not measure composed BusyBox execution or an opcode lowering
> gain: the pinned image lacks these new descriptors.

Recorded command/input/tool observations:

- `q-kop-post-clflush-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-clflush-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-clflush-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-clflush-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-post-clflush-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-clflush-20261003/whole-forms.tsv`: rows=52656
- `q-kop-post-clflush-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `q-kop-post-clflush-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `q-kop-post-clflush-20261003.tar.gz:artifact-counts`: regular_files=5458
- `q-kop-post-clflush-20261003.tar.gz:artifact-counts`: member_bytes=34402213
- `q-kop-post-clflush-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9

The extract contains 38,537 observation/field/table rows from 77 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,458 regular files and read 5,431 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-post-clflush-20261003.tar.gz.001.csv](q-kop-post-clflush-20261003.tar.gz.001.csv), [q-kop-post-clflush-20261003.tar.gz.002.csv](q-kop-post-clflush-20261003.tar.gz.002.csv), [q-kop-post-clflush-20261003.tar.gz.003.csv](q-kop-post-clflush-20261003.tar.gz.003.csv), [q-kop-post-clflush-20261003.tar.gz.004.csv](q-kop-post-clflush-20261003.tar.gz.004.csv).

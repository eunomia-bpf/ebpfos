# q-kop-post-cr3-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-cr3-20261003.tar.gz`. Run date 2026-10-03 (name); workstream Q; stored allocation 4,268,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The bound `MOV64rc` CR3 read has a typed proof service and the exact MC
> `mov %cr3,%rax` bytes (`0f20d8`). Kernel `5e8b63ac0` built image SHA256
> `cba9dda95ca475ddfd27ab5266eb23e0a254fb98036694f78f1b47ad02ab2e97`.
> The stock verifier admitted a program that calls the KOperation and its read
> service. The JIT contained the bound native sequence once, and both results
> matched for 16 runs on each of four vCPUs. Raw output is
> `results/p-kop-opcodes/read-cr3-kvm/guest.log`. The recipe binds CR3 and RAX
> specifically; writes and other control registers remain unhandled.
> The exact 999-function rerun at parent `46f410b0`, including the concrete
> encoding check, used the same pinned matching image, IR, bindings, and flags.
> Three four-vCPU KVM guest batches completed with 260 BPF codegen passes and
> 95 ordinary stock-verifier admissions, unchanged from `5b3bdc36`. Raw
> output is `results/q-kop-post-cr3-20261003/` and
> `results/p-kop-opcodes/canonical-post-cr3.log`. That pinned image predates
> the CR3 KOperation, and P does not yet lower the source CR3 read to it, so
> the attributable verified-function gain is zero. The six dead-entry retries
> and composed BusyBox execution were not rerun.

Recorded command/input/tool observations:

- `q-kop-post-cr3-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr3-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr3-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-cr3-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-post-cr3-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-cr3-20261003/whole-forms.tsv`: rows=52656
- `q-kop-post-cr3-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `q-kop-post-cr3-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `q-kop-post-cr3-20261003.tar.gz:artifact-counts`: regular_files=5470
- `q-kop-post-cr3-20261003.tar.gz:artifact-counts`: member_bytes=31108447
- `q-kop-post-cr3-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9

The extract contains 38,539 observation/field/table rows from 75 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,470 regular files and read 5,443 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-post-cr3-20261003.tar.gz.001.csv](q-kop-post-cr3-20261003.tar.gz.001.csv), [q-kop-post-cr3-20261003.tar.gz.002.csv](q-kop-post-cr3-20261003.tar.gz.002.csv), [q-kop-post-cr3-20261003.tar.gz.003.csv](q-kop-post-cr3-20261003.tar.gz.003.csv), [q-kop-post-cr3-20261003.tar.gz.004.csv](q-kop-post-cr3-20261003.tar.gz.004.csv).

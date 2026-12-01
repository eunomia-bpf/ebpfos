# q-kop-post-pushf64-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-pushf64-20261003.tar.gz`. Run date 2026-10-03 (name); workstream Q; stored allocation 4,268,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The `PUSHF64` batch adds a typed RFLAGS read using the MC `pushfq` byte and a
> bound `popq %rax` suffix, leaving the physical JIT stack balanced. Kernel
> `6be7520d1` built image SHA256
> `2fe74a8475adcdc14aafb257b01602cc3d2a3e81e55b65e69f6fb0eedf868a27`.
> The stock verifier admitted the proof; the JIT contained `9c58` once, and 16
> checks on each of four vCPUs found the fixed RFLAGS bit set and the interrupt
> flag equal to the surrounding native read. Raw output is
> `results/p-kop-opcodes/pushf64-kvm/guest.log`. This is a bounded check of
> those flag bits, not a proof of every RFLAGS bit. P must model the virtual
> stack write before lowering the source `pushf` instruction.
> The exact 999-function rerun at parent `5b3bdc36` used the same pinned
> matching image, IR, bindings, and baseline flags. Three four-vCPU guest
> batches completed with 260 BPF codegen passes and 95 ordinary verifier
> admissions, unchanged from the descriptor-only rerun. Raw output is
> `results/q-kop-post-pushf64-20261003/` and
> `results/p-kop-opcodes/canonical-post-pushf64.log`. The pinned image lacks
> `PUSHF64` and P does not yet lower the source stack sequence to this typed
> operation, so attributable verified-function gain is zero. Composed BusyBox
> execution was not measured in this round.

Recorded command/input/tool observations:

- `q-kop-post-pushf64-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-pushf64-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-pushf64-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-pushf64-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-post-pushf64-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-pushf64-20261003/whole-forms.tsv`: rows=52656
- `q-kop-post-pushf64-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `q-kop-post-pushf64-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `q-kop-post-pushf64-20261003.tar.gz:artifact-counts`: regular_files=5471
- `q-kop-post-pushf64-20261003.tar.gz:artifact-counts`: member_bytes=31124615
- `q-kop-post-pushf64-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9

The extract contains 38,546 observation/field/table rows from 75 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,471 regular files and read 5,444 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-post-pushf64-20261003.tar.gz.001.csv](q-kop-post-pushf64-20261003.tar.gz.001.csv), [q-kop-post-pushf64-20261003.tar.gz.002.csv](q-kop-post-pushf64-20261003.tar.gz.002.csv), [q-kop-post-pushf64-20261003.tar.gz.003.csv](q-kop-post-pushf64-20261003.tar.gz.003.csv), [q-kop-post-pushf64-20261003.tar.gz.004.csv](q-kop-post-pushf64-20261003.tar.gz.004.csv).

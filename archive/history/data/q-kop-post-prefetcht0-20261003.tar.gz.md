# q-kop-post-prefetcht0-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-prefetcht0-20261003.tar.gz`. Run date 2026-10-03 (name); workstream Q; stored allocation 4,284,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> `PREFETCHT0` occurs in the rank-11 alternative-instruction form, which reaches
> 748 executed BusyBox functions but is not a sole-form stop. Its typed `u8 *`
> proof service lets the stock verifier check the addressed byte; the bound
> native sequence is MC `prefetcht0 (%rdi); xor %eax,%eax`. Kernel `4b251da22`
> built image SHA256
> `3fdaac61fc315538bc7af1d9bd1b36543e93893591f70aa54e780211105fb14e`.
> The verifier admitted the probe, the JIT contained the sequence once, and 16
> executions on each of four vCPUs returned zero without changing the map
> value. Raw output, including the shared checkout's dirty-path list, is in
> `results/p-kop-opcodes/prefetcht0-kvm/`. This bounds execution and return
> behavior; it does not directly measure cache residency. Workstream P must select
> the active alternative before binding its memory operand.
> The exact 999-function rerun at parent `34af019b` used the pinned matching
> image, IR, bindings, and baseline flags. Its first report said 260 BPF
> codegen passes and 94 verifier admissions across three four-vCPU guests:
> `results/q-kop-post-prefetcht0-20261003/` and
> `results/p-kop-opcodes/canonical-post-prefetcht0.log`. The verifier actually
> accepted `__hrtimer_setup` in guest batch 1, but an asynchronous clocksource
> message split its `F_CASE_RC` marker, so the report classified it as failed.
> The generated object is byte identical to the prior CR3 round. Repeating that
> 100-case batch with the same image and initramfs produced one additional
> clean `F_CASE_RC ... 0` for `__hrtimer_setup` and no other admission changes:
> `results/p-kop-opcodes/prefetcht0-canonical-guest1- [context excerpt ends]

Recorded command/input/tool observations:

- `q-kop-post-prefetcht0-20261003/guests/0/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-prefetcht0-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-prefetcht0-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-prefetcht0-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `q-kop-post-prefetcht0-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-prefetcht0-20261003/whole-forms.tsv`: rows=52656
- `q-kop-post-prefetcht0-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `q-kop-post-prefetcht0-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `q-kop-post-prefetcht0-20261003.tar.gz:artifact-counts`: regular_files=5470
- `q-kop-post-prefetcht0-20261003.tar.gz:artifact-counts`: member_bytes=31194926
- `q-kop-post-prefetcht0-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9

The extract contains 38,537 observation/field/table rows from 75 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,470 regular files and read 5,443 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-post-prefetcht0-20261003.tar.gz.001.csv](q-kop-post-prefetcht0-20261003.tar.gz.001.csv), [q-kop-post-prefetcht0-20261003.tar.gz.002.csv](q-kop-post-prefetcht0-20261003.tar.gz.002.csv), [q-kop-post-prefetcht0-20261003.tar.gz.003.csv](q-kop-post-prefetcht0-20261003.tar.gz.003.csv), [q-kop-post-prefetcht0-20261003.tar.gz.004.csv](q-kop-post-prefetcht0-20261003.tar.gz.004.csv).

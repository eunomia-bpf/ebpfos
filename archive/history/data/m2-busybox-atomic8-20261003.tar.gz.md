# m2-busybox-atomic8-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-atomic8-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 17,506,304 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/atomic8-round.md](../../../experiments/m2-busybox-set/atomic8-round.md):

> The five newly compiled executed functions are `set_personality_64bit`,
> `recalc_sigpending`, `recalc_sigpending_tsk`, `uprobe_deny_signal`, and
> `inode_init_always_gfp`. Four stop at missing native `init_stack` or
> `no_open` BTF; `recalc_sigpending_tsk` stops at the absent
> `bpf_ebpfos_effect_atomic_or8` BTF symbol. All 20 previously admitted
> functions remain admitted. These are compilation gains, not evidence of
> function execution in a component.
>
> Raw baseline: `results/m2-busybox-io-port-20261003/frozen/`.
> Raw candidate: `results/m2-busybox-atomic8-20261003/candidate/`.
> Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `m2-busybox-atomic8-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-atomic8-20261003/candidate/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-atomic8-20261003/candidate/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-busybox-atomic8-20261003/candidate/guests/0/guest.log`: OPEN_FAIL -2
- `m2-busybox-atomic8-20261003/candidate/inventory/functions.tsv`: rows=20774
- `m2-busybox-atomic8-20261003/candidate/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-atomic8-20261003/candidate/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-atomic8-20261003.tar.gz:artifact-counts`: member_bytes=49983178
- `m2-busybox-atomic8-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=5
- `m2-busybox-atomic8-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=137

The extract contains 17,062 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 183 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-busybox-atomic8-20261003.tar.gz.001.csv](m2-busybox-atomic8-20261003.tar.gz.001.csv), [m2-busybox-atomic8-20261003.tar.gz.002.csv](m2-busybox-atomic8-20261003.tar.gz.002.csv).

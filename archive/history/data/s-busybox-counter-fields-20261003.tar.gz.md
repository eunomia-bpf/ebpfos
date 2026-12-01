# s-busybox-counter-fields-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-counter-fields-20261003.tar.gz`. Run date 2026-10-03 (name); workstream S; stored allocation 225,030,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Both arms reuse the 724 unchanged preflight stops, regenerate all 269 roots
> that cleared preflight, and load every emitted BPF object afresh in real
> four-vCPU KVM (`-enable-kvm -cpu host -smp 4`). Raw sources, recipe,
> compilation logs, coverage, objects and guest logs are under
> `results/s-busybox-counter-fields-20261003/`:

Recorded command/input/tool observations:

- `s-busybox-counter-fields-20261003/candidate-full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-counter-fields-20261003/candidate-full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-counter-fields-20261003/candidate-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `s-busybox-counter-fields-20261003/candidate-full/coverage-original-parser.tsv`: counts.first_failure.unmapped_x86_operation=724
- `s-busybox-counter-fields-20261003/candidate-full/coverage-original-parser.tsv`: counts.first_failure.unresolved_external_btf=59
- `s-busybox-counter-fields-20261003/candidate-full/coverage-original-parser.tsv`: rows=993
- `s-busybox-counter-fields-20261003/regression.log`: PASS: named and runtime-loaded counters retain base/field addresses; unknown bases and mismatched operands remain unchanged
- `s-busybox-counter-fields-20261003.tar.gz:artifact-counts`: regular_files=8371
- `s-busybox-counter-fields-20261003.tar.gz:artifact-counts`: member_bytes=268535640

The extract contains 91,581 observation/field/table rows from 203 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,371 regular files and read 7,871 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-busybox-counter-fields-20261003.tar.gz.001.csv](s-busybox-counter-fields-20261003.tar.gz.001.csv), [s-busybox-counter-fields-20261003.tar.gz.002.csv](s-busybox-counter-fields-20261003.tar.gz.002.csv), [s-busybox-counter-fields-20261003.tar.gz.003.csv](s-busybox-counter-fields-20261003.tar.gz.003.csv), [s-busybox-counter-fields-20261003.tar.gz.004.csv](s-busybox-counter-fields-20261003.tar.gz.004.csv), [s-busybox-counter-fields-20261003.tar.gz.005.csv](s-busybox-counter-fields-20261003.tar.gz.005.csv), [s-busybox-counter-fields-20261003.tar.gz.006.csv](s-busybox-counter-fields-20261003.tar.gz.006.csv), [s-busybox-counter-fields-20261003.tar.gz.007.csv](s-busybox-counter-fields-20261003.tar.gz.007.csv), [s-busybox-counter-fields-20261003.tar.gz.008.csv](s-busybox-counter-fields-20261003.tar.gz.008.csv), [s-busybox-counter-fields-20261003.tar.gz.009.csv](s-busybox-counter-fields-20261003.tar.gz.009.csv), [s-busybox-counter-fields-20261003.tar.gz.010.csv](s-busybox-counter-fields-20261003.tar.gz.010.csv), [s-busybox-counter-fields-20261003.tar.gz.011.csv](s-busybox-counter-fields-20261003.tar.gz.011.csv).

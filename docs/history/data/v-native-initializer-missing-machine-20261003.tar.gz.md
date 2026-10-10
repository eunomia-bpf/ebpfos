# v-native-initializer-missing-machine-20261003.tar.gz

Recorded 2026-10-10 from `results/v-native-initializer-missing-machine-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 37,785,600 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> An ordinary full 999-function KVM trial at
> `results/v-native-initializer-missing-machine-20261003/` compiled **260**
> and admitted **95**, the same totals as its ordinary control. Missing-BTF
> first failures fell **81 to 72**; all eight previously named non-static-call
> rows except `vdso_fault` left that class, and two other rows also moved to
> later loader failures. This full trial accidentally used the pinned older
> machine-import plugin instead of the already-landed preemption-balance rule:
> `set_next_task_idle` consequently returned to its preemption-exit rejection.
> Its pointer/invalid first-failure counts (35/32) are not a comparable
> before/after attribution. The ordinary full trial is retained as raw KVM
> evidence, not promoted to a new combined canonical result.

Recorded command/input/tool observations:

- `v-native-initializer-missing-machine-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-native-initializer-missing-machine-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-native-initializer-missing-machine-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-native-initializer-missing-machine-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `v-native-initializer-missing-machine-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `v-native-initializer-missing-machine-20261003/whole-forms.tsv`: rows=52656
- `v-native-initializer-missing-machine-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-native-initializer-missing-machine-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-native-initializer-missing-machine-20261003.tar.gz:artifact-counts`: member_bytes=119109402
- `v-native-initializer-missing-machine-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9
- `v-native-initializer-missing-machine-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=260

The extract contains 39,379 observation/field/table rows from 77 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,717 regular files and read 5,432 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-native-initializer-missing-machine-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-native-initializer-missing-machine-20261003.tar.gz.001.csv](v-native-initializer-missing-machine-20261003.tar.gz.001.csv), [v-native-initializer-missing-machine-20261003.tar.gz.002.csv](v-native-initializer-missing-machine-20261003.tar.gz.002.csv), [v-native-initializer-missing-machine-20261003.tar.gz.003.csv](v-native-initializer-missing-machine-20261003.tar.gz.003.csv), [v-native-initializer-missing-machine-20261003.tar.gz.004.csv](v-native-initializer-missing-machine-20261003.tar.gz.004.csv), [v-native-initializer-missing-machine-20261003.tar.gz.005.csv](v-native-initializer-missing-machine-20261003.tar.gz.005.csv).

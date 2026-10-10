# v-native-ref-candidate999-20261003.tar.gz

Recorded 2026-10-10 from `results/v-native-ref-candidate999-20261003.tar.gz`. Run date 2026-10-03 (name); lane V; stored allocation 53,710,848 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw output is in `results/v-native-ref-control999-20261003/` and
> `results/v-native-ref-candidate999-20261003/`, including `btf-retry/`,
> `btf-merged/coverage.tsv`, and guest logs. `__hrtimer_setup` is the one new
> admission: libbpf resolves `hrtimer_dummy_timeout` to matching-image FUNC BTF
> ID 36401 and the stock verifier admits the BPF program. The source-order
> change caused LLVM 18.1.3's BPF debug emitter to crash on `down_read_trylock`
> in the rule-off control; with the rule on it compiles but fails pointer-type
> verification. The published M2 baseline was 260 / 100, so the landed rule's
> measured movement is **+0 compiled, +1 admitted** versus that baseline.
> The 75 remaining missing-BTF failures include live static-call symbols that
> need update-preserving binding; I owns indirect calls. Verifier admission is
> not live composed execution, and arena compat isolation is not verification.

Recorded command/input/tool observations:

- `v-native-ref-candidate999-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-native-ref-candidate999-20261003/guests/1/guest.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `v-native-ref-candidate999-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-native-ref-candidate999-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `v-native-ref-candidate999-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `v-native-ref-candidate999-20261003/whole-forms.tsv`: rows=52656
- `v-native-ref-candidate999-20261003/whole-forms.tsv`: counts.kind.module_asm=15527
- `v-native-ref-candidate999-20261003/whole-forms.tsv`: counts.kind.asm=32516
- `v-native-ref-candidate999-20261003.tar.gz:artifact-counts`: member_bytes=177672288
- `v-native-ref-candidate999-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18
- `v-native-ref-candidate999-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=341

The extract contains 71,189 observation/field/table rows from 26 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 537 regular files and read 146 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-native-ref-candidate999-20261003/audit/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-native-ref-candidate999-20261003.tar.gz.001.csv](v-native-ref-candidate999-20261003.tar.gz.001.csv), [v-native-ref-candidate999-20261003.tar.gz.002.csv](v-native-ref-candidate999-20261003.tar.gz.002.csv), [v-native-ref-candidate999-20261003.tar.gz.003.csv](v-native-ref-candidate999-20261003.tar.gz.003.csv), [v-native-ref-candidate999-20261003.tar.gz.004.csv](v-native-ref-candidate999-20261003.tar.gz.004.csv), [v-native-ref-candidate999-20261003.tar.gz.005.csv](v-native-ref-candidate999-20261003.tar.gz.005.csv), [v-native-ref-candidate999-20261003.tar.gz.006.csv](v-native-ref-candidate999-20261003.tar.gz.006.csv), [v-native-ref-candidate999-20261003.tar.gz.007.csv](v-native-ref-candidate999-20261003.tar.gz.007.csv), [v-native-ref-candidate999-20261003.tar.gz.008.csv](v-native-ref-candidate999-20261003.tar.gz.008.csv).

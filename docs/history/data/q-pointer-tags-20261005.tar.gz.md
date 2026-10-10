# q-pointer-tags-20261005.tar.gz

Recorded 2026-10-10 from `results/q-pointer-tags-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 7,155,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-pointer-tags-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-pointer-tags-rounds.md):

> cut-rank.tsv ranks source mask candidates by **existing cut
> source-bearing admissions**, then loader admissions and pointer-bitwise
> failures. Inputs are
> the matching-image 1,031-root IR, the pinned cut decision table, and the actual
> 891-object/221-admission load table from
> `results/m2-p-div64-merged-20261004/full-load/coverage.tsv`. The decision-table
> filename says 222; the raw table has 221 program admissions. The source-presence
> join uses the retained `selected891-audited/source-bodies.tsv` snapshot in
> `results/q-pointer-tags-20261005/cut-source-bodies.tsv`; its two whole-table
> admission differences are outside these ranked candidates. Candidate masks
> are not confirmed tag idioms or predicted admissions: a root with a pointer
> failure can also contain ordinary flag masks. Root bodies are inventoried;
> callee closures are not credited to this table. Shifts and pointer hashes are
> excluded from the tag-failure grouping.

Recorded command/input/tool observations:

- `q-pointer-tags-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `q-pointer-tags-20261005/primitive-kvm/guest-no-test-run.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 00:55:19 UTC 2026
- `q-pointer-tags-20261005/primitive-kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-pointer-tags-20261005/primitive-kvm/guest-no-test-run.log`: PTR_TAG_RUN_FAIL mask=1 task=0 cpu=0 round=0 rc=-1 errno=524 retval=0 lookup=0 flags=ffffffffffffffff masked=0 observed=0 expected=feed0123456789ab
- `q-pointer-tags-20261005/ranked-roots.tsv`: counts.first_pointer_bitwise_failure.0=110
- `q-pointer-tags-20261005/virtio-mmio-image-build.log`: CC      arch/x86/boot/compressed/error.o
- `q-pointer-tags-20261005/virtio-mmio-image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#3)
- `q-pointer-tags-20261005/primitive-kvm/guest-no-test-run.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-pointer-tags-20261005/first-failures.tsv`: rows=14
- `q-pointer-tags-20261005.tar.gz:artifact-counts`: regular_files=124
- `q-pointer-tags-20261005.tar.gz:artifact-counts`: member_bytes=25862502

The extract contains 24,477 observation/field/table rows from 22 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 124 regular files and read 101 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-pointer-tags-20261005/split-ready.tsv: 1 rows disagree with the table header
- q-pointer-tags-20261005/split-ready.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-pointer-tags-20261005/first-failures.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-pointer-tags-20261005.tar.gz.001.csv](q-pointer-tags-20261005.tar.gz.001.csv), [q-pointer-tags-20261005.tar.gz.002.csv](q-pointer-tags-20261005.tar.gz.002.csv), [q-pointer-tags-20261005.tar.gz.003.csv](q-pointer-tags-20261005.tar.gz.003.csv).

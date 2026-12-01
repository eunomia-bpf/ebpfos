# sc-l1-refresh-20261016

Recorded 2026-10-10 from `results/sc-l1-refresh-20261016`. Run date 2026-10-16 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/L1-DISPATCH-REFRESH-20261016.md](../../archive/experiments/sc-static-calls/L1-DISPATCH-REFRESH-20261016.md):

> WK/P handoff: `.build/sc-l1-refresh-20261016/{native.bc,compiler.def,registration.def,image/}`. Coalesce the frozen 7bdb9493a unit with newer L1/packed-index changes for the next serial scheduler cut. Runtime publication and eight address refusals remain enforced. No original scheduler body execution, full admission batch or timing claim. Native units and guest metadata identify Clang/LLD 18.1.3 (#6); the inherited executable 2,048 subprogram cap is unchanged, so this is no upstream-budget closure proof.

Recorded command/input/tool observations:

- `sc-l1-refresh-20261016/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sc-l1-refresh-20261016/registration-sentinel/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `sc-l1-refresh-20261016/registration-frame/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `sc-l1-refresh-20261016/prepublish-status.json.gz`: status= M docs/implementation.md  M docs/lessons/earlier-stops-mask-later-failure-counts.md  M docs/lessons/frozen-compiler-header-layout.md  M docs/lessons/indirect-callx.md  M docs/lessons/measurement-identity-drift.md  M docs/lessons/pic-libbpf-shared-llvm-plugin.md  M docs/lessons/px2-bpf-license-symbol.md  M docs/lessons/tsc-aux-label-needs-cpu-initialization-contract.md  M docs/native-set.md  M docs/related-work/new-capabilities.md  M experiments/m2-busybox-set/joined.md  M experiments/m2-busybox-set/report-round.py  M experiments/m2-busybox-set/rerun.py  M archive/experiments/p-planner/entry-table-output.md  M experiments/pp-process-
- `sc-l1-refresh-20261016/final-readback.json.gz`: shared_status= M docs/implementation.md  M docs/lessons/earlier-stops-mask-later-failure-counts.md  M docs/lessons/frozen-compiler-header-layout.md  M docs/lessons/measurement-identity-drift.md  M docs/lessons/performance-attribution.md  M docs/lessons/pic-libbpf-shared-llvm-plugin.md  M docs/lessons/px2-bpf-license-symbol.md  M docs/lessons/tsc-aux-label-needs-cpu-initialization-contract.md  M docs/lessons/typed-import-needs-logical-source-prototype.md  M docs/paper/STATUS.md  M docs/related-work/new-capabilities.md  M experiments/eval/README.md  M experiments/m2-busybox-set/joined.md  M experiments/m2-busybox-set/report-round.py
- `sc-l1-refresh-20261016/registration-serial.log.gz`: PROTO_RESULTS_BEGIN
- `sc-l1-refresh-20261016/registration-serial.log.gz`: PROTO_RESULTS_END
- `sc-l1-refresh-20261016/native-link/linux-zoffset-symbols.log.gz`: 0000000000345910 t error
- `sc-l1-refresh-20261016/registration-frame/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `sc-l1-refresh-20261016/registration-frame/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 137 regular files and read 103 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-l1-refresh-20261016/registration/no-boot.csv.gz: some rows disagree with the table header; the CSV records the extent
- sc-l1-refresh-20261016/registration/no-boot.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-l1-refresh-20261016/registration/positive.csv.gz: some rows disagree with the table header; the CSV records the extent
- sc-l1-refresh-20261016/registration/positive.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-l1-refresh-20261016/registration/target-addresses.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-l1-refresh-20261016/registration-sentinel/no-boot.csv.gz: some rows disagree with the table header; the CSV records the extent
- sc-l1-refresh-20261016/registration-sentinel/no-boot.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- sc-l1-refresh-20261016/registration-sentinel/positive.csv.gz: some rows disagree with the table header; the CSV records the extent

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sc-l1-refresh-20261016.001.csv](sc-l1-refresh-20261016.001.csv).

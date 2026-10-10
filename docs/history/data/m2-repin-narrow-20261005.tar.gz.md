# m2-repin-narrow-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-repin-narrow-20261005.tar.gz`. Run date 2026-10-05 (name); lane M2; stored allocation 15,106,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> Current inputs, STATUS and R/I/S/P/U/Q/V/LK handoff published. Removed Python
> paths present 0/82, none restored/copied/called; only orchestration/reporting
> Python used. One active owned kernel build reused, two jobs; completed raw
> compressed and own guest/object copies retired. Raw `results/m2-repin-narrow-20261005.tar.gz`.

Recorded command/input/tool observations:

- `m2-repin-narrow-20261005/features/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #23 SMP PREEMPT Mon Oct  5 17:55:29 UTC 2026
- `m2-repin-narrow-20261005/native/lto-link-command.txt`: /workspaces/repository/scripts/lld-native-vars.sh --save-temps -m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack -r -o /workspaces/repository/.build/m2-canonical-de109/lto-vmlinux.o -T .tmp_initcalls.lds --whole-archive vmlinux.a --no-whole-archive --start-group --end-group
- `m2-repin-narrow-20261005/native/map-link-command.txt`: /workspaces/repository/scripts/lld-native-vars.sh -m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack -z max-page-size=0x200000 --build-id=sha1 --orphan-handling=warn --script=/workspaces/repository/.build/m2-canonical-de109/build/arch/x86/kernel/vmlinux.lds -Map=/workspaces/canonical/20261005-dd9ff6c42-0865d17a/linker.map -o /workspaces/repository/.build/m2-canonical-de109/map-vmlinux --whole-archive vmlinux.o .vmlinux.export.o init/version-timestamp.o --no-whole-archive --start-group --end-group /workspaces/repository/.build/m2-ca

Observed results (source statements, including failed attempts):

- `m2-repin-narrow-20261005/cohort/canonical-executed.tsv`: counts.first_failure.=1027
- `m2-repin-narrow-20261005/control-report.log`: | codegen | <inline asm>:1:2: error: invalid register/token name (54); call_argument_limit (39); bpf_stack_limit (21); … | 160 |
- `m2-repin-narrow-20261005/cohort/canonical-executed.tsv`: rows=1027
- `m2-repin-narrow-20261005/cohort/canonical.json`: count=1027
- `m2-repin-narrow-20261005/trace/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-repin-narrow-20261005/trace/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-repin-narrow-20261005/trace-driver.log`: BUSYBOX_TRACE_PASS /workspaces/repository/.build/m2-canonical-de109/measure-narrow/trace

The extract contains 103,627 observation/field/table rows from 51 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 99 regular files and read 94 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m2-repin-narrow-20261005/features/feature-bits.tsv: 768 rows disagree with the table header
- m2-repin-narrow-20261005/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m2-repin-narrow-20261005.tar.gz.001.csv](m2-repin-narrow-20261005.tar.gz.001.csv), [m2-repin-narrow-20261005.tar.gz.002.csv](m2-repin-narrow-20261005.tar.gz.002.csv), [m2-repin-narrow-20261005.tar.gz.003.csv](m2-repin-narrow-20261005.tar.gz.003.csv), [m2-repin-narrow-20261005.tar.gz.004.csv](m2-repin-narrow-20261005.tar.gz.004.csv), [m2-repin-narrow-20261005.tar.gz.005.csv](m2-repin-narrow-20261005.tar.gz.005.csv), [m2-repin-narrow-20261005.tar.gz.006.csv](m2-repin-narrow-20261005.tar.gz.006.csv), [m2-repin-narrow-20261005.tar.gz.007.csv](m2-repin-narrow-20261005.tar.gz.007.csv), [m2-repin-narrow-20261005.tar.gz.008.csv](m2-repin-narrow-20261005.tar.gz.008.csv), [m2-repin-narrow-20261005.tar.gz.009.csv](m2-repin-narrow-20261005.tar.gz.009.csv), [m2-repin-narrow-20261005.tar.gz.010.csv](m2-repin-narrow-20261005.tar.gz.010.csv), [m2-repin-narrow-20261005.tar.gz.011.csv](m2-repin-narrow-20261005.tar.gz.011.csv).

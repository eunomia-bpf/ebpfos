# i-array-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-array-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 13,828,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Image, IR and map remain only on PVC. Actual native addresses, CPU features,
> service and operation IDs, native BTF function inventory, libbpf, manifest
> and cohort are included. Raw results/i-array-var-btf-20261005.tar.gz retains
> commands, first rejected array encoding, corrected stock BTF guest, trace,
> complete751-object logs and paired per-root outcomes. Latest complete
> composed metric below now uses R's completed dd9 round. The old751 control
> has established compiled/admitted movement0/0 and no new composition.

Recorded command/input/tool observations:

- `i-array-var-btf-20261005/features/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #24 SMP PREEMPT Mon Oct  5 18:09:51 UTC 2026
- `i-array-var-btf-20261005/pin/lto-link-command.txt`: /workspaces/repository/scripts/lld-native-vars.sh --save-temps -m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack -r -o /workspaces/repository/.build/i-native-btf/pin-work/lto-vmlinux.o -T .tmp_initcalls.lds --whole-archive vmlinux.a --no-whole-archive --start-group --end-group
- `i-array-var-btf-20261005/pin/map-link-command.txt`: /workspaces/repository/scripts/lld-native-vars.sh -m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack -z max-page-size=0x200000 --build-id=sha1 --orphan-handling=warn --script=/workspaces/repository/.build/i-native-btf/pin-work/build/arch/x86/kernel/vmlinux.lds -Map=/workspaces/canonical/20261005-dd9ff-i-arrays/linker.map -o /workspaces/repository/.build/i-native-btf/pin-work/map-vmlinux --whole-archive vmlinux.o .vmlinux.export.o init/version-timestamp.o --no-whole-archive --start-group --end-group /workspaces/repository/.build/i-nati

Observed results (source statements, including failed attempts):

- `i-array-var-btf-20261005/cohort/canonical-executed.tsv`: counts.first_failure.=1062
- `i-array-var-btf-20261005/cohort/canonical-executed.tsv`: outcomes[0].first_failure=
- `i-array-var-btf-20261005/build.tsv`: rows=751
- `i-array-var-btf-20261005/build.tsv`: counts.stage.built=751
- `i-array-var-btf-20261005/cohort/canonical-executed.tsv`: rows=1062
- `i-array-var-btf-20261005/var-delta.json`: debug_count=9508
- `i-array-var-btf-20261005.tar.gz:artifact-counts`: regular_files=108
- `i-array-var-btf-20261005.tar.gz:artifact-counts`: member_bytes=54634437

The extract contains 47,593 observation/field/table rows from 30 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 108 regular files and read 96 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-array-var-btf-20261005/features/feature-bits.tsv: 768 rows disagree with the table header
- i-array-var-btf-20261005/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-array-var-btf-20261005.tar.gz.001.csv](i-array-var-btf-20261005.tar.gz.001.csv), [i-array-var-btf-20261005.tar.gz.002.csv](i-array-var-btf-20261005.tar.gz.002.csv), [i-array-var-btf-20261005.tar.gz.003.csv](i-array-var-btf-20261005.tar.gz.003.csv), [i-array-var-btf-20261005.tar.gz.004.csv](i-array-var-btf-20261005.tar.gz.004.csv), [i-array-var-btf-20261005.tar.gz.005.csv](i-array-var-btf-20261005.tar.gz.005.csv).

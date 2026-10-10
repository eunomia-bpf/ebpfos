# i-import-abi-20261004.tar.gz

Recorded 2026-10-10 from `results/i-import-abi-20261004.tar.gz`. Run date 2026-10-04 (name); lane I; stored allocation 6,365,184 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> The completed baseline archive was compacted during this active run, removing
> some live input paths. The exact inputs were recovered from that archive and
> copied into the active run. **221 missing-input attempts** are preserved as
> excluded diagnostics and retried with identical inputs/options; they are not
> compiler regressions. A concurrently changed shared loader required a frozen
> 3ef05292 loader source to match the original library. Its failed build attempt
> is separate from all measured KVM loads. Raw evidence and recovery details are
> under `results/i-import-abi-20261004/`.

Recorded command/input/tool observations:

- `i-import-abi-20261004/abi-emission-guest/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct  4 14:27:41 UTC 2026
- `i-import-abi-20261004/fixture/retrofitted-btf-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-import-abi-20261004/fixture/linked-retrofitted-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026

Observed results (source statements, including failed attempts):

- `i-import-abi-20261004/archive-paths.txt`: i-native-globals-20261004/rejected-image.bzImage
- `i-import-abi-20261004/archive-paths.txt`: i-native-globals-20261004/native-rejected-feature-inputs.log
- `i-import-abi-20261004/archive-paths.txt`: i-native-globals-20261004/paired-summary.json
- `i-import-abi-20261004.tar.gz:artifact-counts`: member_bytes=29184699
- `i-import-abi-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=13
- `i-import-abi-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10

The extract contains 101,542 observation/field/table rows from 56 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,554 regular files and read 1,475 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-import-abi-20261004/runtime-addresses-exact/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-import-abi-20261004/features-exact/feature-bits.tsv: 768 rows disagree with the table header
- i-import-abi-20261004/features-exact/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-import-abi-20261004/frozen-inputs/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-import-abi-20261004/fixture/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-import-abi-20261004.tar.gz.001.csv](i-import-abi-20261004.tar.gz.001.csv), [i-import-abi-20261004.tar.gz.002.csv](i-import-abi-20261004.tar.gz.002.csv), [i-import-abi-20261004.tar.gz.003.csv](i-import-abi-20261004.tar.gz.003.csv), [i-import-abi-20261004.tar.gz.004.csv](i-import-abi-20261004.tar.gz.004.csv), [i-import-abi-20261004.tar.gz.005.csv](i-import-abi-20261004.tar.gz.005.csv), [i-import-abi-20261004.tar.gz.006.csv](i-import-abi-20261004.tar.gz.006.csv), [i-import-abi-20261004.tar.gz.007.csv](i-import-abi-20261004.tar.gz.007.csv), [i-import-abi-20261004.tar.gz.008.csv](i-import-abi-20261004.tar.gz.008.csv), [i-import-abi-20261004.tar.gz.009.csv](i-import-abi-20261004.tar.gz.009.csv), [i-import-abi-20261004.tar.gz.010.csv](i-import-abi-20261004.tar.gz.010.csv).

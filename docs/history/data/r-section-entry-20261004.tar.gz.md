# r-section-entry-20261004.tar.gz

Recorded 2026-10-10 from `results/r-section-entry-20261004.tar.gz`. Run date 2026-10-04 (name); lane R; stored allocation 520,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/README.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/README.md):

> ```sh
> python3 experiments/lk-component-linker/cohort.py \
>   --inventory results/lk-cohort-20261004/native-inventory.tsv \
>   --signatures .build/r-f696-route/normal-entry/signatures-144.json \
>   --shared-args .build/r-f696-route/normal-entry/shared-144.json \
>   --abi-plugin .build/r-f696-route/normal-entry/abi.so \
>   --lower-wide-arithmetic \
>   --section-plugin .build/r-f696-route/section-entry/sections.so \
>   --section-features results/r-section-entry-20261004/features/feature-bits.tsv \
>   --x86-plugin .build/r-f696-route/section-entry/p.so \
>   --baseline .build/r-f696-route/section-entry/objects-144 \
>   --other-baseline .build/r-f696-route/section-entry/objects-144 \
>   --out results/lk-section-next \
>   --run cut:fault_in_kernel_space --run cut:copy_from_kernel_nofault_allowed
> ```

Recorded command/input/tool observations:

- `r-section-entry-20261004/features/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026
- `r-section-entry-20261004/all-available/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026
- `r-section-entry-20261004/control/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026

Observed results (source statements, including failed attempts):

- `r-section-entry-20261004/all-available/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: -EACCES
- `r-section-entry-20261004/all-available/console.log`: libbpf: prog 'ebpfos_function_entry': failed to load: -EACCES
- `r-section-entry-20261004/features/qemu-exit-code.txt`: 0
- `r-section-entry-20261004/features/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-section-entry-20261004/features/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-section-entry-20261004/final/calls.tsv`: numeric.compiled_calls.count=27
- `r-section-entry-20261004.tar.gz:artifact-counts`: regular_files=25
- `r-section-entry-20261004.tar.gz:artifact-counts`: member_bytes=2812272

The extract contains 4,028 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 25 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- r-section-entry-20261004/features/feature-bits.tsv: 768 rows disagree with the table header
- r-section-entry-20261004/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-section-entry-20261004.tar.gz.001.csv](r-section-entry-20261004.tar.gz.001.csv).

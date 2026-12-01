# m3-cpp-migration-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-cpp-migration-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> ```sh
> sh tools/componentizer/migrate/build-version-pass.sh .build/m3-cpp-port/version-pass
> python3 tools/componentizer/migrate/test_version_pass.py .build/m3-cpp-port/version-pass
> M3_PIPE_VERSION_RUN="$PWD/results/m3-cpp-migration-20261005/kvm" \
>   sh experiments/m3-components/run-pipe-version-kvm.sh
> ```

Recorded command/input/tool observations:

- `m3-cpp-migration-20261005/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026
- `m3-cpp-migration-20261005/kvm/bpf-compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m3-cpp-migration-20261005/kvm/qemu-exit-code.txt`: 1
- `m3-cpp-migration-20261005/kvm/guest.log`: [    1.318653] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `m3-cpp-migration-20261005/kvm/guest.log`: [    1.715943] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `m3-cpp-migration-20261005/kvm/guest.log`: [    2.034434] g-arena (92) used greatest stack depth: 13016 bytes left
- `m3-cpp-migration-20261005/kvm/guest.log`: [    2.197502] g-pipe-version (94) used greatest stack depth: 12904 bytes left
- `m3-cpp-migration-20261005/kvm/guest.log`: G_PIPE_VERSION_FAULT migrated=8 error=EINVAL

The extract contains 68 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-cpp-migration-20261005.tar.gz.001.csv](m3-cpp-migration-20261005.tar.gz.001.csv).

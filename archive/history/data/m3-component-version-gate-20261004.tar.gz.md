# m3-component-version-gate-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-component-version-gate-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M3; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> Run `sh experiments/m3-components/run-version-kvm.sh`. It reuses G's existing
> eventfd route-gate fixture, generating `eventfd_ctx_v2` by adding one field
> to the fixture image's BTF. `version_pass.cpp` emits the field migration as
> LLVM IR and version hashes from the old and new arena BTF layouts; `llc`
> compiles the migration for the native quiesce fixture. The fixture quiesces
> a live eventfd, exports it through G, migrates the staged arena object, and
> checks that the BTF-selected `count` field was copied. Admitted BPF programs
> read both `count` and the new field, increment them in the staged object, and
> read back the result. A concurrent zero-value write on the same live FD stays
> blocked by the route gate during migration and candidate execution. The fixture
> discards the dirty candidate, resumes the native route, confirms that the
> write completes, and checks the original count. The runner uses four vCPUs
> and writes small raw logs to `results/m3-component-version-gate-20261004/`; build
> outputs stay in `.build/m3-g-migrate/`. The generated result is in
> `VERSIONED-UPGRADE.md`.

Recorded command/input/tool observations:

- `m3-component-version-gate-20261004/guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026
- `m3-component-version-gate-20261004/g-baseline-guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-component-version-gate-20261004/qemu-exit-code.txt`: 1
- `m3-component-version-gate-20261004/guest.log`: [    2.110200] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `m3-component-version-gate-20261004/guest.log`: [    2.347861] kwatchdog (80) used greatest stack depth: 15528 bytes left
- `m3-component-version-gate-20261004/g-baseline-guest.log`: [    4.051001] g-arena (94) used greatest stack depth: 13016 bytes left
- `m3-component-version-gate-20261004.tar.gz:artifact-counts`: regular_files=5
- `m3-component-version-gate-20261004.tar.gz:artifact-counts`: member_bytes=58686

The extract contains 74 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-component-version-gate-20261004.tar.gz.001.csv](m3-component-version-gate-20261004.tar.gz.001.csv).

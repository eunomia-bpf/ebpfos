# m3-version-publication-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-version-publication-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M3; stored allocation 3,604,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> Run `sh experiments/m3-components/run-pipe-version-kvm.sh` to migrate the
> owned `pipe_buffer` array from a quiesced pipe. The runner checks that the old
> arena BTF layout hash equals the discovered component's owned type version
> in the pinned canonical manifest, generates the added-field migration, and stages the array with the
> `pipe_inode_info.bufs` pointer updated. Admitted BPF checks that the selected
> buffer is reachable through the owner and mutates it while a pipe write is gated.
> Static diagnostic accessor C is compiled for old/new layout constants emitted
> by the C++ BTF tool, using BTF-selected scalar fields and the owner pointer. The workload publishes
> an old-layout package at L1 epoch 1, a migrated package at epoch 2, and a fresh
> old-layout package at epoch 3 for rollback. One loaded BPF caller reads through
> the L1 root-call kfunc at every epoch. The caller's complete kfunc types are
> generated from the guest BTF to satisfy libbpf's type matching. Each package
> uses separate arena/root maps and an admission grant; grants are consumed on
> publication, so rollback loads and seals a fresh package. After rollback,
> G releases the original graph and native pipe reads verify its bytes. The
> same guest injects a generated migration failure after eight entries and
> checks native recovery.
> The evolved BTF keeps the name `pipe_buffer` and its type ID; all existing
> pointer and typedef references still target it. Same-name growth of an embedded
> value is refused because it would require updating the enclosing layout.
> The runner renders its measured results with `pipe_version_report.py` [context excerpt ends]

Recorded command/input/tool observations:

- `m3-version-publication-20261004/kvm-call/guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026
- `m3-version-publication-20261004/kvm-final/guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026
- `m3-version-publication-20261004/kvm-final/bpf-compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m3-version-publication-20261004/kvm-call/guest.log`: G_PIPE_VERSION_CALL_FAIL label=PUBLISHED_OLD rc=-22 retval=0 epoch=1 output=0 errno=22
- `m3-version-publication-20261004/kvm-call/guest.log`: G_PIPE_VERSION_PUBLICATION_FAIL epoch=1 errno=22
- `m3-version-publication-20261004/kvm-call/qemu-exit-code.txt`: 3
- `m3-version-publication-20261004/kvm-call/guest.log`: [    1.228373] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `m3-version-publication-20261004/kvm-call/guest.log`: [    1.623765] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `m3-version-publication-20261004/kvm-rollback/guest.log`: G_PIPE_VERSION_FAULT migrated=8 error=EINVAL
- `m3-version-publication-20261004.tar.gz:artifact-counts`: regular_files=35
- `m3-version-publication-20261004.tar.gz:artifact-counts`: member_bytes=3766877

The extract contains 168,856 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-version-publication-20261004.tar.gz.001.csv](m3-version-publication-20261004.tar.gz.001.csv), [m3-version-publication-20261004.tar.gz.002.csv](m3-version-publication-20261004.tar.gz.002.csv), [m3-version-publication-20261004.tar.gz.003.csv](m3-version-publication-20261004.tar.gz.003.csv), [m3-version-publication-20261004.tar.gz.004.csv](m3-version-publication-20261004.tar.gz.004.csv), [m3-version-publication-20261004.tar.gz.005.csv](m3-version-publication-20261004.tar.gz.005.csv), [m3-version-publication-20261004.tar.gz.006.csv](m3-version-publication-20261004.tar.gz.006.csv), [m3-version-publication-20261004.tar.gz.007.csv](m3-version-publication-20261004.tar.gz.007.csv), [m3-version-publication-20261004.tar.gz.008.csv](m3-version-publication-20261004.tar.gz.008.csv), [m3-version-publication-20261004.tar.gz.009.csv](m3-version-publication-20261004.tar.gz.009.csv), [m3-version-publication-20261004.tar.gz.010.csv](m3-version-publication-20261004.tar.gz.010.csv), [m3-version-publication-20261004.tar.gz.011.csv](m3-version-publication-20261004.tar.gz.011.csv), [m3-version-publication-20261004.tar.gz.012.csv](m3-version-publication-20261004.tar.gz.012.csv), [m3-version-publication-20261004.tar.gz.013.csv](m3-version-publication-20261004.tar.gz.013.csv), [m3-version-publication-20261004.tar.gz.014.csv](m3-version-publication-20261004.tar.gz.014.csv), [m3-version-publication-20261004.tar.gz.015.csv](m3-version-publication-20261004.tar.gz.015.csv), [m3-version-publication-20261004.tar.gz.016.csv](m3-version-publication-20261004.tar.gz.016.csv), [m3-version-publication-20261004.tar.gz.017.csv](m3-version-publication-20261004.tar.gz.017.csv), [m3-version-publication-20261004.tar.gz.018.csv](m3-version-publication-20261004.tar.gz.018.csv), [m3-version-publication-20261004.tar.gz.019.csv](m3-version-publication-20261004.tar.gz.019.csv), [m3-version-publication-20261004.tar.gz.020.csv](m3-version-publication-20261004.tar.gz.020.csv), [m3-version-publication-20261004.tar.gz.021.csv](m3-version-publication-20261004.tar.gz.021.csv), [m3-version-publication-20261004.tar.gz.022.csv](m3-version-publication-20261004.tar.gz.022.csv), [m3-version-publication-20261004.tar.gz.023.csv](m3-version-publication-20261004.tar.gz.023.csv).

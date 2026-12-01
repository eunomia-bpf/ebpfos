# m3-bulk-ownership-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-bulk-ownership-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M3; stored allocation 3,829,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The bulk ownership rerun and its automatically generated before/after delta
> are in `results/m3-bulk-ownership-20261004/`. Whole-IR outputs reuse
> `.build/m3-discovery-inputs/ownership/`; the P inventory is reused from
> `.build/m3-discovery-inputs/ops-callback/`. The superseded ownership output was
> removed; large IR stays outside `results/`. All BTF type-version entries are
> unchanged. The existing G publication/rollback guest is rerun against the
> new manifest in `results/m3-bulk-ownership-20261004/kvm/`. These new
> assignments are static candidates, not compiled or composed kernel functions.

Recorded command/input/tool observations:

- `m3-bulk-ownership-20261004/ownership-compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-bulk-ownership-20261004/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026
- `m3-bulk-ownership-20261004/kvm/bpf-compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m3-bulk-ownership-20261004/manifest.json.gz`: callback_registrations[1].status=btf_type_mismatch
- `m3-bulk-ownership-20261004/manifest.json.gz`: callback_registrations[2].status=btf_type_mismatch
- `m3-bulk-ownership-20261004/manifest.json.gz`: callback_registrations[0].status=typed
- `m3-bulk-ownership-20261004/kvm/guest.log`: G_PIPE_VERSION_FAULT migrated=8 error=EINVAL
- `m3-bulk-ownership-20261004.tar.gz:artifact-counts`: regular_files=17
- `m3-bulk-ownership-20261004.tar.gz:artifact-counts`: member_bytes=3873534

The extract contains 169,074 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-bulk-ownership-20261004.tar.gz.001.csv](m3-bulk-ownership-20261004.tar.gz.001.csv), [m3-bulk-ownership-20261004.tar.gz.002.csv](m3-bulk-ownership-20261004.tar.gz.002.csv), [m3-bulk-ownership-20261004.tar.gz.003.csv](m3-bulk-ownership-20261004.tar.gz.003.csv), [m3-bulk-ownership-20261004.tar.gz.004.csv](m3-bulk-ownership-20261004.tar.gz.004.csv), [m3-bulk-ownership-20261004.tar.gz.005.csv](m3-bulk-ownership-20261004.tar.gz.005.csv), [m3-bulk-ownership-20261004.tar.gz.006.csv](m3-bulk-ownership-20261004.tar.gz.006.csv), [m3-bulk-ownership-20261004.tar.gz.007.csv](m3-bulk-ownership-20261004.tar.gz.007.csv), [m3-bulk-ownership-20261004.tar.gz.008.csv](m3-bulk-ownership-20261004.tar.gz.008.csv), [m3-bulk-ownership-20261004.tar.gz.009.csv](m3-bulk-ownership-20261004.tar.gz.009.csv), [m3-bulk-ownership-20261004.tar.gz.010.csv](m3-bulk-ownership-20261004.tar.gz.010.csv), [m3-bulk-ownership-20261004.tar.gz.011.csv](m3-bulk-ownership-20261004.tar.gz.011.csv), [m3-bulk-ownership-20261004.tar.gz.012.csv](m3-bulk-ownership-20261004.tar.gz.012.csv), [m3-bulk-ownership-20261004.tar.gz.013.csv](m3-bulk-ownership-20261004.tar.gz.013.csv), [m3-bulk-ownership-20261004.tar.gz.014.csv](m3-bulk-ownership-20261004.tar.gz.014.csv), [m3-bulk-ownership-20261004.tar.gz.015.csv](m3-bulk-ownership-20261004.tar.gz.015.csv), [m3-bulk-ownership-20261004.tar.gz.016.csv](m3-bulk-ownership-20261004.tar.gz.016.csv), [m3-bulk-ownership-20261004.tar.gz.017.csv](m3-bulk-ownership-20261004.tar.gz.017.csv), [m3-bulk-ownership-20261004.tar.gz.018.csv](m3-bulk-ownership-20261004.tar.gz.018.csv), [m3-bulk-ownership-20261004.tar.gz.019.csv](m3-bulk-ownership-20261004.tar.gz.019.csv), [m3-bulk-ownership-20261004.tar.gz.020.csv](m3-bulk-ownership-20261004.tar.gz.020.csv), [m3-bulk-ownership-20261004.tar.gz.021.csv](m3-bulk-ownership-20261004.tar.gz.021.csv), [m3-bulk-ownership-20261004.tar.gz.022.csv](m3-bulk-ownership-20261004.tar.gz.022.csv).

# m3-bulk-ownership-20261004.tar.gz

Recorded 2026-10-10 from `results/m3-bulk-ownership-20261004.tar.gz`. Run date 2026-10-04 (name); lane M3; stored allocation 3,829,760 bytes.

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

- `m3-bulk-ownership-20261004/kvm/qemu-exit-code.txt`: 1
- `m3-bulk-ownership-20261004/kvm/guest.log`: [    1.210243] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `m3-bulk-ownership-20261004/kvm/guest.log`: [    1.611426] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `m3-bulk-ownership-20261004/kvm/guest.log`: G_LIVE_ARENA_PASS native_retained=1
- `m3-bulk-ownership-20261004/kvm/guest.log`: [    1.923135] g-arena (90) used greatest stack depth: 13016 bytes left
- `m3-bulk-ownership-20261004/kvm/guest.log`: G_PIPE_VERSION_FAULT migrated=8 error=EINVAL

The extract contains 199 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-bulk-ownership-20261004/manifest.json.gz: decompressed text exceeds 32000000 bytes bytes of text not read

CSV extracts: [m3-bulk-ownership-20261004.tar.gz.001.csv](m3-bulk-ownership-20261004.tar.gz.001.csv).

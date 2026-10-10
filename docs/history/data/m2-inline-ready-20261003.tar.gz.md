# m2-inline-ready-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-inline-ready-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 36,139,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ENTRY-CONTEXT.md):

> Raw paths: `results/m2-inline-ready-20261003/full/` (first row),
> `results/m2-context-inline-20261003/full/` (second),
> `results/m2-context-final-20261003/full/` (third), and
> `results/m2-context-link-20261003/full/` (fourth). Each full run completed
> all selected functions and all its four-vCPU KVM guest batches reached
> `F_GUEST_END`. The final run loaded all 252 objects across 100/100/52
> cases. Generated assembly, guest initramfs copies, and guest filesystem
> copies were removed after retaining raw logs and objects to conserve disk.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ENTRY-INLINE.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ENTRY-INLINE.md):

> The paired 993-function comparison uses the matching image with SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
> Clang/LLVM 18.1.3, Linux 7.1.8, compiler and root revision `90eb351a`, and
> the same machine table and F/P/U/ABI/machine/root/prune source snapshots.
> The runner input manifests differ only in `entry_inline_target` and an unused
> `optimize_entry` default recorded by the current run driver. The earlier
> run's raw coverage is `results/m2-bit64-carry-20261003/full/`; the new raw
> coverage, objects, failure logs, and three four-vCPU KVM guest logs are in
> `results/m2-inline-ready-20261003/full/`. All 249 load cases completed, all
> three guests printed `F_GUEST_END`, and the driver exited successfully.

Recorded command/input/tool observations:

- `m2-inline-ready-20261003/full/work/12983/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/12983/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/12983.o
- `m2-inline-ready-20261003/full/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/12217/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/12217.o
- `m2-inline-ready-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/3551/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/3551.o
- `m2-inline-ready-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/6345/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/6345.o
- `m2-inline-ready-20261003/full/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/3162/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/3162.o
- `m2-inline-ready-20261003/full/work/13210/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/13210/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/13210.o
- `m2-inline-ready-20261003/full/work/12290/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/12290/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/12290.o
- `m2-inline-ready-20261003/full/work/11679/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-inline-ready-20261003/full/work/11679/inline.bc -o /workspaces/repository/results/m2-inline-ready-20261003/full/objects/11679.o

Observed results (source statements, including failed attempts):

- `m2-inline-ready-20261003/full/work/12983/codegen-mc.log`: /workspaces/repository/results/m2-inline-ready-20261003/full/work/12983/codegen.s:631:2: error: invalid register/token name
- `m2-inline-ready-20261003/full/work/12983/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-inline-ready-20261003/full/work/12217/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-inline-ready-20261003/full/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-inline-ready-20261003/full/inventory/functions.tsv`: numeric.internal_calls.count=20800
- `m2-inline-ready-20261003/full/inventory/functions.tsv`: numeric.donor_calls.count=20800
- `m2-inline-ready-20261003/full/inventory/functions.tsv`: numeric.indirect_calls.count=20800
- `m2-inline-ready-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `m2-inline-ready-20261003/full/guests/1/qemu-exit-code.txt`: 0
- `m2-inline-ready-20261003/full/guests/2/qemu-exit-code.txt`: 0
- `m2-inline-ready-20261003/idempotent-table.tsv`: counts.kind.asm=572
- `m2-inline-ready-20261003/idempotent-table.tsv`: counts.kind.intrinsic=2
- `m2-inline-ready-20261003/idempotent-table.tsv`: counts.kind.module_asm=384
- `m2-inline-ready-20261003/idempotent-table.tsv`: counts.call_kind.call=563
- `m2-inline-ready-20261003/idempotent-table.tsv`: counts.call_kind.callbr=11
- `m2-inline-ready-20261003/idempotent-table.tsv`: counts.call_kind.module=384

The extract contains 44,738 observation/field/table rows from 42 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,311 regular files and read 4,037 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-inline-ready-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-inline-ready-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-inline-ready-20261003/full/guests/0/guest.log: 4083063 bytes of text not read
- m2-inline-ready-20261003/full/guests/1/guest.log: 4466869 bytes of text not read
- m2-inline-ready-20261003/full/guests/2/guest.log: 2929141 bytes of text not read
- m2-inline-ready-20261003/full/work/12983/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-inline-ready-20261003/full/work/6430/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-inline-ready-20261003/full/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

36 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-inline-ready-20261003.tar.gz.key-001.csv](m2-inline-ready-20261003.tar.gz.key-001.csv), [m2-inline-ready-20261003.tar.gz.key-002.csv](m2-inline-ready-20261003.tar.gz.key-002.csv), [m2-inline-ready-20261003.tar.gz.key-003.csv](m2-inline-ready-20261003.tar.gz.key-003.csv), [m2-inline-ready-20261003.tar.gz.key-004.csv](m2-inline-ready-20261003.tar.gz.key-004.csv), [m2-inline-ready-20261003.tar.gz.key-005.csv](m2-inline-ready-20261003.tar.gz.key-005.csv).

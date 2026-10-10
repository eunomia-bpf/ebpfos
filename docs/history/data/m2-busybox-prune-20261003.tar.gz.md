# m2-busybox-prune-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-prune-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 61,816,832 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/prune-round.md](../../../experiments/m2-busybox-set/prune-round.md):

> Raw control: `results/m2-busybox-postdom-20261003/full/`. Raw candidate and
> focused run: `results/m2-busybox-prune-20261003/{full,btf35}/`.
> These are synthetic map-backed load probes, not composed BusyBox execution
> or live replacement. Arena isolation is not verification.

From [experiments/p-planner/atomic16/STATUS.md](../../../experiments/p-planner/atomic16/STATUS.md):

> - Generic lowering: the exact x86 `lock btsl` carry form becomes a sequentially consistent 32-bit atomic OR with the original signed bit displacement. The exact `xchgw` form calls a size-checked, non-sleeping L1 16-bit atomic exchange effect. No raw pointer is forged; verifier pointer and 2-byte bounds checks still apply.
> - Kernel effect commit: `5532360e9` on `ebpfos/v7.1.8`. `services.o` builds; disassembly shows native `xchg %ax,(%rdi)` after the pointer and size checks.
> - Exact-image paired preflight releases 52 of 1,021 traced functions. Raw result: `results/p-atomic16-20261003/focus/`; all 52 advance from `unmapped_x86_operation` to `unmapped_inline_asm`, then stop on dynamic `%gs` per-CPU increments (51) or `__multi3` (1). Focused compiler result: 0/52 BPF compiled, 0/52 admitted; no guest load ran because no object was emitted.
> - Latest complete same-image set: `results/m2-busybox-prune-20261003/full/coverage.tsv`, 163/1,021 compiled and 41/1,021 stock-verifier admitted. This isolated pair adds **0 compiled and 0 verified**; a new full census was not run. Compiler/pass set: Clang/LLVM 18.1.3, pinned `1aca9201` F/U/arena and `9672af65` checked root, with the local P change. Image SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d` matches the BusyBox trace, but predates the new effect, so effect BTF resolution is not tested here.
> - Next step: typed per-CPU operand service or compiler proof for the dynamic `%gs` pointer form; no verifier relaxation or raw address conversion. The admitted set is synthetic load admission, not compiled execution of the BusyBox path. Arena isolation does not establish verification.

Recorded command/input/tool observations:

- `m2-busybox-prune-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-prune-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/3551.o
- `m2-busybox-prune-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/6345.o
- `m2-busybox-prune-20261003/full/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/3162/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/3162.o
- `m2-busybox-prune-20261003/full/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/14314/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/14314.o
- `m2-busybox-prune-20261003/full/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/11507/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/11507.o
- `m2-busybox-prune-20261003/full/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/3404/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/3404.o
- `m2-busybox-prune-20261003/full/work/12813/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-prune-20261003/full/work/12813/abi.bc -o /workspaces/repository/results/m2-busybox-prune-20261003/full/objects/12813.o

Observed results (source statements, including failed attempts):

- `m2-busybox-prune-20261003/full/guests/1/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-prune-20261003/full/guests/1/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-prune-20261003/full/guests/1/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-prune-20261003/full/guests/1/guest.log`: OPEN_FAIL -2
- `m2-busybox-prune-20261003/full/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-prune-20261003/full/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-prune-20261003/full/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-prune-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-prune-20261003/full/guests/1/qemu-exit-code.txt`: 0
- `m2-busybox-prune-20261003/full/guests/1/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-prune-20261003/btf35/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-prune-20261003/btf35/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-prune-20261003/btf35/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-prune-20261003/btf35/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-prune-20261003/btf35/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-prune-20261003/btf35/machine-table.tsv`: counts.call_kind.module=384

The extract contains 29,710 observation/field/table rows from 76 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,098 regular files and read 3,620 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-prune-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-prune-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-prune-20261003/full/guests/0/guest.log: 3576740 bytes of text not read
- m2-busybox-prune-20261003/full/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-prune-20261003/full/work/12456/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-prune-20261003/full/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-prune-20261003/full/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-prune-20261003/full/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

65 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-busybox-prune-20261003.tar.gz.key-001.csv](m2-busybox-prune-20261003.tar.gz.key-001.csv), [m2-busybox-prune-20261003.tar.gz.key-002.csv](m2-busybox-prune-20261003.tar.gz.key-002.csv), [m2-busybox-prune-20261003.tar.gz.key-003.csv](m2-busybox-prune-20261003.tar.gz.key-003.csv), [m2-busybox-prune-20261003.tar.gz.key-004.csv](m2-busybox-prune-20261003.tar.gz.key-004.csv).

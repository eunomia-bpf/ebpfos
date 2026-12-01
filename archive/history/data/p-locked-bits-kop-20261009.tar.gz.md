# LOCK BTS/BTR64: saved host comparison

Raw run: `results/p-locked-bits-kop-20261009.tar.gz` (2026-10-09, workstream P).
CSV pages preserve frozen source keys, build/lift/codegen commands, versions,
BTF controls, machine-operation comparisons, deltas, failures and WK handoff:
[1](p-locked-bits-kop-20261009.tar.gz.001.csv),
[2](p-locked-bits-kop-20261009.tar.gz.002.csv),
[3](p-locked-bits-kop-20261009.tar.gz.003.csv),
[4](p-locked-bits-kop-20261009.tar.gz.004.csv),
[5](p-locked-bits-kop-20261009.tar.gz.005.csv).

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind existing bit64 recipes and actual-image descriptor ABI where source alignment is unknown; preserve signed register offsets, immediate wrapping and CF | No WK admission delta established here. 169 fewer BTS/BTR assembly sites; 50 functions leave assembly, none enter | 59 host controls and 19 real-BTF ABI checks; baseline fails; [saved KVM differential](p-locked-bits-kop-kvm-20261009.tar.gz.md) |

Core functions leaving assembly: `__do_fault`, `cpupri_set`,
`dequeue_pushable_dl_task`, `enqueue_pushable_dl_task`, `trace_pid_list_set`.
The opcode comparisons are BTR64mi8 52→41, BTR64mr 111→76,
BTS64mi8 150→98 and BTS64mr 227→156. Assembly departure is not stock admission.

Preserved failures: the initial probe records zero assembly departures and
family codegen failure. The baseline control leaves `lock; btsq` in IR;
baseline lift succeeds but codegen exits 1. Candidate host controls pass;
BTF bindings match actual image descriptors and ignore a stale ID.
`wk-handoff.json` identifies historical `wk-20261009T121314Z`: its active plugin
predates this rule and fails the bit64 control, requiring the next watch build.
That handoff is not a measured WK gain.

Canonical IR/BTF/image identities are referenced by the saved commands and
`unchanged-images.json`; no canonical bytes were copied. This is a saved host
diagnostic comparison, not a fresh compiler/KVM run or whole-kernel boot claim.
The extracts retain selected observations and artifact/ELF diagnostics, not
objects or full logs. Repeated identical diagnostics retain occurrence counts
and source coordinates, not repetition order. Reader revision 9 supersedes the
earlier bounded extraction in Git history; log occurrences are not independent
experiments.

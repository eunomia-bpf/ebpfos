# proto-bpf-loop-four-eleventh-group-20261010

Recorded from `results/proto-bpf-loop-four-eleventh-group-20261010`. Storage, age and raw availability are in the [inventory](INDEX.md).

This complete stock KVM fixture compares static and global noinline record dispatch at adjacent visit bounds 43 and 44. It retains four visits per group, remainder last, a command pointer, masked scalar record index, the same recurrence bodies and `-fno-strict-overflow`. Clang/LLVM 18.1.3 emits BPF v3; stock Linux 7.1.8 #10 supplies unchanged verification and JIT. The preceding bound-40 control is cited separately and was not rerun here.

The [admission CSV](proto-bpf-loop-four-eleventh-group-20261010.admission.csv) shows both linkages admitted at 43, then global admitted and static rejected at the work limit at 44. The failed static log retains a finite eleven-group range before stopping during sum accumulation. Its peak state count is lower than the admitted static control, so that counter alone does not explain exhaustion. The failed count is stopped work, not complete verification cost; no translated/JIT result exists for that rejected entry. Unlinked entry/dispatcher sizes and caller frame remain fixed, and entry call relocation names retain the linkage difference.

All admitted BPF variants and separately compiled native variants agree with the independent oracle on the saved inputs, command patterns and final sum/observation fields; input, length and command preservation checks pass. The rejected static BPF variant never executes. Above-bound guards are present but their returns were not executed. No timing was requested. Current assessment: this brackets a boundary for the named bounded fixture and compiler/verifier combination, not a Linux source limit, generic lowering, WK gain or proof of every intermediate effect. The [published boundary lesson](../../lessons/px2-static-dispatch-hits-work-limit-at-eleventh-group.md) keeps this scope explicit.

Published related evidence: [README.md](../../../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/README.md).

Published related evidence: [execution.csv](../../../experiments/proto/archive/loops/bpf-loop-four-eleventh-group/execution.csv).

Earlier observation extracts: [proto-bpf-loop-four-eleventh-group-20261010.001.csv](proto-bpf-loop-four-eleventh-group-20261010.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

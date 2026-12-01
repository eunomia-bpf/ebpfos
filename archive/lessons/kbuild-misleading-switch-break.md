# A switch break on an else line stopped the native build

An unconditional switch `break` placed at an `else` indentation can stop a
native prototype build under Kbuild's warning policy. Such a build failure
supplies no instruction, verifier or guest result.

## What happened

On 2026-10-10,
[commit e4bbb316](https://github.com/eunomia-bpf/ebpfos/commit/e4bbb316225595122cc17c54c275a853dc55199b)
published both attempts and their separate outcomes.

The first [double-shift prototype](../../experiments/proto/archive/native-abi/double-shift-count-domain/analysis.md)
failed before guest execution because each multiline if/else ended with
`else DOUBLE(...); break;` at the else indentation. The switch break was
unconditional, but its layout suggested that the else guarded it.

GCC/Kbuild rejected all three operand-width cases with
`-Werror=misleading-indentation`, then make returned 2. Raw
`results/px3-double-shift-count-domain-20261010-01/` retains the exact
source in `initial-probe.c.gz`, complete build log, commands and frozen
build-source archive. The [combined CSV](../../experiments/proto/archive/native-abi/double-shift-count-domain/measurements.csv)
preserves three build-error rows and the original CalledProcessError.
No kernel module, guest console or execution result came from that attempt.

## Root cause

The layout concealed the actual unconditional switch control transfer from a
reader. GCC rejected that misleading layout rather than the arithmetic
instructions under test; the linked diagnostics name all three cases.

## Options and trade-offs

Moving the break to its own switch-indented line takes little effort and keeps
the actual C control flow and assembly unchanged. Adding braces can also make
scope explicit, but needs a check that the break stays unconditional. Disabling
the warning saves editing while retaining the confusing layout and weakening
the build's diagnostic value. No option establishes BPF acceptance or a runtime
performance change. Clear source layout fits the native-oracle role in
[design](../../docs/design.md); only the successful guest can supply execution evidence.

## Decision and rule location

Separating the break onto its own switch-indented line repaired the layout.
The arithmetic metadata was also completed for zero-count expected carry;
the assembly instructions under test did not change. The corrected source
builds without warnings and executes in real KVM in
`results/px3-double-shift-count-domain-20261010-02/`: 720 calls / 360 timers,
624 defined result/flag comparisons and 96 explicitly undefined observations,
with all source/context checks passing. Both attempts are analyzed by the
same README and adjacent 728-row CSV; compressed raw is retained.

This is a prototype build fact, not an instruction failure or BPF rejection.
Use layout that exposes the actual switch control flow before interpreting
a build result as execution evidence. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest
failure/evidence reporting; no new repository rule or product change is needed.

## Notice it early

Read the first compiler diagnostic and distinguish build return 2 from a guest
workload verdict. Retain the first source/logs and identify all edits before
crediting a subsequent run, including the independent expected-carry metadata
repair in this case.

## Related lessons

The [pipe-splice prototype](../../experiments/proto/archive/process-versions/splice-operations-transfer/README.md)
also hit this warning in its native C++ client on 2026-10-10. Its first build
put two independent conditionals on one line:
`if (transfer!=0) bind(0); if (method==1) bind(1);`.
G++ 13.3 reported one `-Werror=misleading-indentation` error at line 49 and
returned 1 before any KVM execution. Separating the second conditional onto
its own line preserved both actions and kept the warning policy unchanged.
The [analysis and adjacent CSV](../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md)
cover `results/px1-splice-operations-transfer-20261010a/`, including compressed
failed source/build log, separately from the 72 passing guest cases in run b.
The same layout diagnostic applies outside Kbuild; neither occurrence is a
runtime or verifier failure.

The October 12 [child-initialization prototype](../experiments/proto/archive/loops/continuation-child-initialization/analysis.md)
repeats the host C++ diagnostic. Attempt 01 places the object close after two
unbraced nested loops; Clang 18 rejects the misleading indentation before any
guest runs. Explicit braces and an explicit return in the inherited unused
helper-main repair host warnings. Attempt 02 then executes 496 native/BPF
comparisons and 20,428 entry checks with zero errors. Both raw attempts and
CSV verdicts remain separate; no warning policy is weakened.

The [allocator region bound prototype/CSVs](../experiments/proto/archive/loops/percpu-region-source-bound/analysis.md)
repeats that host warning: `results/proto-percpu-region-source-bound-20261012-01/`
compiles the selected LLVM/BPF objects, but an unbraced nested controller loop
followed by object close stops Clang before any guest. Explicit outer braces
and a separate close repair only controller layout. Run `-02/` completes 528
native requests and 1,488 compiled comparisons with zero errors; the earlier
build remains a build failure, not a verifier rejection or executed control.

The October 13 [concurrent allocator-claim test/CSVs](../archive/experiments/rt-component-runtime/racing-claims-analysis.md)
repeats the host C++ warning. Run `rt-racing-claims-20261013-01` leaves a
conditional compilation branch's `else` above an assignment and unconditional
check on one line. Clang rejects the misleading indentation before any guest.
Separate explicit conditions and an unconditional check repair the controller;
run `-02` then executes both KVM guests with eight single-winner claim pairs and
168 inputs/336 original calls. Warning policy remains unchanged, and the first
attempt remains a build failure rather than an execution or verifier result.

[Double-shift defined counts](double-shift-width-and-defined-count.md) records
the successful native experiment;
[analysis failure versus a collected run](analysis-failure-versus-collected-run.md)
records another separation of tool failure from guest evidence.

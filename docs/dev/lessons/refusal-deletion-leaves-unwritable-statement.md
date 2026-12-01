# Deleting a refusal body can leave no statement to compile

A check removal that takes the whole body of a `for`, `if` or `while` leaves a
control header whose next token is a closing brace, and a terminating `#endif`
typed `##endif` never closes its guard. Both stop Clang before the verifier or
JIT sees anything: `error: expected statement` at the closing brace, or
`error: unterminated conditional directive`. Neither is a verifier rejection, a
JIT refusal, a resource pause or a failed KVM verdict, and neither shows up in a
rung whose configuration does not compile that translation unit.

Three occurrences share this mechanism in the refusal-deletion campaign:
`kernel/bpf/verifier.c` (kernel `ff8a800de`, [analysis](../../../archive/experiments/aot/a3d/repro/native-verifier-loop/analysis.md)),
`kernel/ebpfos/function_entries.c` (kernel `3ed558e8e`,
[analysis](../../../archive/experiments/aot/a3d/repro/native-entry-loops/analysis.md)), and
`kernel/ebpfos/koperation.c`, where `fab85d877` left `##endif` inside
`#ifndef CONFIG_X86` (kernel `102ae46c6`,
[analysis](../../../archive/experiments/aot/a3d/repro/native-current-task-guard/analysis.md)).
The first two reached a native build; the third stayed hidden because the rung1
configuration leaves `CONFIG_EBPFOS_KOPERATION` off, and it fails at the first
KOperations object under every configuration in `configs/ebpfos.config`,
`experiments/aot/section/kernel.config` and
`archive/experiments/measure/ladder/06-full.config`.

Focused compiler or parser diagnostics can expose a syntax failure in the
changed source without requiring a whole-image build. A skipped Kbuild target
is not a compile. Forcing every
config symbol on at once to compile everything manufactures false redefinition
errors (`ebpfos_ptview_text_poke`, `ebpfos_prog_native_result2`), because a
declaration may be gated in a header; gate one object at a time.


The native-boundary KVM replay in job 299 finds another side effect lost
with a refusal: task_view_slot formerly marked the selected syscall through
test_and_set_bit. Removing that conditional also removed the mark. The
prepared view contained its replacement address, but ebpfos_rule_task_copy
iterated an empty selected bitmap, so successful publication still executed
the native syscall. Restore the __set_bit write on each matched syscall;
do not restore the uniqueness refusal. The function check keeps its actual
syscall result and rollback comparisons. Evidence:
results/function-ftrace-empty-core/kvm-physical-incoming.

The November20 removal sweep also exposed a configuration trap: forcing
ftrace.o while FUNCTION_TRACER is disabled produces missing ftrace_ops and
ftrace_stub declarations (job1050), regardless of the deleted policy body.
Keep that failure separate from a source regression. With configuration/image
updates excluded, the existing KOPS control uses the retained Kbuild arguments
for syntax-only compilation, enabling the inspected branch and its standard
fentry/task-RCU dependencies. PLT entry/view parsing passed in1055 and dynamic
ftrace parsing passed in1056; configured objects passed in1051. These establish
syntax and configured-object scope, not an enabled-feature link or guest run.
Raw paths and the setup failures are in experiments/unapproved-checks/results.csv.

The November20 source review found another lost assignment in the starting
7538567c23 kernel. The November4 deletion788f38b038 removed the optional
trusted stack-size copy together with its refusal branch; a non-native-frame
subprogram then received an unassigned depth, or the previous frame's depth.
0c8dd75b9 consumes a successful optional copy and otherwise retains that
subprogram's existing depth, with native frame metadata taking precedence.
No metadata failure or size is turned into a new load gate. The actual C
assignment region is exercised by the existing export host-test node; a guest
claim still needs the matching produced kernel.


Recorded 2026-11-20T06:48:39Z: the same campaign produced a Python statement-boundary failure
in 88d1928b95: removing a readback refusal joined a set update to the next
assignment. Host job1732 stops at SyntaxError before any guest or compiler
measurement;783f242a02 restores the newline and1733 passes. A literal shell
fixture in66a3c2ec03 also failed host Python parsing before job submission;
eb735e8326 quotes it as a multiline literal and1736 passes. These diagnostics
are source syntax failures, not verifier outcomes.

The same sweep's1077 stopped before its host fixture because60387e3a4 assumed
the older separate bpf_reg_state.off field. The current kernel represents the
complete pointer offset in var_off and its bounds. A host shim can accidentally
invent a field the actual kernel no longer has, so compiling only that shim
would miss the mistake. d4cb19e55 uses the current representation;1078 passes
the verifier object and actual C clobber/result-transfer controls in the
existing host node. This is source/fixture repair, not a guest verdict.

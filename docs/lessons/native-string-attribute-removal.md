# Forceattrs retained the native entry string attribute

A direct selected-source codegen diagnostic for `intel_pmu_event_map` aborted
with LLVM 18's `Not supported instr: <MCInst 26>`. The source still carried
`"fentry-call"="true"`; even `forceattrs` with
`-force-remove-attribute=intel_pmu_event_map:fentry-call` left that string
attribute in the IR. Its assembly retained the `FEntry call` marker.

The existing C++ scalar driver explicitly removes native entry instrumentation
attributes. Using that normal diagnostic prefix emitted both the Intel and
Zhaoxin functions in both compiler arms. Inference: the direct diagnostic's
native instrumentation residue caused its emission failure. It was not a
stock-verifier result, and no product attribute rule was added.

Evidence: [raw archive](../../results/v-finite-loads-20261010.tar.gz),
`native-attribute-diagnostic.txt` (transcribed failure and retained attribute),
`selected-switch.s`, and `selected-commands.json` / selected objects. See
[assembly backend residue](assembly-backend-residue.md).

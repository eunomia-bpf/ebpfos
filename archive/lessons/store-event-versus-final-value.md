# Equal final memory values hid a missing source store

A final-value oracle can miss a required memory effect when the source writes the value already present. For a volatile conditional store, whether the write occurred is an observable part of the protocol, even when the final destination word is unchanged.

## What happened

On 2026-10-10 [081fd009](https://github.com/eunomia-bpf/ebpfos/commit/081fd009) recorded the [fault-dependent store control](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md). One deliberately wrong compiled control guessed failure when the recovered value equaled the destination's initial word. For 128 valid reads it skipped the required volatile store while leaving the correct final word. Paired native/compiled store counters exposed these missing effects; both exclude initialization. The [CSV](../../experiments/proto/archive/native-abi/fault-conditional-store/measurements.csv) and `results/px3-fault-conditional-store-20261010-01/` retain counters, values, admitted instructions and JIT disassembly from dirty Linux #63/Clang 18.1.3 in real four-vCPU KVM.

All five controls admitted and completed 3,840 compiled calls. The negative controls were deliberately wrong fixtures, not a product miscompilation, and the actual diagnostic checked counts as well as final words. No previously published product result is declared invalid by this example.

## Root cause

Equality of the destination before and after says nothing about the number of stores executed between those observations. The source predicate was successful exception-load status; replacing it with a comparison against existing data erased both the predicate and 128 required effects. The retained counter/data pairs demonstrate the oracle gap directly.

## Options and trade-offs

Final-word comparison is cheap and useful for data, but incomplete for this volatile-store protocol. Counting the conditional effect alongside its result adds diagnostic instructions and makes the missed stores visible; it is not a proposed product counter or performance measurement. Inspecting emitted stores confirms code presence but cannot alone show which dynamic path ran. Preserving the native fault predicate requires the instruction/continuation contract rather than data guessing. These choices support [Design P4 and Measurement](../../docs/design.md), keep stock rules unchanged and require different controls before claims about devices or concurrent observers.

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md) retains store multiplicity and final values as separate observations. [Design P4](../../docs/design.md) owns source effects; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns executed scope. No product instrumentation or compiler rule was added.

## Notice it early

Include a valid input equal to the destination's initial value, and distinguish initialization from the source effect being measured. Check whether the expected source operation requires observing an event, status or ordering beyond final data. The cited negative control demonstrates that final equality alone is insufficient here.

## Related lessons

[Fault status controls stores](fault-status-store-effects.md), [source caller observations](source-caller-observations.md), [phase-aware oracles](protocol-oracle-phase-state.md), [field authority and value type](px2-field-authority-value-type.md).

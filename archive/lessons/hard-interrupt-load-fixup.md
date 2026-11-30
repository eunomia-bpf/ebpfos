# Recoverable kernel loads returned through hard-interrupt entry state

Inherited hard-interrupt protection does not establish that a memory address is valid or that compiled recovery matches its native source. Fault continuation and entry state must be observed together, separately from any operation that sleeps to resolve a missing mapping.

## What happened

On 2026-10-10 [a87ae26c](https://github.com/eunomia-bpf/ebpfos/commit/a87ae26c) recorded the following control using dirty Linux `7.1.8-00269-gb809cfaaf37b` #63 and Clang 18.1.3/BPF v3. The [committed CSV](../../experiments/proto/archive/native-abi/hard-interrupt-faults/measurements.csv) retains both the excluded admission failure and final context/value/count observations.

The [hard-interrupt fault prototype](../../experiments/proto/archive/native-abi/hard-interrupt-faults/analysis.md)
executed two stock raw tracepoint readers from 768 real hard hrtimer
callbacks in KVM. They delivered all 1,536 compiled interrupt calls,
including 768 reads of a confirmed unmapped guard or a crossing word.
Native exception-table MOV controls recovered 384 interrupt faults.
Native load and complete compiled-entry boundaries preserved IRQ state,
preemption count and explicit RCU depth at inherited levels 0/1/2. Volatile
compiled RCU observations also matched before/after each read at wrapper
levels 1/2/3. Task controls exercised the same programs and addresses.

## Root cause

An IRQ-disabled context still needs the source load's exact fault contract.
The tested native fixup retained its initialized value and flag 1; the typed
compiled read returned zero, and the nofault helper returned zero/`-EFAULT`.
The missing mapping stayed missing. This recovery uses the exception path
and supplies no authority to access a live object or to sleep and populate
a page. Design P4/P7 in [design.md](../../docs/design.md) keeps instruction recovery
and entry context obligations together.

## Options and trade-offs

The source's recoverable instruction can retain a sentinel and fault flag, while the measured typed read and nofault helper expose different value/status contracts. Keeping the exact source continuation preserves Linux behavior but requires machine and context lowering effort. Substituting one of these reads merely because it admits changes any source observation of that sentinel/status. Resolving the missing mapping by sleeping would require a different execution context and was not exercised here. Comparing boundary state adds diagnostic work without establishing every transient state. [Design P1/P3/P4/P7](../../docs/design.md) retains stock verification and typed entry contexts; complete component sizes include instrumentation and supply no isolated-load performance result.

## Decision and rule location

[The prototype](../../experiments/proto/archive/native-abi/hard-interrupt-faults/analysis.md) records the three contracts and inherited states. [Design P4/P7](../../docs/design.md) owns faithful recovery and context obligations, and the [user-copy idiom](../history/idioms/user-copies.md) owns source exception distinctions. No product instruction, verifier or context rule changed.

## Notice it early

Arm an actual hard timer only after admission succeeds. Compare task and interrupt calls at each inherited RCU depth, checking native load and complete compiled-entry boundaries separately. Keep unmapped and crossing cases, exact status values and the initial rejection; a mapped read or IRQ-disabled sample alone cannot test recovery.

## Related lessons

[Checked index copies](truncated-index-check-copy.md), [source fault contracts](fault-semantics.md), [raw entry RCU depth](raw-tracepoint-rcu-entry-depth.md), [inherited protection](inherited-protection-and-local-unlock.md), [signed-load modes](signed-probe-dump-modes.md).

This is a bounded observation of native and compiled recovery at kernel
addresses, not a universal context proof. The samples check restored
boundaries; they do not measure every transient flag inside the handler,
NMI, sleeping page faults, concurrent reclamation or isolated load cost.
No product compiler, verifier, JIT or kernel change resulted.

Raw: `results/px3-hard-interrupt-faults-20261010-02/`; the committed CSV
is next to the prototype README. The excluded initial admission failure is
recorded in [the carried-index lesson](truncated-index-check-copy.md).

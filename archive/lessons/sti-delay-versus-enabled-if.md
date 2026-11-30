# STI's following instruction is part of its interrupt effect

The IF bit alone does not describe when a pending maskable interrupt may
enter. Compiling the instruction that enables IF can change entry placement
if generated instructions consume its protected following instruction.

## What happened

On 2026-10-10, [6203ece5](https://github.com/eunomia-bpf/ebpfos/commit/6203ece5fe61e56b58768968f4cecb182d2e1cc7) published both native runs, their instruction disassemblies and the corrected worker binding.

The [native STI control](../../experiments/proto/archive/native-abi/sti-interrupt-delay/analysis.md)
ran twice in a four-vCPU KVM guest, with a real local timer request pending
before each assembly window. Each run completed 256 cases / 256 hard timers,
64 per mode. `STI; CLI` admitted none during that pulse; all 64 callbacks ran
in the separate join window. `STI; store; CLI` admitted all callbacks after
the store. `POPFQ; store; CLI` and `STI; STI; store; CLI` each admitted all
callbacks before the store. No timeout or context error occurred; guests
exited zero. All saved frames had IF=1 while callback live IF was zero.

Raw `results/px3-sti-interrupt-delay-20261010-01/` and
`results/px3-sti-interrupt-delay-20261010-02/` retain both modules and exact
instruction disassemblies, plus the initial source. The neighboring
[520-row CSV](../../experiments/proto/archive/native-abi/sti-interrupt-delay/measurements.csv)
retains all cases and both summaries. Initial worker migration and the
corrected CPU-1 binding are analyzed in the README and the
[affinity lesson](kthread-startup-overwrites-generic-affinity.md).

## Root cause

The [Intel STI reference, page 647](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=647)
places maskable-interrupt recognition after the next instruction when STI
changes IF from zero. That instruction can be CLI, which closes the window
before recognition. An STI with IF already set does not guarantee a fresh
delay. The observations agree with that distinction; they establish the
actual callback order for these windows, without tracing each entry instruction.

## Options and trade-offs

Preserving only IF is inexpensive but loses the protected instruction's
relationship to a following source effect. Preserving allowed interrupt
placement requires reasoning about the emitted instruction sequence, including
proof/ABI glue and expanded ordinary operations. The measured native sequence
supplies a differential target, not a tested compiler solution or a proposal
for a different verifier. Isolated instruction/compiled-entry costs remain
unmeasured: total waits include an intentional 1 ms preparation delay.

A faithful compiler route must account for source adjacency when ordinary operations expand or proof/ABI glue appears, at additional instruction-sequence analysis effort. An IF-only abstraction cannot retain that observed interleaving requirement. No such compiled route was tested here, and stock admission remains a separate obligation under [Design P1/P4/P7](../../docs/design.md).

## Decision and rule location

[Design P1/P4/P7 and KOperations](../../docs/design.md) own faithful instruction and
entry-context semantics. This prototype records an additional concrete
preservation obligation; it adds no admission contract, kernel extension,
JIT, runtime test or new rule.

## Notice it early

Start with IF clear and inspect a real pending timer bit before each pulse.
Keep the delayed join separate from the first pulse. Record both the marker
seen by the callback and the later worker snapshot; their disagreement is
expected when entry precedes the store. Inspect emitted adjacency, rather
than infer it from source assembly spelling. These bounded observations do
not establish immediate dispatch for all pending interrupts, NMI/fault
inhibition or correctness of a compiled replacement.

## Related lessons

[Pending timer at handoff](inherited-interrupt-handoff.md),
[saved direction flag](interrupt-direction-flag-versus-saved-frame.md),
[worker startup affinity](kthread-startup-overwrites-generic-affinity.md).

The [IRQ KOperation step/CSV](../../experiments/p-asm-files/irq-koperations-20261012.md)
initially put a MOV-zero return after its conditional STI. That bookkeeping
would consume the shadow before the following compiled instruction. Source
review caught it before the differential guest: the final void-ABI recipe
ends with STI and needs no scalar return assignment. Raw retains the initial
17-byte and final 12-byte headers. The IF/data family is not a pending-timer
interleaving proof, and fused STI/following-instruction forms remain excluded.

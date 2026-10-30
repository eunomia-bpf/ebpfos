# Generic inline assembly transport

## Question

Can LLVM carry a remaining x86 inline asm statement through the BPF backend as
one native sequence, keeping its operands, clobbers, goto destinations and every
section and relocation produced by the assembler?

## Setup

The producer is the modified upstream LLVM 18.1.3 BPF target, linked with the
installed upstream LLVM x86 MC assembler. It uses the existing native ABI and
LLVM's register allocator. The default patch build now includes the native
sequence rule. There is no instruction-pattern selector or function allowlist.
The [wire format](../../../runtime/link/native-sequence.md) and ELF fixture were
published first in `3c891add44`.

The shared [C fixture](../../../runtime/tests/fixtures/inlineasm_cases.h) is
compiled both as a native kernel module and as LLVM IR for the BPF producer.
The test adapter preserves every body, removes x86 tuning attributes and sets
the fixture's BPF scalar layout and program sections. It does not lower or
replace assembly statements. The existing ELF stack-size reader supplies the
actual compiler frame sizes to the trusted loader.

The KVM guest reports Linux `7.1.8+ #3 SMP PREEMPT`, built October 30 at 01:25:40
UTC. It is ASMJIT's modified kernel image, with its copied configuration; this
report does not claim a clean source snapshot. The guest uses the host CPU,
separate native and compiled input objects, and the standard BPF JIT. The
positive load explicitly requests `BPF_F_TRUSTED_KERNEL`; its log states that
the safety proof is skipped. The negative load uses the ordinary verifier.
[config.json](config.json) records the input locations and commands.

## Change

After BPF register allocation, LLVM substitutes the fixed x86 register mapping
and assembles the statement using x86 MC. One BPF pseudo-instruction references
its complete x86 ELF object in `.bpf.native`. Register masks and bindings include
mapped clobbers, while scratch-register operands use ordinary carrier moves.
Goto destinations retain their final BPF slot deltas. Flag and scratch outputs
are captured before every exit, including taken goto edges and the JIT's scratch
restore. ELF sections and relocations are carried without a section-kind list.

The source driver distinguishes remaining x86 assembly from earlier BPF assembly.
It retains existing KOperation and protected-call descriptions and tags narrow
BPF result masks, including masks already inserted by ELF preparation. Empty
compiler barriers remain ordinary barriers; architectural-register reads retain
their bindings. The same native selection runs with optimization disabled.

## Focused results

| Check | Verdict | Evidence |
| --- | --- | --- |
| ELF encoding, bindings, masks, relocations and BPF goto deltas | Pass | `results/inlineasm/unit-current.log` |
| Equivalent expressions for a fixed scratch input | Pass | Same unit log |
| Shared native/BPF C comparisons in KVM | Pass | `results/inlineasm/codegen-kvm-record-only/run/` |
| Complete fixed register map and hidden callee-saved clobbers | Pass | Same guest output |
| Scratch and flag outputs on both goto paths | Pass | Same guest output |
| Next-word memory operand and atomic memory updates | Pass | Same guest output |
| IRQ state, CPUID and MSR operands | Pass | Same guest output |
| Dynamic jump labels, alternatives and exception recovery | Pass | Same guest output |
| Data-only record, shared NOBITS data and auxiliary executable section | Pass | Same guest output |
| Ordinary load rejects native bytes; trusted load runs JIT code | Pass | Same guest output |
| Clean program and module retirement | Pass | Guest unload result |
| Repository-wide `make test` | Pending | Earlier run stopped without a final result; `results/inlineasm/make-test-publication.log` is running. No complete pass claimed |

The [CSV](results.csv) contains individual guest observations. Raw output stays
under `results/inlineasm/`. Earlier compiler diagnostics exposed escaped-OR,
fixed-input, memory-offset and taken-edge output bugs; those failed inputs and
logs remain there. They are diagnostics, not kernel coverage measurements.

## Limits

These are bounded synthetic execution checks. Return values stay within the
BPF raw-tracepoint runner's return width; memory and callee-saved register checks
also compare their full values. They do not establish equivalence for arbitrary
assembly, concurrent memory ordering or an entire Linux function closure.

The backend still diagnoses unsupported operand classes, multi-register operands
and coordinated constraint alternatives. Big-endian BPF cannot use this x86
format. The JIT can also reject a frame or relocation form it cannot emit. Those
are compiler/JIT decisions; they must retain the affected function as a whole
native function, rather than inserting a helper at each site. The mechanism
adds no call-path check, interpreter or separate code cache.

## Conclusion

The generic producer and the shared-C unit/KVM route are implemented. The tested
programs run as trusted BPF, not verified BPF. ASMJIT owns the runtime and AOT
consumer, and MEASURE alone reports coverage and whole-image acceptance.

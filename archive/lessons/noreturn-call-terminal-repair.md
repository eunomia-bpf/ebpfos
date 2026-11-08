# Adding a return after a valid no-return call created unreachable instructions

A private BPF function can legitimately terminate with a call registered as no-return. Treating that terminal as a missing exit and adding a return changes the source control flow and can introduce stock-verifier unreachable-instruction failures.

## What happened

The 2026-10-05 [f1c022ab step-scope record](https://github.com/eunomia-bpf/ebpfos/blob/f1c022ab/experiments/v-verifier/BTF-STEP-SCOPES.md) retains a rejected generic LLVM unreachable-to-return trial. It rebuilt 39 of 82 affected newer roots; the other 43 retained compiler failures. The stock KVM census stayed 747 emitted/19 admitted but acquired twenty new `unreachable insn` failures. Inspection of the actual runtime ELF's BTF-ID set found the terminal kfunc registered with `KF_NORETURN` (131072). The trial was fully reverted; no ABI-pass change shipped. Raw: `results/v-btf-intrinsic-params-20261005.tar.gz`, including `terminal-*` transcripts, rejected patch and actual ELF/BTF diagnostics.

The later [native-result record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/KOPERATION-RESULT-TYPES.md) corrected a separate audit lookup that read pre-sort BTF-ID label positions rather than actual ID/flag pairs. That [coordinate error](instruction-coordinate-domains.md) changed no admission or execution count. It reinforces the need to inspect the real no-return registration; it is not evidence that the failed source-return rewrite was necessary.

The [October 15 recurrence and CSVs](../archive/experiments/u-imports/unreachable-exits-20261015/analysis.md)
finds the complementary case: two source-no-return Linux exits have ordinary
native registration flags 64. Their actual pre-body rejection is `last insn
is not an exit or jmp`, followed by zero processed instructions. An initial
broader candidate was withheld after consulting this lesson. The final late
IR rule protects actual or unresolved terminals and their callers. Reading
the sorted ELF ID/flag pairs confirms both flags 64 and the existing terminal
flag 131072. The protected rule produces byte-identical objects to the two
scoped KVM candidates: one new admission, one later nullable-pointer failure,
no losses. Twenty-five compiler controls include true terminals and missing
registrations. The old blanket trial remains rejected; this result supplies
no permission to append a successor to a valid verifier terminal.

## Root cause

The step-scope report identifies valid no-return registration and unreachable instructions introduced by the attempted return. Inference: an audit expectation of a syntactic exit was substituted for the actual call's control-flow semantics.

## Options and trade-offs

Appending a return is small but creates an impossible successor and changes the source description. Recognizing the actual registered terminal retains source behavior and the stock verifier's control-flow checks. An unsupported terminal must remain a real compiler/load failure; bytecode rewriting or relaxing reachability is excluded. Today's [Design KOperations and Compilation](../../docs/design.md) still require exact effects and source control flow, though this native runtime is retired. Neither the failed repair nor its reversal supplies a performance gain.

## Decision and rule location

The source-return trial was removed; valid no-return calls stayed terminal. [AGENTS.md Safety invariant](../../AGENTS.md) prohibits hiding bytecode structure, and [Design Verification](../../docs/design.md) retains stock semantics. The observed wrong turn was resolved; complete trap/fault compilation remains **open**.

The current restricted compiler rule lives in
[source-unreachable exits](../history/idioms/unreachable-exits.md). It distinguishes
undefined source continuation from real verifier termination; the two must
not share an unconditional return rewrite.

## Notice it early

Inspect the real callee registration and CFG before treating a terminal call as malformed. Check changed objects for newly unreachable successors, and distinguish published entry exits from private function terminals.

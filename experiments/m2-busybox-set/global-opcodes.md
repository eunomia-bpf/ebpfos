# Whole-kernel unknown-opcode audit (2026-10-02)

The corrected same-image global census has 50,585 functions, 10,334 BPF
objects and 3,181 stock-verifier admissions. Its 924 first failures labeled
`verifier_unknown_opcode` all come from vmlinux. Streaming the retained
four-vCPU KVM guest logs matched every one of those 924 coverage rows to a
verifier diagnostic. Every diagnostic is `unknown opcode 8d`; the seven
module units have no rows of this kind. The later 49-function empty-asm
correction adds no unknown-opcode row.

Opcode `0x8d` is BPF indirect `callx`: `llvm-objdump -d` of the saved
`191__unit__closure.o` and `976__unit__closure.o` objects both prints a
`callx` instruction with byte `8d`. The original row records 721 selected
functions with one or more indirect call sites and 203 with zero. The latter
still contain `callx` in their compiled direct-call closure, as the
`snbep_uncore_pci_init_box` (ID 976) object demonstrates. Counting indirect
sites only in the selected function would therefore miss this frontier.

This is a structural first failure: the stock verifier rejects the emitted
opcode before instruction analysis (`processed 0 insns` in the sampled logs).
Removing it requires an explicit callable boundary or a typed kernel-side
service for the operation, preserving the callback's semantics and lifetime.
No verifier rule, budget or bytecode was changed by this audit. The 924 are
not an estimate of additional admissions after such a change; later checks
remain unknown.

Raw per-function mapping, including guest log line:
`results/m2-global-opcodes-20261002/unknown-opcodes.tsv`.
Original objects and guest logs:
`results/m2-whole-kernel-20261001/vmlinux/`; empty-asm correction:
`results/m2-global-empty-asm-20261002/`. Reproduce the mapping with
`python3 tools/componentizer/whole_kernel/audit_unknown_opcodes.py --root results/m2-whole-kernel-20261001 --out results/m2-global-opcodes-20261002/unknown-opcodes.tsv`.
Arena compat provides isolation, not verification. These are synthetic-entry
load results, not live component execution.

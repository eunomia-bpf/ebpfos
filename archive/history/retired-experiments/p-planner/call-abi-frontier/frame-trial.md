# Direct-call frame ABI trial (2026-10-02)

An optional LLVM pass packs scalar/pointer arguments of an internal function
into an explicit caller stack frame when every use is a direct call and the
function takes more than five arguments. It changes the callee to take one
frame pointer, loads its original arguments at entry, and rewrites each call
to store the arguments into the frame. It skips address-taken functions,
indirect calls, external functions, varargs, selected ABI-changing parameter
attributes, and aggregate parameters. The frame and loads remain visible to
the stock verifier; no bytecode or verifier behavior is changed.

A fixture's seven-argument direct call fails BPF codegen before the pass,
then emits BPF ELF after it. Both original and packed IR return the expected
value and update the pointed-to value in `lli`; an address-taken variant is
left unchanged. This is a bounded semantic and codegen test, not guest
execution.

Applied to all 26 saved round-16 call-ABI failures, the pass verified every
IR unit and rewrote all 16 direct over-limit calls in 11 components. Four
`task_mmu` components no longer have a `too many arguments` error, but they
still fail codegen on other x86 asm or `memset` errors. The other 22 retain
the indirect call ABI stop. **Zero new BPF ELFs** resulted, so the pass stays
optional. Raw per-component IR, pass logs, codegen logs and counts are under
`results/p-call-abi-pack-20261002/trial/`. The fixed 139-candidate baseline
remains 35 BPF ELF, 0 verifier passes and 0 takeovers; no KVM run was made.

# Unsigned source arithmetic facts

Question: can the existing source scalar flow retain known saved-IRQ bits through defined unsigned addition/subtraction, without assuming signed overflow behavior or removing uncertain carry paths?

The baseline `unsigned_add_restore` snapshots flags, disables interrupts, adds a multiple of the IF-bit period to its copied integer, and restores according to IF. The existing producer already retains the actual read/update, Clang computation type and destination conversion. The summary instead treats every arithmetic result as unknown, so the unchanged C checker rejects `return obligations differ`. `before.log` reproduces that first positive failure; the assertion stops there, not at every later negative.

The existing `scalarBits` transfer in `derived_context_certificate.h` now calls LLVM `KnownBits::computeForAddSub` for binary addition/subtraction only when the expression type explicitly records unsigned signedness. Operands convert to that expression's actual precision before the transfer. The signed no-overflow flag is false, so unsigned wraparound remains defined modular arithmetic. The existing assignment path subsequently applies the destination conversion and captures the result at its original source point. A later unsigned destination does not supply an unsigned computation premise. Signed, missing-signedness and unsupported arithmetic remain unknown. No custom arithmetic interpreter, new operation, source rewrite or second pipeline was added.

The same transfer applies through ordinary expressions, compound assignment results, source helper arguments/returns and proved private scalar-memory helpers. The fixture covers high-bit constants and a nonconstant operand masked to leave low bits zero, `_BitInt(10)` wraparound, direct result use and private helper writes. Adding or subtracting IF itself changes the saved value as expected; the enabled assertion rejects the resulting off state. A possible low-bit carry retains incompatible return states. Narrow `_BitInt(9)` storage loses IF and cannot satisfy the enabled assertion. Signed addition and removed unsigned type facts do not acquire relations. Arithmetic on copied integers does not itself disable interrupts, save an IRQ token or grant resource ownership.

Setup: existing LLVM/Clang 18 source observer, existing effects production build command and extended `source_irq_flag_reads` fixture. The source producer, typed CFG, assignments, call binding, private-memory footprint and MC IRQ classification are unchanged. Ordinary and observed LLVM equality remains checked. All reusable source, facts, types, derived output, LLVM and guest checker inputs remain under `/workspaces/VERIFIER-inputs/build/f8-unsigned-arithmetic-inputs`. There is one workstream build directory and no superseded extra build directory to remove.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline valid unsigned addition | Expected return mismatch, 2.53 s | `before.log` |
| Final production effects build | Pass | `build-effects-final.log` |
| Source/context units, including missing unsigned fact | Pass, 26.67 s | `unit.log` |
| Real KVM saved-flag metadata checker | Pass, 13.02 s | `kvm.log`, `kvm/` |
| Existing Lean context/resource targets | Pass unchanged | `lean.log` |

Raw evidence is under `results/verifier-f8-unsigned-arithmetic`. `build-effects.log` is an earlier successful build before the explicit missing-signedness safeguard; final unit/KVM evidence uses `build-effects-final.log`. The new cases extend the existing source fixture and guest serializer; no guest module or execution pipeline was added. Existing source alias/member, borrowed-load, atomic, cleanup, IRQ, assignment and context controls remain checked by the focused units.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. The guest executes the unchanged C context metadata checker. It does not execute the toy source/Native/BPF arithmetic, physical flag reads or CLI/STI bodies. Missing unsigned type evidence is a host source-fact control, not execution of malformed source. No MC/lifter replay or new theorem is claimed; the unchanged Lean context/resource model does not prove the source/KnownBits correspondence.

Limits: faithful Clang type precision/conversions, reads and update points, source call/CFG completeness, private-memory proofs, Native effects, KnownBits transfer and source-to-code correspondence remain premises. Signed arithmetic, other operators, general scalar relations and precise cancellation after lost carries remain unsupported. This establishes no bounds, write authority, reference acquisition, saved-token ownership or full lifetime/F8 proof. Physical entry contexts, matched `program_context` parity and whole-image gain remain open; graph cost is unmeasured. No kernel/gitlink, verifier/JIT, runtime checker, tier, budget, gate, wrapper or executable call path changed. No full suite, census, readback, audit or coverage run was performed.

Conclusion: explicitly unsigned add/subtract now preserves only the bits established by LLVM's modular transfer; signed and uncertain outcomes retain conservative paths.

# Shared assembly predicates: REVIEW-015, REVIEW-026, REVIEW-028

## Question
Can AST discovery and IR lowering agree on the same compiler-only assembly shape facts instead of maintaining different pseudo-clobber and IRQ/RFLAGS gates?

## Setup
The existing REVIEW-007 barrier header now owns the pseudo-clobber predicate and the IRQ-transition and flags-snapshot shape predicates. All listed consumers use them: native input marking, hardware fences, per-CPU bit/local effects and current-offset recognition, source CFG discovery, shared MC lowering, stack templates, inline-operand decoding, string stores, native source readers, runtime constants, user-pointer clamping and x86 IR lowering. The current-offset consumer still separately preserves an actual memory barrier. AST/IR adapters extract representation facts; opcode recognition still belongs to the existing MC decoders. The IR adapter records the x86 source decoder's fixed 64-bit mode because its module has already been retargeted to BPF.

The existing IRQ driver also checks raw/braced pseudo-clobbers, architectural-register rejection and the shared shapes. Existing source, IRQ region and exclusion controls were run. Real KVM used the retained IMAGE kernel and 2 GiB: source-derived certificates ran through the runtime checker, and the rebuilt pass ran under actual opt-18 against the IRQ fixture. No test function was added.

## Results
| Check | Result |
| --- | --- |
| Existing IRQ region driver, including shared-predicate controls | Pass |
| Existing explicit KOperation binding controls | Pass |
| Focused source obligations | Pass |
| Source transition and flag-read certificate checks in KVM | Pass |
| Actual compiler pass in KVM | Pass |
| Per-CPU decoder controls and paired fence/clamp executables in KVM | Pass |

## Limits
The compiler control does not execute privileged CLI/STI instructions. The certificate controls establish the runtime metadata check, not a new kernel verifier proof. An early editing error matched a forward declaration and was corrected before validation; an initial adapter read the already-retargeted triple and was corrected to describe the actual decoder mode. Neither failed version was committed. No runtime instruction or coverage measurement was added.

## Conclusion
The host/source predicates are replaced by shared implementations, alongside the existing empty-template predicate. The remaining pseudo-clobber caller inside native-sequences.patch is handed to COMPILER with its register/backend work; see ../review-handoff/handoff.csv. REVIEW-015 is not claimed fully fixed until that caller is migrated.

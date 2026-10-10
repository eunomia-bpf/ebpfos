# A bounded stack index became a prohibited pointer OR

An initial [stack-barrier prototype](../../experiments/proto/stack-barrier-entry/README.md)
control used a volatile eight-byte stack array and `index = len & 7`, intending
to compare that index before and after atomic OR-by-zero. The no-atomic
baseline itself rejected in KVM: Clang 18.1.3 BPF v3 emitted `r2 = r10`,
`r2 += -8`, then `r2 |= r1`. The stock verifier reported
`R2 bitwise operator |= on pointer prohibited`. Raw diagnostics are in
`results/px3-stack-barrier-20261010-04/native/guest-logs.tar.gz` and compressed
BPF disassembly alongside it. This attempt stopped before measurement.

Inference: the backend's address optimization used the aligned stack base's
zero low bits to select OR instead of addition. Numerical equivalence did not
preserve the pointer operations the verifier permits. Moving this prototype's
target array to a global selected pointer addition; that no-atomic baseline
then admitted and exposed the separate
[stack-atomic range loss](stack-atomic-range-loss.md). Changing the target
storage was an experimental control, not a source-kernel fix.

Inspecting bytecode and establishing a passing baseline costs a small load
but prevents attribution to the wrong operation. A generic compiler treatment
would need to preserve address semantics and stock pointer provenance, under
[Design P2/P3/P4](../design.md); this prototype implements none. Its passing
global control does not claim that arbitrary stack-array indexing admits.

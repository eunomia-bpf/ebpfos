# Source read-modify-write duties and saved-flag values

Question: can source updates retain their input read and computed scalar
value, so bitwise compound operations preserve a saved IF-bit relation?

The baseline rejects a valid restore after masking saved flags with a
compound assignment. It also records a compound field update as a store
without its input read. The focused `before.log` reproduces both gaps.

Setup: [config.json](config.json) records the rebuilt existing Clang/LLVM 18
source and summary tools, retained Linux 7.1.8 KVM image and reusable inputs.
The existing source flags fixture includes compound bitwise operations,
helper calls, assignment results used by conditions, Boolean conversion,
integer precision and changed/narrowed negative controls. Field fixtures
cover compound arithmetic and increments/decrements as well. Native lock
effects and faithful source/code-generation correspondence remain premises.

The existing source CFG path now records the lvalue input read of compound
assignments and increments/decrements at the update point. Compound values
use Clang's computation LHS/result types and a final conversion to the actual
destination type. The existing KnownBits transfers supply supported bitwise
results. Unsupported arithmetic stays unknown. A distinct source update
result carries the converted value when a later expression observes it,
without rereading the modified variable or treating the raw RHS as the result.
Calls and source bodies remain unchanged.

The same read/store events reach memory-access and source field-user facts.
F7 still checks field values separately through its range mechanism. Computed
store/result metadata is excluded from that scalar-store projection; an
update used by a condition, return or other source expression retains its
original operator and operands. A focused projection control caught the
candidate pinning unused field result values; `protocol-first.log` retains
that failure before the final projection fix. The final controls distinguish
field-value evolution from changed source control.

| Focused check | Result |
| --- | --- |
| Baseline masked compound restore | Rejected; lost IF-bit relation reproduced |
| Baseline compound field update | Input read missing; gap reproduced |
| Neutral bitwise AND/OR/XOR updates | Accepted; original IRQ state restored |
| Update result used directly as a condition | Accepted with the converted result |
| Compound helper return and caller binding | Accepted |
| Boolean and `_BitInt` destination precision | Accepted with original IRQ state |
| Clearing saved IF then requiring enabled IRQs | Rejected |
| Toggling saved IF | Actual changed state retained; assertion checked in that state |
| Narrowing away IF before requiring enabled IRQs | Rejected |
| Compound arithmetic and increment/decrement field operations | Both load and store duties retained |
| Field values changed without changing source control | Same source protocol; separate F7 range check remains |
| Update masks used by source control changed | Different source protocols |
| Existing source/context, saved-value, alias, blocking and IRQ controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean context/resource targets | Check successfully |
| Generated contracts in real KVM | Pass |

[Results](results.csv) links final checks and raw paths. KVM executes the
unchanged C metadata checker on generated valid and rejected contracts.
It does not execute these source/BPF bodies or physical flags/IRQ operations.
Field read/write and protocol-projection checks are compiler diagnostics,
not execution or memory-admission claims.

Limits: source/MC/CFG, typed value/read/update transfers, Native effects and
code-generation correspondence remain premises. Existing Lean targets build
without a new end-to-end producer or transfer theorem. Arithmetic compound
results, increment values, memory-backed flags, unbound scalar entry relations,
reference lifetime and complete F8 remain open. Added read duties do not prove
atomicity, memory ranges, resource ownership or lifetime. No verifier, kernel,
runtime checker, tier or ordinary call path changes. Whole-image admission
and gain are unmeasured; MEASURE owns coverage and program-context parity.
The coordinator owns the full suite.

Conclusion: one source update rule now preserves read/write duties and typed
compound results. Supported bitwise updates retain saved-flag relations;
changed, narrowed and unknown results remain subject to the existing checks.

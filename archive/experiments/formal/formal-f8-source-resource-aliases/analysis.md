# Source resource aliases require stable pointer values

Question: can source lock aliases retain their original object without
inventing identity after pointer mutation, address escape or skipped
initialization?

The old summary lost a read-only local alias of a lock. It also remained
complete after a pointer parameter's address escaped to a Native primitive
whose context contract did not establish pointer-value preservation. These
are reproduced source-summary defects, not unsafe kernel admission or
execution claims.

Setup: [config.json](config.json) records Clang/LLVM 18, the rebuilt existing
source plugin and summary tool, and the retained Linux KVM image. Primitive
context declarations remain Native trust premises. The source fixture uses
local aliases, helper calls, branches, loops, writable/exposed slots, an
initializer bypassed by goto and same-line shadowed declarations. Separate
controls cover argument copies and pointer-to-pointer slots.

Clang now records whether each pointer is only read and whether a local
initializer dominates every use. Volatile/fixed-register slots, mutations,
address escapes and missing evidence leave origins unresolved. The same
binder handles parameters and proved local aliases in source declarations
and cross-unit summaries; the duplicated frontend substitution function is
removed. Compiler-local declaration IDs keep shadowed variables distinct
and are excluded from F7 protocol comparisons. Resource kind retains pointer
indirection, and copied value arguments do not stand for caller-owned lock
storage. Original source CFG and executable LLVM remain intact.

| Focused check | Result |
| --- | --- |
| Old read-only local alias | Unresolved; regression reproduced |
| Old exposed pointer parameter | Incorrectly complete; regression reproduced |
| Read-only alias chains, helper calls, branches and loops | Bind the original lock; accepted by C checker |
| Changed/exposed slot or initializer bypassed by goto | Remain unresolved |
| Same-line shadowed names addressing different locks | Distinct identities; missing caller ownership rejected |
| Value-argument copies and pointer slots | No completed lock certificate |
| Captured pointer-stability fact absent | Remains unresolved |
| Existing source/context and blocking-summary controls | Pass |
| Ordinary versus observed executable LLVM | Unchanged |
| Generated certificates through actual C checker in KVM | Pass |

[Results](results.csv) links raw evidence under `results/verifier-f8-aliases/`.
Intermediate checks precede the final storage-type controls; the final builds,
unit run and KVM run are the credited validation. Reusable source controls
and guest checkers remain in `/workspaces/VERIFIER-inputs/build/f8-alias-inputs`.

Limits: this proves address identity only within the supported source facts,
not allocation lifetime, pointer trust or write authority. Mutable values
need further value-flow proof; indirect loaded pointers, casts, arithmetic,
arbitrary aggregate storage and local object lifetime remain unsupported.
Clang's use/dominance facts and primitive declarations are producer/trust
premises, not a new verified compiler theorem. The guest executes the C
metadata checker, not source functions or BPF bodies. No kernel/verifier rule,
ordinary call-path instruction or program tier changes. Physical IRQ,
reference and complete lifetime derivation and MEASURE's program-context
parity remain open. The maintainer owns the hourly full suite; this workstream
ran focused tests only.

Conclusion: proved read-only aliases now retain their source resource,
while mutation, exposure and storage-type ambiguity cannot fabricate one.
Focused unit and KVM controls cover both the new bindings and refusals.

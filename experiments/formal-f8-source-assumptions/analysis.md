# Source assumptions require an existing capability

Question: can source function and statement capability assumptions become
checked duties in both annotation modes, without supplying ownership?

The old producer drops function `assert_capability` attributes and empty
statement assumptions. With context diagnostics disabled, function assumptions
also disappear from the kernel header's retained BTF metadata. The focused
controls reproduce complete summaries without the required scope, and the
common C checker accepts those old missing-scope certificates. No unsafe
source function or BPF body executes in this reproduction.

Setup: [config.json](config.json) records Clang/LLVM 18, the actual changed
`compiler-context-analysis.h`, rebuilt existing source/summary tools and the
retained Linux KVM image. The existing source declaration fixture now covers
exclusive/shared assumptions, resource lists, semantic capability attributes
with BTF copies, direct/nested statement macros and helper calls. The existing
alias fixture covers lock fields, read-only local aliases, escaped pointer
slots and loaded pointers. Original entry facts and opaque Native effects
remain premises.

The kernel header retains assertion tags in both annotation modes. The shared
source reader translates each semantic assertion or BTF assertion tag into a
requirement, preserving shared mode and preferring semantic attributes to
avoid duplicate effects. An available empty body retains that requirement;
its annotation cannot acquire a resource.

Statement assumptions use the existing context-marker path. Their argument
binds to the typed AST expression with matching source spelling endpoints,
including arguments forwarded through nested macros. The existing binder
then applies pointer-stability and initializer-dominance facts. Missing or
ambiguous AST evidence, escaped slots and loaded pointers stay unresolved.
The requirement stays at its source CFG point and composes through the
existing resource summaries and context certificate. There is no second
parser pipeline, checker or ordinary call-path instruction.

| Focused check | Result |
| --- | --- |
| Old function and statement assumptions | Required scope lost; old missing-scope metadata accepted |
| Exclusive/shared function assertions in both annotation modes | Caller capability required; no acquisition supplied |
| Variadic assertion resources | Every listed scope remains required |
| Semantic attributes with their BTF copies | One effect per source duty |
| Direct and nested statement arguments | Original typed resource retained |
| Lock field and stable local alias assumptions | Bind the original lock |
| Pointer slot escape or loaded pointer | Remain unresolved |
| Caller holding the required scope | Accepted |
| Caller without the required scope | Rejected by the existing C checker |
| Original unproved acquire/release and conditional effects | Remain unresolved |
| Ordinary, observed and annotation-suppressed executable LLVM | Unchanged in the existing comparisons |
| Final generated certificates checked in real KVM | Pass |

[Results](results.csv) links raw evidence. Initial controls passed before the
nested-argument cases were added; the final unit and KVM runs include those
cases. The guest executes the unchanged C metadata checker on compiler-derived
certificates. Its retained kernel image predates this header-only change;
the changed header is used by the host source compilation. This is not a
rebuilt-kernel boot or execution of the source/BPF functions. Reusable inputs
and the prior header remain in the recorded input directory.

Limits: source capture, resource identity, original entry facts, complete
opaque Native effects and correspondence to executable code remain premises.
Function-level BTF expressions retain the existing direct-identifier subset;
unsupported expressions stay unresolved. Shared assumptions confer no
exclusive write authority. This adds no verifier rule, code tier change or
formal theorem; it reuses the existing required-resource rule and context
checker. Physical IRQ save/restore, broad RCU diagnostics, references and
complete lifetime derivation remain open. MEASURE owns program-context
parity, failure ranking and coverage; the coordinator owns the full suite.

Conclusion: source assumptions now require an already established caller
capability. They cannot fabricate ownership, and missing scopes retain their
refusal in focused unit and real KVM controls.

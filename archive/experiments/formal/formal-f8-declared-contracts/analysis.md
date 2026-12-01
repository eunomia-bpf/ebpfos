# Declared source duties survive visible function bodies

Question: does deriving a function body retain its declared context duties,
and can an acquire/release annotation invent effects that its body lacks?

A focused regression using the actual kernel context annotation header lost
`__must_hold(RCU)` on a visible empty body. The existing C checker accepted
the resulting certificate because the missing duty was absent from metadata.
The old summary also ignored exclusions and acquire/release declarations.
This demonstrates a source-contract omission, not unsafe Linux-body execution.

Setup: [config.json](config.json) records Clang/LLVM 18, the retained Linux KVM
image, the original source plugin and the rebuilt shared summary tool. The
source fixture uses `token_context_lock(RCU)`, `__must_hold`,
`__must_not_hold`, `__acquires` and `__releases` from
`kernel/include/linux/compiler-context-analysis.h`. External primitive effects
remain explicit Native trust premises. Known source bodies compose through
the existing resource solver and context-certificate producer.

The summary now records declaration requirements and exclusions before the
body's entry operations. Declared acquire/release effects must appear in the
body's derived exit effects; a promise alone cannot create ownership. Missing
resource bindings or unsupported declaration effects remain obligations.
The existing solver checks every instance through the same rule.

| Focused check | Result |
| --- | --- |
| Old visible function with an RCU entry requirement | Requirement omitted; old certificate incorrectly accepted |
| Balanced source RCU caller using body-established effects | Accepted by existing context checker |
| Original entry without the declared RCU scope | Rejected for original caller context mismatch |
| Entry exclusion while that source resource is held | Unresolved; no completed certificate |
| Empty body promising acquire or release | Unresolved; no fabricated resource effect |
| Source and existing context unit controls | Pass |
| Ordinary versus observed executable LLVM bodies | Unchanged |
| Generated declaration and existing sleep/barrier certificates in KVM | Pass |

[Results](results.csv) records the failed control, old-checker reproduction,
build and final focused runs under `results/verifier-f8-declared/`. Inputs and
static guest checkers remain under
`/workspaces/VERIFIER-inputs/build/f8-declared-inputs`. The existing KVM test
serializer is shared by the declaration and sleep/barrier controls.

Limits: declarations constrain the source contract; they do not prove an
external primitive's implementation. Physical IRQ/RCU effects and complete
reference/lifetime derivation remain open. KVM executes the existing C checker
on source-produced certificates, not the source functions or a BPF body.
This is not complete link admission or a whole-image safety proof. The existing
Lean resource theorem still assumes faithful source action transfer; no new
formal theorem is claimed. No source instruction, verifier rule or ordinary
call path changes. MEASURE owns matched program-context parity and coverage;
the maintainer owns the hourly full suite. This workstream ran focused tests only.

Conclusion: visible bodies now retain declared context duties and must
establish promised acquire/release effects. Focused host and KVM controls
preserve balanced callers and reject missing original-caller scope.

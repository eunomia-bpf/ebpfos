# IRQ sharing follows global source storage

Question: can a source lock's IRQ-shared requirement follow its storage across
functions, instead of depending only on the current function's entry context?

The old producer marks spin locks as IRQ-shared only when their current
function has an interrupt entry context. A separate task function using the
same global lock retains the ordinary spin-lock kind. Focused controls
reproduce accepted task metadata with IRQs enabled, including a union view
and a lock passed through recursive source helpers. No unsafe source function
or BPF body executes.

Setup: [config.json](config.json) records Clang/LLVM 18, the rebuilt existing
summary tool, unchanged source plugin and retained Linux image used with KVM.
The source fixture includes task operation slots, hard-IRQ registrations,
external globals, overlapping union fields, adjacent disjoint fields, identical
header-local statics in separate units, a forward-declared lock and typed
helper bindings. Primitive effects remain explicit Native trust premises.
The guest executes the existing C metadata checker.

The source join now carries the propagated function contexts into the shared
resource module. Known resource observations follow supported call arguments
to a fixed point, including recursive or incomplete effect summaries. This
observation closure supplies no ownership and does not complete those summaries.
IRQ uses then join by scoped global allocation and overlapping bit ranges.
Unknown extents conservatively overlap within the same allocation. The same
range helper also serves the existing within-function overlap check.

Certificates use the existing IRQ-shared resource kind for matching task
uses. File-local allocations remain separate across source units, even with
the same header spelling. Adjacent nonoverlapping fields remain separate.
A visible empty body's pure exclusion is not a lock use; resources mentioned
by an opaque Native primitive remain potential uses. Pointer-stability and
initializer bindings share the existing implementation.

| Focused check | Result |
| --- | --- |
| Old task use of an interrupt-shared global | Ordinary lock kind; IRQ-enabled metadata accepted |
| External shared global and overlapping union view | Existing IRQ-disabled requirement applied to task use |
| Helper argument and local field alias with different spelling | Joined by source storage span |
| Known use through recursive/incomplete bodies | Sharing retained; effect summary stays unresolved |
| Same-spelled header-local globals in different units | Remain separate |
| Disjoint fields or task-only global | Retain ordinary lock treatment |
| Unknown lock extent in a known global allocation | Conservatively treated as overlapping |
| Visible exclusion-only body versus opaque Native contract | Non-use distinguished from potential use |
| IRQ-enabled task holding known IRQ-shared lock | Rejected by the existing checker |
| IRQ-disabled task and supported handler certificates | Accepted |
| Original alias/blocking controls and executable LLVM comparisons | Pass |
| Generated certificates checked in real KVM | Pass |

[Results](results.csv) links raw evidence. An intermediate test expected an
opaque exclusion-only primitive not to use its resource; that premise was not
established. The final controls distinguish a visible empty body from the
opaque primitive. The final helper-field case additionally tests different
address spellings that denote the same source span. Reusable final facts,
certificates and guest checker, plus baseline source facts, remain in the
recorded input directory.

Limits: this joins supported typed source storage identities and bindings;
loaded pointers and arbitrary heap aliases still need their own proof.
Faithful source identity, entry bindings and complete opaque Native effects
remain premises. The existing type rule checks local IRQ state; this does not
establish NMI exclusion or all interrupt nesting protocols. Physical IRQ
save/restore, references, complete lifetime derivation and full F8 remain open.
The guest runs metadata checks, not source functions or BPF bodies. No verifier,
program tier, runtime call path or formal theorem changes. No whole-image
admission or coverage claim is made; MEASURE owns those results and
program-context parity. The coordinator owns the full suite.

Conclusion: IRQ-shared classification now follows known common global storage
across source contexts. An incomplete effect summary no longer hides its
already known lock uses, and the existing checker enforces the resulting duty.

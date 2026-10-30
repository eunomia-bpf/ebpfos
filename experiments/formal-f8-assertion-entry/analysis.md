# Source assertions use the existing entry precondition contract

Question: can retained source capability assumptions pass the existing cold
entry compatibility check while preserving its restrictions on stronger
requirements and state transfers?

The preceding [source-assumption change](../formal-f8-source-assumptions/analysis.md)
introduced a distinct BTF assertion tag. The source resource reader interprets
it as a caller requirement, but the cold matcher treats that unknown context
tag as an unsupported transfer. A focused control using an actual source-header
BPF object reproduces `context_contract` for a matching unchanged entry. This
is an integration regression in the preceding mechanism.

Setup: [config.json](config.json) records Clang/LLVM 18, the changed actual
kernel context header and retained Linux KVM image. The existing declaration
fixture compiles source objects with retained assumptions and with annotations
suppressed. The existing compiler/kernel cold-matcher test accepts those ELF
inputs; its same code runs on the host and as a static guest userspace binary.
The kernel C matcher uses the test's existing libbpf accessor adaptation.
Separate generated source certificates still pass through the existing C
resource checker in BTF and semantic-attribute modes.

The header now emits the existing exclusive/shared caller-precondition tags
for function assumptions. Semantic Clang assertion attributes stay intact.
The duplicate assertion-tag emitters are removed. Source assumptions continue
to require an already held resource, and the existing cold matcher consumes
its established precondition format. The matcher itself and its restrictions
are unchanged; no new allowed-tag list or parallel matching rule is added.

| Focused check | Result |
| --- | --- |
| Old matching assertion-bearing source entry | Cold `context_contract` refusal reproduced |
| Matching canonical caller preconditions | Compatible |
| Replacement weakening the original precondition | Compatible under the existing rule |
| Replacement adding a requirement | Rejected |
| Matching declared acquire transfer | Still rejected as unsupported |
| Existing compiler/kernel matcher parity controls | Pass |
| Source assumption without caller ownership | Still rejected by the resource checker |
| Source assumption with caller ownership, both annotation modes | Accepted |
| Existing executable LLVM comparisons | Unchanged |
| Static cold matcher and resource checker in real KVM | Pass |

[Results](results.csv) links raw evidence. The initial helper compilation lacked
its libbpf declaration header and reached no comparison; the corrected baseline
reproduces the cold refusal. The final focused unit and KVM runs pass. Reusable
source BTF, baseline header/object and static checker remain in the recorded
input directory.

Limits: the guest executes metadata checkers in userspace. This does not
exercise a kernel publication syscall, execute a BPF body, demonstrate JIT
behavior or establish whole-image admission. The existing cold matcher still
cannot authorize source state transfers from declarations alone. Source entry
facts, resource identity and opaque Native effects remain premises of the
resource checker. No verifier rule, program tier or ordinary call-path
instruction changes. Physical IRQ, reference and complete lifetime derivation
remain open. MEASURE owns program-context parity and coverage; the coordinator
owns the full suite.

Conclusion: retained assumptions now use the precondition contract already
understood at cold entry binding. Stronger requirements, unsupported transfers
and missing resource ownership retain their focused refusals.

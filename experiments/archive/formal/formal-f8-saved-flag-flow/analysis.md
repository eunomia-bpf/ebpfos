# Saved IF bits retain their source value flow

Question: can typed source scalar facts distinguish a real conditional IRQ
restore from two unrelated return states, without assuming IRQ protection?

The baseline rejects a valid flags-read, disable and conditional-enable
sequence with `return obligations differ`. The focused `before.log` retains
that control. The earlier reader has the source edges and flags-read effect,
but does not relate the saved integer value to the later predicate.

Setup: [config.json](config.json) records Clang/LLVM 18, rebuilt existing
source and summary tools, the retained Linux 7.1.8 KVM image and reusable
inputs. Source fixtures supply MC-recognized RFLAGS reads and CLI/STI leaves,
normal scalar helper bodies, task entries, typed Native lock effects and
source assertions. Existing IRQ, alias, blocking, lifetime and global-sharing
controls run with the new cases. Native effects remain trust premises.

The existing source value reader retains integer conversions selected by
Clang and the actual value precision, including Boolean and `_BitInt` types.
It records distinct call/read expressions, copied automatic integer variables
and explicit source branch truth edges. Escaped, volatile and fixed-register
locals remain untracked. Grouped CFG declarations with uncertain initializer
ordering do not supply scalar facts. Declarations clear indeterminate values;
Clang lifetime-end events clear values when automatic objects end.

The existing call-graph composition carries scalar assignments alongside
resource actions. Source integer arguments are copied values, separate from
caller-owned resource addresses. Each composed call has fresh analysis names
and cleared local/result facts, including nested calls and loop iterations.
Integer loads capture values at their actual source points, so a later write
cannot change the value attributed to an earlier read. Returns feed the
caller's result and subsequent local copies. Executable calls and bodies
remain intact.

LLVM's KnownBits domain carries constants and the IF bit of a recognized
RFLAGS read. Typed conversions, supported bitwise/Boolean operations and
equality produce only the facts they establish. Source stores update or
clear facts; unhandled values remain unknown. Certificate construction closes
reachable source-block, IRQ-state and scalar-fact combinations. It removes
an edge only when a typed predicate proves its truth value and Clang's truth
edges cover that source branch. Unknown predicates retain their paths. There
is no loop-unrolling budget or operational limit.

| Focused check | Result |
| --- | --- |
| Baseline conditional restore | Rejected; missing scalar relation reproduced |
| Direct read/disable/conditional restore | Accepted; original input IRQ state restored |
| Scalar helper returns/arguments and local copies | Accepted |
| Nested saves and restores | Accepted; independent copied values |
| Loop and lexical inner scopes | Accepted with original return IRQ state |
| Boolean conversion and mixed `_BitInt` conversion | Accepted with Clang's value precision and conversions |
| Read before a later, sequenced mutation | Earlier value retained; original IRQ state restored |
| Escaped saved value or unknown flag mask | Both return states retained; rejected |
| Changed or narrowed flags followed by enabled-state assertion | Rejected: interrupts must be enabled |
| Unbound restore helper entered IRQ-off | No scalar relation assumed; rejected |
| Unbound restore helper entered IRQ-on | Accepted; both source branches remain IRQ-on |
| Earlier atomic sleep, transient enable and ownership controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean context/resource targets | Check successfully |
| Generated certificates in real KVM | Pass |

[Results](results.csv) links the final tests and raw output. The guest runs
the unchanged C metadata checker on generated contracts, including rejected
controls. It does not execute these source functions, BPF bodies or physical
flags/IRQ instructions. No IRQ-save token, new verifier permission or runtime
check is introduced.

Limits: the source/MC mapping, Clang CFG and expression correspondence,
KnownBits transfer and predicate interpretation, resource identities, Native
effects and code-generation correspondence remain premises. No new end-to-end
source/value/pruning theorem is supplied; existing Lean models build unchanged.
The resource solver still requires its supported source joins independently
of scalar feasibility. Unknown arithmetic, loaded memory values and complex
expressions retain conservative paths. Unbound scalar-entry relations and
memory-backed saved flags need further contracts/value-flow work. Clearing
automatic scalar facts is not a proof of reference lifetime or saved-token
ownership. Analysis graph growth follows finite typed scalar state and acyclic
call composition; its whole-image cost is unmeasured. Complete F8 and whole-image
admission remain open. No verifier, kernel, runtime checker, tier or ordinary
call path changes. MEASURE owns program-context parity and coverage; the
coordinator owns the full suite.

Conclusion: supported source callers can now establish conditional IRQ
restoration through typed scalar copies, helper returns/arguments and loops.
Unknown or changed relations remain visible to the existing checker instead
of being assumed from a variable or function name.

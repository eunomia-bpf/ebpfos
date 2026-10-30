# Unread pointer arguments

Question: must an independently verified global function require a memory
contract for an ordinary pointer argument whose incoming register it never reads?

The generic rule uses the upstream verifier's conservative register-liveness
analysis. An ordinary unread pointer input receives no memory capability; the
independent callee starts with that input uninitialized. Callers still establish
argument initialization because tracing helpers may copy raw argument bits.
Explicit argument roles, address-space and lifetime tags, callbacks, entry
contexts and stack arguments keep their existing checks. Calls conservatively
read forwarded arguments. No source instruction or call-path check changes.
This is the existing rule in kernel `ea90a38f04`, landed by U with parent
`d590eeb8d8`; VERIFIER finishes its report rather than adding another rule.

Setup: [config](config.json) identifies the retained preceding and candidate
Linux images, configuration, production BPF backend and exact commands. The
candidate was built from U's retained source plus the unread-input rule; it is
not the moving shared kernel checkout. Both KVM arms use the same BPF objects.
Clang/LLVM 18 prepares ordinary fixtures and the existing upstream native-ABI
backend emits the register-argument control. Raw output is retained in
`results/u-x4-unused-arguments/`. [Results](results.csv) contains focused
verdicts and the failed setup/full-suite attempts.

| Focused check | Result |
| --- | --- |
| Actual kernel argument/liveness predicate with real BTF | Pass |
| Same-object preceding/candidate KVM comparison | Pass |
| Ordinary unread complete, void and incomplete pointer inputs execute after normal verification | Pass |
| Actual native register argument executes with its original ABI | Pass |
| Reading, writing, conditional use and forwarding retain their contracts | Pass |
| Explicit trust, non-NULL and address-space constraints remain enforced | Pass |
| An uninitialized ignored caller argument still rejects | Pass |
| Constant replacement executes and restores | Pass |
| Replacement/tracing reads cannot acquire an absent input capability | Pass |
| Later shared complete `make test` | Pass |

The first native-register fixture used stock llc and failed before a guest
ran; the completed comparison uses the retained production backend. The first
attachment setup supplied an unsupported component flag; the completed control
uses the standard program types. Unsafe cases are load-only. The predecessor's
complete-suite retry failed in a native-target build and missing Python-module
imports. The later complete run in `results/pctx-program-context/make-test.log`
passes and includes these unchanged controls. That run precedes the final
libbpf setter and entry-binding refinements, covered by the separate context
unit/KVM controls. No failed attempt is relabelled as a pass.

Limits: this rule grants no pointee lifetime, access or write authority. It
does not infer transitive ignored arguments through calls or change stack
argument contracts. These synthetic controls establish the rule's tested
behavior, not completion of the BTF failure class or whole-image parity.
Only MEASURE compares the current image's admission and execution results.

Conclusion: an ordinary unread register pointer can keep its source ABI
without inventing a memory contract. The focused positive and unsafe controls
pass. The broader BTF argument class remains open, especially typed writers
whose source authority must survive an independent global call.

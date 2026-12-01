# Native releases with already recorded context requirements

Question: can the existing exact stock release-forwarding proof compose when a stock wrapper also requires sleepable or RCU-protected entry and the Native declaration already records that requirement?

The baseline rejects the mixed-contract stock root before following its body, despite the Native target's existing `KF_SLEEPABLE` declaration. `before.log` runs the actual existing compiler helper entry and fails its first positive witness-set assertion. `before-cause.json` extracts the declaration and exact `additional stock effects require separate modeling` reason. The assertion stops there, not at every later negative.

The existing `native_reference_contracts.cpp` now permits a release root with the already modeled sleepable/RCU-protected restrictions. At each forwarding edge, those stock restrictions must already occur in the target Native declaration. The tool does not infer either context from a release. A missing context stops that stock root's propagation while preserving any valid prefix. Other stock bits remain unresolved, including the permissive `KF_RCU` pointer-acceptance flag. The report retains the stock root's actual flags with its existing forwarding witnesses.

All previous source/BTF checks remain: an exact noninterposable identity-argument void forwarding body, a registered defined target, compatible complete physical/logical prototypes, LLVM parameter attributes, declaration tags and reserved argument-name contracts. The original stock release contract remains the reference-domain witness. Same pointer types or counter names do not supply a domain. Existing Native flags remain in the declaration, and the existing complete requirement export reapplies those contexts to stale registration metadata. Repeating inference and flag application changes no further declaration, requirement or image byte. No acquisition or root reference is created.

Setup: LLVM/Clang 18, existing BTF encoder, extended existing compiler fixture and existing KVM inference test. The production C++ inference implementation is statically linked for the guest with the same LLVM/libbpf implementation; no second compiler, module or pipeline was added. Fixture declarations pre-record the context requirements. Their retained image intentionally has older Native registration flags, exercising complete reapplication. Inputs remain under `/workspaces/VERIFIER-inputs/build/f8-release-context-inputs`; the workstream retains one build directory with no superseded extra build directory to remove.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline matched context release | Expected witness assertion failure | `before.log`, `before-cause.json` |
| Static build of production implementation | Pass | `build-static.log` |
| Actual compiler helper entry | Pass, 0.24 s | `unit.log`, final commands/controls |
| Real KVM compiler inference and repeat | Pass, 7.53 s | `kvm.log`, `kvm/inference/` |

Raw evidence is under `results/verifier-native-release-contexts`. The static linker retains its existing glibc NSS warnings in the build log. No source/build failure is hidden. The helper defines `main` without invoking it directly, so the recorded unit uses `tests.compiler.run_case.run` to execute that entry.

Controls include matched sleepability, matched RCU protection, both requirements together, a fully matched forwarding chain and a valid prefix whose inner target lacks the required context. Missing sleepability, missing RCU protection and only partial context agreement retain rejection. An unsupported permissive flag remains unresolved. Earlier argument-shift, tag, reserved-name, prototype, unregistered-target and unrelated same-type reference-domain controls remain. Unit checks compare complete per-function flags, old flags, changed bytes and idempotence. KVM executes the same inference compiler on LLVM/BTF/ELF fixtures, checking release witnesses, actual stock flags, complete context requirements and repetition.

KVM uses retained Linux 7.1.8 `/workspaces/ptview-inputs/bzImage`, SHA256 `4614ffdc4138fe7da7af76978483884c64fff64c3cd4afa57267bd740d58bc0b`. The guest does not execute toy Native/BPF release or counter bodies, establish verifier admission of newly inferred endpoints, or prove reference lifetime. Prior reference-family execution evidence remains historical and is not credited to this rule. No new theorem or Lean build is claimed.

Limits: stock release registrations, already recorded Native context contracts, complete source/image correspondence and existing flag consumers remain premises. A matching context restriction is an entry requirement, not a root reference or acquisition. This does not derive missing contexts, admit other stock flag combinations, prove new endpoint execution, or close source reference acquisition/full lifetime/F8. Graph cost and whole-image gain are unmeasured; matched `program_context` parity and rankings remain MEASURE-owned. No kernel/gitlink, verifier/JIT, runtime checker, tier, operation, budget, wrapper or ordinary call path changed. No full suite, census, readback, audit or coverage run was performed.

Conclusion: exact release inheritance can retain additional stock context restrictions when every Native target already records them; missing or unmodeled contracts remain obligations.

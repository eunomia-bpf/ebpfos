# Decoded register-state effects — 2026-10-09

Saved host run: `results/sc-register-state-effects-20261009.tar.gz`, compared with fixed-dependency SC `7e39e82d` using canonical compiler inputs. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Decode PKRU register effects, including complete single-instruction executable-byte bodies | Unmeasured; original WK acceptance pending | Saved PKRU, full-object memory and refusal controls pass; baseline refuses the new instruction control. KVM differential was not run. |
| Source-storage effect comparison | Unmeasured; no callback fields or static bindings closed | Removes 26 false global effects in 17 writer functions, including six effects in five historical core functions; global unknown writes change 23,744→23,718. |

[CSV pages](INDEX.md) retain baseline/candidate effect observations, every named removal, source/byte controls, call and binding projections, commands, diagnostics and original identities. Removed effects correspond to opaque assembly calls at actual decoded PKRU sites. Native callback targets/prototypes/sources/unknowns, indirect contracts, registration flows, scoped producers/unknown writes, static bindings/publication/dispatch records and assembly dependencies remain unchanged. No new unassigned write is recorded. Machine register effects remain separate from source-storage writes; this analysis grants no source pointer or storage authority.

The failed `baseline-controls.log` assertion remains alongside final passing controls. Static-call open and field-selection refusal logs remain. Unknown writes/values are refused; copies describe only known global spans, and mapping/prototype facts are not guessed.

The original admission headline is WK `091650`; the then-active `121314` preparation predates this rule. Historical priority uses the `091650` graph and core membership, not current admission. Exact integer-carried source declarations were a separately discarded candidate: canonical effect/call sets stayed unchanged and no product commit resulted; [its saved record](sc-integer-source-effects-20261009.tar.gz.md) remains separate.

All indexed CSV observations are unchanged. Prior reader corrections remain in Git history. Repeated logs retain counts and first/last coordinates rather than repetition ordering. Host checks and publication metadata do not establish stock admission, equivalence, interleavings, whole-kernel closure or BusyBox boot. No canonical IR/BTF/images or objects were copied.

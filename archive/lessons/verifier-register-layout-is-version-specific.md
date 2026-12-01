# The diagnostic used a register-state member absent from its kernel pin

A verifier diagnostic written against a remembered internal structure can fail before testing its safety rule. An absent member is a host compilation failure; using another member still requires understanding the offset representation rather than claiming the rule works. [Preparation record](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## What happened

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) reports the diagnostic initially referencing removed `bpf_reg_state::off`. Kernel base `286c34d8` uses `var_off`; corrected preparation uses LLVM 18.1.3. Host logs and the final [failed diagnostic patch](../../tests/typed-pointer-stores/l1-control.patch) remain in `results/u-typed-pointer-stores-20261010.tar.gz`. Failed compilation supplies no guest verdict. [Identities and outcomes](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## Root cause

The source API did not match the selected kernel's register-state representation. The record establishes the missing member and host correction, not a universal equivalence between `off` and `var_off`. The later NULL admission shows why compiling the diagnostic still needs separate safety controls. [Failed candidate](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## Options and trade-offs

Reading the pin's actual definitions and offset helpers takes source-review effort and preserves the analysis boundary. Adding a guessed compatibility field or skipping an offset check could change safety semantics. Changing the kernel pin costs another image/configuration comparison without resolving the current rule. This is prototype maintenance, not a runtime optimization or alternate verifier; [CONTRIBUTING.md](../../CONTRIBUTING.md) and [Design Verification](../../docs/design.md) retain the generic-rule and unchanged-budget limits.

## Decision and rule location

The API correction is confined to the archived [test patch](../../tests/typed-pointer-stores/l1-control.patch); no kernel-submodule change landed. [Memory-model decision](../history/idioms/memory-model.md) owns the later stop and operator question. Host compilation is no proof of effective nullability or persistent lifetime.

## Notice it early

The [nullable-destination retry](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md)
repeated the guessed `value->off` addition against pin `070ca0e24`. Host build
rejected it; reading the pinned definition confirmed offsets are carried in
`var_off`. The code was corrected before KVM, retaining the constant/interior
offset checks. Raw `kernel-build.log` records the failure; the later guest
verdicts are distinct evidence.

Compile against the actual pin first, then read definitions and consumers of the internal fields used. Keep missing-member diagnostics separate from boot failures, program rejection and wrong-value admission. [Retained host/KVM records](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## Related lessons

[LLVM attribute queries](llvm-string-parameter-attribute-query.md), [typed-store read facts](typed-store-read-facts.md), [memory model](typed-memory-model.md), [frozen compiler inputs](../../docs/dev/lessons/frozen-compiler-header-layout.md).

## Retained preparation snapshot

The following original snapshot preceded the completed retry above. Its active-preparation wording remains historical evidence.

### A verifier build referred to a missing register-state field

The [nullable-store preparation record](../history/data/u-nullable-store-20261010.md) retains a host kernel build stopping in `kernel/bpf/verifier.c`: the compiled `struct bpf_reg_state` has no member named `off`. The [build failure](../history/data/u-nullable-store-20261010.build-failures.csv) records the literal diagnostic and make failure. This is an API/layout mismatch in the source being compiled; it gives no guest or verifier verdict.

Consult the actual configured register-state definition and matching offset representation before transplanting code that assumes another version's fields. A missing field cannot be repaired by weakening pointer checks or substituting an unvalidated numeric address. The preparation is active; its eventual correction and stock behavior belong to its producer's later evidence.

## Sized-buffer recurrence, 2026-10-12

[Sized-buffer controls/CSV](../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) repeats the host compile failure from `bpf_reg_state::off`, which this pin lacks. Constant pointer offsets live in `var_off`; forwarding now requires its exact zero value. The failed build and corrected final KVM controls are retained separately.

## Enclosing-object recurrence, 2026-10-12

[Container argument controls/CSV](../../experiments/v-verifier/CONTAINER-ARGUMENTS-20261012.md) again initially referenced the absent `off` field. This pin carries the complete pointer offset in `var_off`; `___mark_reg_known` preserves the BTF union while setting that offset, unlike helpers that clear pointer metadata. Corrected real kernel objects compile. The trusted interior argument executes 2,048 matching separate-native cases; wrong offset/context/type controls reject. Source build failure and those KVM results remain separate in `results/v-container-20261012/`.

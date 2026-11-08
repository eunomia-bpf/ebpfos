# Privileged admission tolerated uninitialized stack reads

Passing stock admission under privilege can permit behaviors that another load context would reject. Uninitialized stack bytes remain a source/compiler correctness question.

## What happened

V's [October 11 nonnull-call control/CSV](../../experiments/v-verifier/NONNULL-CALL-PROOF-20261011.md)
expected an uninitialized argument to reject, but the privileged c6e040983
guest admits it. The original and candidate compilers emit identical complete
objects; this is no new admission from deferring nonzero proofs. The control
never executes. Saved outputs correct the expectation without another load;
the separate invalid address/null/bounds/read-only cases still reject.

The October 11 [locked-bit control and attempts CSV](../archive/experiments/u-imports/locked-bits-20261011.md)
repeats this trap: the first matrix expected an in-frame uninitialized byte
read to reject, but both the KOperation proof and ordinary BPF read admit
under the actual privileged load. Neither indeterminate read executes.
An out-of-frame read at -513 rejects. The corrected expectation records stock
behavior without changing semantics/budgets or treating admission as source
initialization. Raw: `results/u-locked-bits-20261011/{stack-policy,r3-state}/`.

[574e3516](https://github.com/eunomia-bpf/ebpfos/commit/574e3516) records the CAP_PERFMON uninitialized-stack observation preserved in the original index. The [V round archive](../history/2026-10-10-v-verifier-rounds.md) retains actual load contexts and failures. This lesson is scoped to that kernel/privilege configuration; it is not a claim that all programs or kernels admit such reads.

## Root cause

The 2026-10-12 [protected-CALL controls/CSV](../../experiments/p-asm-files/protected-call-20261012.md)
repeats the privileged-load expectation error: recovery skipping a scalar
stack initialization admits at 14 processed instructions. The repaired
negative skips a map-value pointer spill and rejects its scalar dereference;
its positive initializes the spill before either outcome. An intermediate
caller-stack pointer spill fails a different stock lifetime check,
`cannot spill pointers to stack into stack frame of the caller`. All these
controls are load-only. Raw: `results/p-protected-call-20261012/load-controls{,-fixed,-final}/`.

Inference: admission was at risk of being treated as a stronger initialization guarantee than the privileged stock path supplied. Native comparison cannot make undefined source inputs a general proof.

## Options and trade-offs

Loading with the actual required privileges is honest but must report them. Reducing privileges can reveal additional safety restrictions without changing the verifier, at possible feature cost. Initializing genuine compiler-owned scratch avoids accidental garbage reads; blindly zeroing original source storage can change defined Linux behavior. Both need contextual source analysis, stock controls and performance measurement; P3/P4 forbids invented claims.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) require real verifier identities and raw failures. [Design P4](../../docs/design.md) separately requires faithful lowering.

## Notice it early

Record loader capabilities and audit scratch initialization. Do not infer source equivalence from privileged load success.

## Related lessons

[source less admissions](source-less-admissions.md), [shared state extraction](shared-state-extraction.md), [global verification attribution](global-verification-attribution.md).

The October 12 [buffer suffix control/CSV](../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md) initially expects two uninitialized-prefix reads to reject. Both admit, never execute; full-span `use: fp0-8 fp0-16` is present. A direct uninitialized read before any global/operation call also admits. The actual frozen source enables `allow_uninit_stack` through CAP_PERFMON (CAP_SYS_ADMIN also satisfies it), and both direct/helper reads honor it. The calibrated matrix retains these as privileged load-only admissions; no verifier initialization restriction is added. Raw failed expectations and corrected KVM logs: `results/v-buffer-stos-20261012/`.

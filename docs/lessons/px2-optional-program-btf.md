# Optional program-BTF fallback changed the verification experiment

A loader can recover from optional program-BTF failure and still load an ordinary program, but that success does not establish admission under the missing typed global-function contracts.

## What happened

On 2026-10-10 the prototype lane recorded the following evidence. This lessons lane did not rerun it.

Typed-memory wrappers printed BTF `EINVAL`, then loaded without program BTF.
Trusted/untrusted-labelled reads consequently used caller-context checks;
the writer lacked usable function ownership and rejected. Evidence:
`results/proto-typed-memory-gap-sysfs-20261010/` all six ELF cases.
Trade-off: libbpf's optional-BTF fallback can preserve ordinary execution, but
such a success does not test BTF-global argument contracts or field ownership.
The prototype report records that scope instead of counting new root admissions.

## Root cause

libbpf’s optional BTF fallback changed the verification mode. The recorded writer lacked usable ownership metadata and rejected; the successful reader cases used caller-context checks.

## Options and trade-offs

Keeping fallback supports ordinary programs with less metadata, but changes the question being tested. Requiring usable program BTF for a typed-contract experiment adds diagnostic effort and avoids attributing caller-context admission to global contracts. It supplies no new authority and does not justify weakening stock semantics. Performance comparisons must use the actual load mode.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns honest verifier identity and failures; [design Safety](../design.md) owns typed memory safety. The diagnostic report must retain the BTF failure and actual verification mode.

## Notice it early

Read libbpf’s BTF diagnostics and global-function records before counting the final load as a typed-contract result.

## Related lessons

[global verification attribution](global-verification-attribution.md), [debug type recovery](debug-type-recovery.md), [typed memory model](typed-memory-model.md).

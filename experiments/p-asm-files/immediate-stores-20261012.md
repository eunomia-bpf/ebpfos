# Faulting immediate MOV stores, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode immediate MOV stores with type-1/3 recovery; retain exact byte width, imm32 sign-extension and original continuation through existing typed store KOperations | None measured; all seven now stop at V's required runtime-value capture | Existing MOV-store family extended: 1,024 separate-native/L1 pairs match; byte guards, carry and source value pass; four NULL/short destinations reject |

Frozen P-only comparison newly compiles five: `__x64_sys_waitid`,
`fault_in_writeable`, `fillonedir`, `filldir`, `filldir64`; signal-frame code
next stops at LAR and one futex body at a call ABI. The seven same-input
combined-source checks now all refuse unbound `runtime_ptr_USER_PTR_MAX`.
Five host methods pass, including 64 immediate width/type/value/refusal probes.
No kernel/verifier change or new user-address authority; actual store faults
remain untested. Original admission belongs to WK.

P's `5edbfcd28` captured V's concurrent shared-header decoder hook before
its dependency. [WK recorded that build stop](../../archive/history/wk-runs/wk-20261012T115821Z-hub-build-header-readback.md);
V published the verified header/tests in `57a8cdd98`. P's combined producer
emits byte-identical family code and BTF; the prior KVM result applies to
those bytes, with no extra execution claim. The first comparison used the
wrong compile-only output path; its correction remains raw.

The first guard loop rejects at 1,000,001 processed instructions, zero BPF
executions. Equivalent branch-free guards match 32,768 host byte checks;
the revised family admits at 46,500 instructions / 2,685 JIT bytes. Limits
stay unchanged. Native #15/#16 and fixture-free L1 #28 have matching configs;
exact identities and the failed load remain in the [CSV](immediate-stores-20261012.csv).
The retry overwrote the first host build log; its oracle source was recovered
against the recorded hash, and native serial/verifier logs remain intact.

Raw: `results/p-immediate-stores-20261012/`, retained compressed after
publication as `results/p-immediate-stores-20261012.tar.gz`. No whole-image
batch or canonical asset copy; native build reused in place. All guests
bounded/owned and cleaned up.

# Typed cut-import registration (2026-10-04)

`cut_register.c` now reads exact-image BTF qualifiers and emits IDs for
scalar imports and pointer signatures with a verifier-checkable contract.
Pointer arguments require a const, typed pointee; the stock kfunc verifier
then requires a trusted pointer. A returned struct pointer requires a BTF
`rcu` tag and is registered with `KF_RCU_PROTECTED | KF_RET_NULL`.
All entries use `KF_SLEEPABLE`. The generated IDs join the existing
`fget`/`fput` wrappers in **one** syscall-hook set, filtered to sleepable
components. No verifier or registration limit changed.

The matching `f696333e3` BTF contains 446 pointer type tags (`user`,
`rcu`, `percpu`) and no declaration tags for reference ownership. The
generator therefore defers mutable pointer arguments, unowned pointer
returns, and buffers lacking a type or size contract. It cannot infer
`KF_ACQUIRE`/`KF_RELEASE` for those functions from a prototype. The
current kernel branch's old build BTF contains no type tags, so its
committed generated list retains the previously working 17 scalar IDs.
Both variants use the one-set wiring.

The kernel's existing per-hook capacity admits 18 generated IDs on the
matching-source image alongside the two reference wrappers. The optional
priority input is computed by `cut_priority.py` from prior guest
admission differences and first denied imports; it preserves the two
scalar calls that actually gained admission (`get_random_u16` and
`get_random_u64`) while trying typed pointer calls. The first unranked
five-case guest moved three `_find_next_zero_bit` calls beyond permission
but lost `arch_align_stack` after displacing `get_random_u16`; it was not
selected. The final ranked image restores that admission.

| Pinned 1,031-function cohort, selected cut objects | BPF compiled | Stock admitted | Native permission | Exclusive map | KOperation permission |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous generated-registration image | 868 | 176 | 276 | 20 | 0 |
| Ranked typed-registration image | **868** | **176** | **271** | **20** | **0** |

All 868 compiled objects loaded in nine four-vCPU KVM batches. The six
formerly denied calls that advanced stopped at pointer nullability,
pointer arithmetic, scalar provenance, or another native import; no
new root was admitted. The 276 prior count includes two calls whose
console-interrupted logs were resolved by a focused retry; both are
readable in the new full run. The new 271 count is directly readable.
The matching-source image SHA-256 is
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`.
Compiler objects and provider selection are unchanged; this is an
admission comparison, with **0 compiled / 0 admitted** movement.

Raw generation reports, kernel builds, focused and full guest logs, and
the new decision table: `results/u-pointer-kfunc-20261004/`. The old
comparison is `results/u-provider-tail-20261004/`. The latest separate
composed run remains 23 substituted / 20 exercised, with no composed
rerun or runtime `D_L` measurement on this image. Synthetic-entry
admission is not live execution; arena isolation is not verification.

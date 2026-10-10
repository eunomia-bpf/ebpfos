# One emitted static callee still incurred proof work at each call site

The [repeated-loop prototype](../../experiments/proto/repeated-loop-calls/README.md)
compiled static/global pairs with 1, 2, 8, 32 and 128 call sites to the same
nine-slot unsigned recurrence loop. Its count mask is part of the toy source
operation. All ten callee bodies were byte-identical, with one emitted copy
per object; caller instruction bytes matched within each linkage pair
before ELF relocations. Linkage and call metadata differed.

On 2026-10-10, canonical stock KVM admitted all ten objects. Static proof
work was 338 / 676 / 2,684 / 10,708 / 42,804 processed instructions, versus
330 / 337 / 373 / 517 / 1,093 for independently verified globals. Every
global retained named `recurrence` success. At 128 sites, static total/peak
states were 854/854 versus 70/70 for global linkage. Emitted/translated
counts and JIT lengths matched within each pair. All 20,480 executed results
matched the native oracle; this is a verifier-work experiment, not a cycle
benchmark.

Sharing a machine-code body does not guarantee that the verifier can share
its proof across static call sites. In the measured counts from 2 through
128, static work grew by 334 processed instructions per added site, whereas
global work grew by six. The independently bounded global avoided repeated
loop analysis while callers still contained and executed every call. This
is an observed slope for one source shape, not a bound on arbitrary kernel
functions or a prediction of the first limit a larger example would hit.

The [caller-bound lesson](px2-global-loop-caller-bounds.md) supplies the other
half of this trade-off: a global loses ordinary scalar bounds established
only by its caller. Its independent body must have sufficient information
for verification. This fixture supplies that information through its own
source semantics; inserting its mask into Linux would change behavior.
Neither experiment supplies a product lowering or WK admission credit.

The existing source-equality and honest-evidence requirements are in
[AGENTS.md](../../AGENTS.md); the compilation architecture is in
[design.md](../design.md). No verifier rule or budget changed. Raw:
`results/proto-repeated-loop-calls-20261010/`, compressed.

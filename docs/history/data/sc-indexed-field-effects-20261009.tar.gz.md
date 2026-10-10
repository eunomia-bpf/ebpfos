# Indexed-field effects: deferred historical candidates

Raw: `results/sc-indexed-field-effects-20261009.tar.gz`; fixed baseline
`ca619493`. [Six CSV pages](INDEX.md) retain source comparisons, decisions,
commands, identities, controls and failures. This review ran no compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Strided scalar accesses to complete global allocations; final guarded candidate | 0 credited; candidate deferred, no product code applied | LLVM/guarded and guarded-control exits 0; static-call suite passes, indirect-call suite exits 1. No KVM differential or subsequent whole-image acceptance. |

Final candidate global unknown writes change 23,718→23,488, with 328 removed
and 98 added; historical core removes three sites and adds none. No canonical field
target set or static binding closes. These are source-effect observations,
not executed stores or stock admissions.

`bounded_overrun_write` remains a failing control: the existing indirect-call
suite expects an open binding, while the candidate closes it by excluding
out-of-allocation accesses. The saved decision explicitly leaves this semantic
conflict unresolved; apparent unknown-write reduction is not an applied fix.

Earlier attempts remain separate: bounded narrowing removes 16 writes but
adds 17 opaque indirect effects (23,718→23,719), affects no core write and
closes no target set. Coarse narrowing removes 317 but adds 339 global effects
(23,718→23,740), including three core removals and 23 core additions, prompting
fixed-member residues instead of all callbacks in the containing array.
The inbounds attempt narrows no canonical access, adds two preserved erased
indexed-code stores (23,718→23,720), and is superseded by complete-allocation
provenance work. Its new controls initially pass, then guarded controls fail:
changing synthetic sourceStorage can enter a pre-existing nominal data-span
proof, so the decision requests a direct check of the new refusal path.
All these candidates record unchanged product paths.

Baseline controls exit 1. Open static-call and field-selection refusal logs
remain; unknown writes/values are rejected by completeness analysis, and
mapping/prototype facts are not guessed. Bounded assembly reports retain
three missing-file failures. The recorded next priority is APIC read and
`ktime_get_with_offset`, using historical blocking counts rather than current
WK credit. Host suite successes do not override the unresolved failed control.

[Archive audit](sc-indexed-field-effects-20261009-archive-audit.json.md) and
[publication metadata](sc-indexed-field-effects-20261009-commit.json.md) remain
separate from execution. CSVs are unchanged; prior bounded reader history
remains in Git. Repeated logs keep counts/coordinates, not repetition order.
Artifact/ELF classifications are build diagnostics. No canonical IR/BTF/image
or objects were copied, and no equivalence, concurrency, current closure or
BusyBox result is claimed.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `cfee251c`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.

# Source-selected pointer nullability

The shared C++ caller/store rule now follows the source condition selecting
a pointer. In `p ? p : &fallback`, the true arm has the exact pointer's NULL
comparison and the false arm has a real object address. Every feasible arm
needs its own evidence. The condition supplies no pointer origin, pointee,
lifetime or field authority. Source instructions and Linux addresses stay
unchanged; every inferred global contract still must satisfy L1's actual
call checks. [Rule](../../docs/idioms/memory-model.md),
[CSV extract](selected-pointer-20261012.csv).

| Check | Result |
|---|---|
| Source argument inference | 1,206 to 1,213 of 29,820; seven gains, no losses, twelve grounded rounds |
| Expected original admission gain from WK rows | **0**: all seven bodies were not checked because real callees were unresolved; none is in the recorded BusyBox trace |
| Whole-source writer facts | 502 to 503 non-null store candidates; all 1,643 fields stay nullable |
| Host controls | 110 arguments, 51 fields, 25 returns, eight constructor compatibility, 56 global cells plus nine integrated checks, thirteen contract emission; all pass |
| Actual KVM contract controls | **33 pass: eleven admit, 22 reject**; two new selected-pointer cases, load only |
| Separate native Linux differential | **2,048/2,048** stored results and input words match; 1,046 original pointers and 1,002 source NULL/fallback choices |
| Original admissions / annotations / new KOperations | **0 / +0 (total 1) / 0**; next WK acceptance pending |

The proof uses the selector's observed truth value for its exact selected
operand. A true conjunction or false disjunction can carry that NULL
implication. An unchecked alternative, opposite edge, different pointer or
later reload cannot. Integer, poison, opaque and cyclic origins keep their
existing refusals. Nullability only requires the chosen arm for a constant
selector; origin accounting remains separate. This adds source address
evidence, never optimization assumptions or executable guards.

The read-only source analysis reuses the canonical linked IR in place; it
is not a whole-image compilation/admission batch. The seven new formals are
`__gup_longterm_locked:4`, `restrict_unbound_cpumask:1`,
`setup_arch_pebs_sample_data:1`, `setup_pebs_adaptive_sample_data:1`,
`setup_pebs_fixed_sample_data:1`, `sha256_finup_2x_sequential:0` and
`sysctl_head_grab:0`. Their WK115821 unresolved callees remain in
`affected-wk-rows.json.gz`. An added contract can expose further actual
caller refusals; these candidates are not projected admissions.

The only field change is `psmouse.protocol`: its second store gains source
nonzero-address evidence. Unknown writers and construction/publication
remain unresolved. Scalar authority tables are byte-identical; pointer-site
observations change, while permissions do not. Unknown writer sites remain
99,336 and unresolved destination sites 41,239. Zone CPU allocations and
ring descriptor/info/data facts are exact unchanged, including their actual
NULL initializers. No linked/deleted phase or read-side fact is promoted.

The C fixture retains an actual pointer `select` after
`mem2reg,simplifycfg`; before/after source readers infer zero/one arguments.
The compiler emits one checked non-null reader tag alongside its existing
fixture `arg:untrusted` role. Both versions actually admit at 94 processed
instructions and seven total/peak states: primitive probe reads already
permit the baseline body. Their executable disassembly and relocations are
identical; BTF carries the additional caller obligation. An initial controller assertion expecting baseline
refusal was wrong; its complete successful output is retained and no
admission gain is claimed. The typed load-only control separately admits a
matching nullable-field-or-task fallback and rejects the same selection
with an incompatible pointee. NULL, scalar, wrong-space, interior,
probe-only forwarding, read-only writer and callback/freplace controls
retain their expected refusals. Legacy probe compatibility cases remain
admitted and are never executed.

The fixture keeps a volatile pointer store/reload and produces different
initialized data on its actual NULL path. The C++ wrapper independently
checks each selected result and compares the complete native/eBPF CSV
streams. Native Linux and the candidate boot separately under KVM. No
original kernel writer, task field, zone or ring entry executes. Verifier
budgets and kernel code are unchanged.

Raw: `results/u-selected-pointer-checks-20261012/`, compressed commands,
complete serial/guest outputs, verifier logs, host controls, before/after
source and writer tables, compiler sources, objects and input words.
Run: [selected-pointer-20261012.py](selected-pointer-20261012.py).
Compiler consumers use the frozen U snapshot with the shared proof overlaid;
baseline readers are the preceding NULL-join tools. Candidate image
`537ff7025036` and separate canonical native image `b068d04e3e74` are reused
in place. Full identities are in the CSV. No canonical IR, BTF or image is
copied.

The completed containing hub check `650042803be3` still reports six-hub
delta 0/0/0 on image `9534c876d19e`; it predates this rule and does not
measure these seven formals. Sole full WK163930 remains active. Zone/ring
NULL failures, publication/lifetime proofs, remaining loop termination and
the post-native-set BusyBox ranking remain open.

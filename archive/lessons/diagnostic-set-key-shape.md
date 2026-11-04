# A scalar lookup in tuple keys produced a false negative

A diagnostic can deny that a transformation affected an instruction merely because it compares the wrong key shape. The resulting explanation can send compiler work in the wrong direction.

## What happened

On 2026-09-18 [commit f44532ec](https://github.com/eunomia-bpf/ebpfos/commit/f44532ec) withdrew a claim that widened pointer-cast selection missed instruction 134051. The test compared an integer with a set of (index, register) tuples and was always false. Correct comparison found 7,716 added casts, including that site. The correction explicitly left the semantic suitability of those casts open; the new count was no authority or stock-admission proof.

The withdrawn diagnosis came first, in [be8616f4 at 19:40:48 UTC](https://github.com/eunomia-bpf/ebpfos/commit/be8616f40a222d0d5d87230260e5ba9cca9f23ec). It reported selection growing from 4,933 to 12,649 casts, with 7,716 additions and no removals, yet concluded that the byte-store site remained unselected because the pointer class had been lost. [f44532ec at 20:01:40 UTC](https://github.com/eunomia-bpf/ebpfos/commit/f44532ecfd741a7c8d9c312312ce5d2711d42b95) corrected that conclusion: the queried site and neighbors 134054, 134057 and 134060 were among the additions. These counts and register states are attributed to the contemporary correction, not independently reproduced measurements. Both commits change only the TODO; neither supplies a committed diagnostic script, result table or new guest-load witness.

The correction describes an offline reconstruction of the shipped request with its two-instruction arena binder removed; it does not change the owned packer. In that reconstruction, instruction 134051 has R0 and R1 classified MPV and R4 PLAIN. That is evidence against the original claim of lost classification at this site, not proof that every MPV is an arena address. See the separate [instruction-coordinate lesson](instruction-coordinate-domains.md) for the binder's numbering effect. The evidence and reconstruction scope are stated in [f44532ec](https://github.com/eunomia-bpf/ebpfos/commit/f44532ecfd741a7c8d9c312312ce5d2711d42b95).

## Root cause

The observer queried a different domain from the measured set; the transformation did run at the questioned site.

The [actual selector at f44532ec](https://github.com/eunomia-bpf/ebpfos/blob/f44532ecfd741a7c8d9c312312ce5d2711d42b95/tools/component-gen/target_upstream_jit_request.py) declares `arena_pointer_load_casts` as returning a list of `(instruction index, register)` pairs. It inserts and tests both fields in its `seen` set and returns sorted pairs. The insertion consumer unpacks both fields: the register identifies the operand receiving the cast, while the index identifies where to insert it. Thus a scalar membership test asks a different question from the API's actual selection question. This source inspection confirms the key contract; it does not reconstruct the uncommitted widened selector or establish the reported totals independently.

## Options and trade-offs

A quick membership check is cheap but needs the real key type. Recomputing the exact emitted set and preserving index/register fields costs modest report effort and diagnoses this observed bug. Shipping every newly selected cast risks changing Linux addresses and verifier meaning. Today’s faithful LLVM path must establish source semantics independently of a positive membership test; no performance was measured.

For an exact operand query, use the complete pair. For an instruction-only query, deliberately project the pairs onto their index field, keeping the register information available for inspection. This is a proposed diagnostic repair inferred from the API, not a newly executed control. It costs little and preserves source semantics because it changes observation only. Changing the production selector to classify ordinary map values as arena addresses is a separate compiler change, with Linux-address fidelity and stock-verifier obligations covered in [address representation substitution](address-representation-substitution.md). A positive selector result alone gives neither permission for that change nor a performance result.

## Decision and rule location

[AGENTS.md honest evidence](../../AGENTS.md), [design Measurement/P4](../../docs/design.md), [address representation substitution](address-representation-substitution.md). The diagnostic bug was corrected; broad arena casting is retired.

## Notice it early

Use a known-present key as a positive control and print the exact tuple for the questioned site. Separate “selected” from “sound”. Retain a known-present pair and its instruction-only projection when producing the next diagnostic, and cite the exact query shape alongside the answer. These are early checks derived from the observed mismatch, not additional publication gates.

# Priority pointer obligations: source checks and layouts

The scoped source review finds no sound immediate non-null field promotion
for `_prb_read_valid`. Its NULL tests cover optional outputs and `get_data()`
results, not `desc_ring.descs` or `infos`. The actual dynamic ring initializer
contains NULL pointer fields. The static ring initializer points at its real
arrays. `prb_init` writes its descriptor/info formals without a source NULL
check or non-null formal contract. `setup_log_buf` checks both allocation
results, calls the constructor, then publishes the dynamic ring through `prb`.
That ordering is real source evidence, but it does not certify every writer
and independently verified reader's publication state.

Existing selected tables correctly report, for each descriptor/info field,
two initializers including one NULL, and a maybe-NULL constructor writer.
Their 97/6 unknown-writer counts are conservative unresolved-site counts in
the selected modules, not counts of descriptor-writing functions. A non-null
field annotation would disregard the actual construction state. The remaining
compiler work needs checked constructor arguments, complete initialization
before every publication/escape, and a reader contract preserving that state
through subsequent writes. Array bounds and allocation/lifetime facts remain
separate obligations. No annotation, source guard or read promotion is added.

Zone has an additional source/image declaration discrepancy. Its complete
recursive source parameter graph reaches a 168-byte, 18-member `struct file`
including the retired `f_ebpfos_route` field at byte 160. Both current queried
images have 160-byte, 17-member `struct file`; kernel commit `29b9b93fd`
removed that coexistence field. The canonical BTF describes the source graph;
the V buffer image and fixture-free WK image do not.
[CSV extract](priority-memory-obligations-20261012.csv).

This is a genuine declaration difference. Matching only the outer zone's
name/size would hide it. The existing read-only object rule already checks
embedded layouts and each loaded object's accessed layout while excluding
unused pointer target offsets. That narrower checked use walk does not supply
a trusted writable zone producer, its scalar index bounds, or live/non-null
CPU statistics storage. Writer contract emission and field promotion remain
withheld until those obligations are checked. No comparator or verifier check
was relaxed.

[WK's containing hub check](../../archive/history/wk-runs/wk-hubs-20261012T115225993660Z.md)
continues to compile both cores and reject nullable zone formal memory and
nullable ring descriptor arithmetic, with six-hub 0/0/0. This source review
has no new compiler admission or KVM execution claim. The later [containing `f4cc0ca299b0` check](../../archive/history/wk-runs/wk-hubs-20261012T130923081084Z.md) uses fixture-free image `5685a9928bbe` and confirms the same fixed six-hub delta 0/0/0 and the same two core refusals. It does not rerun the
whole image or change canonical inputs. Annotations added **0**, U total **1**.

Raw: `results/u-required-native-arguments-20261012/`, compressed diagnostic
program sources, three signature queries and two recursive layout comparisons.
Inputs are the existing selected zone source/refinement and selected ring
writer/initializer units, canonical BTF in place,
`.build/v-buffer-contract-20261012/image/vmlinux` and
`.build/wk-typed-store-e538a77cc/image/vmlinux`. Native FUNC/type IDs and actual
member discrepancies are retained in the query logs; these are host layout
checks, not pointer provenance or execution proofs. The empty selected
`rational_best_approximation` extraction from
`results/u-euclidean-loops-20261012/` found no configured definition and
supplied no Euclidean-rule candidate or execution. The follow-up selected
`iter_div_u64_rem` instead; its actual scoped compiler/KVM result is recorded
in [the mixed-width subtraction report](mixed-subtraction-20261012.md).

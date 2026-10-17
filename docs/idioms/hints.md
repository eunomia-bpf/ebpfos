# Generated field invariants

Field invariants are generated build metadata, not a hand-written catalogue.
The compiler records the exact image BTF type, declaring field and offset,
property, source, observed writers and unresolved writers. For the same field
and property, use these sources in order:

1. Whole-image writer inference, including initialization, bulk writes,
   assembly, aliases and construction/publication/deletion phases.
2. Existing annotations and executable conditions in unmodified Linux:
   address-space/RCU/count annotations, lock assertions and source guards.
3. Proposals from an agent or tool for fields still unresolved.

A proposal supplies an obligation. It does not supply a proof. Every writer
must satisfy the property, including atomic and bulk writers and instructions
that bypass C stores. Initialization and publication must satisfy the applicable
phase. Replacing a writer or layout must preserve those checks. Only then may
a read use the invariant. No hint can add write authority: each function keeps
its own exact source write set under the [memory model](memory-model.md).

A writer census with `--pointer-table` and `--nullability` automatically emits
`NULLABILITY.hints.tsv`; `--field-hints OUTPUT` selects another output path. Source numbers are1/2/3 above;
records identify their evidence and pending obligation. `writer_graph_closed`
means the source census is closed, not that L1 has checked the writes or phases.
`read_promotion=0` forbids using the record to strengthen a read. An extracted
module without every image writer cannot establish whole-image closure.

Current inference exports nonzero-pointer address candidates from the existing
writer census, and unsigned representation bounds from actual integer writes:
constants, narrower representations, zero extensions, masks, unsigned remainder,
logical right shifts and grounded joins. Incoming optimization assumptions are
excluded. Unknown writers, partial fields and arithmetic updates that do not
describe the new stored value prevent a bound. Pointer candidates still need
independent pointee, lifetime and phase checks. No general after-initialization
phase proof is implemented by this output.

The writer census also emits `HINTS.writers.tsv` (or `--writer-bounds PATH`),
`PATH.fields.tsv` and `PATH.unknown.tsv`. These record each described integer
write and initializer, the combination of observed writers of each declaring
field, and every unresolved effect with its source function/instruction and
affected domain. The unresolved-effect ledger reconciles the all-field and
scalar-field counts; it does not guess a smaller alias set. A missing bound remains missing
even if another writer stores a small constant. Initializers participate in
the maximum. These are writer evidence, not additional accepted field hints.

Executable source branches can bound the exact stored SSA value on a
dominating edge. Signed and unsigned comparisons, conjunctions that are true,
disjunctions that are false and BPF identity intrinsics retain their actual
conditions. PHI inputs use their own predecessor edges. A warning that
continues, a comparison of another value, range metadata or an optimizer
assumption supplies no such evidence. The analysis keeps modular arithmetic
and unknown cycles unresolved. Neither these bounds nor the Linux qualifiers
authorize a read until every writer and the applicable phases are checked.

The current annotation harvester retains exact `__percpu` and `__rcu` type tags
on the field pointer’s immediate pointee. It excludes qualifiers beyond another
pointer indirection instead of flattening their meaning onto the outer field.
An image `nonnull` store contract is source3, rather than a Linux source fact.
The one existing current-task contract remains checked by L1 and by compiler
initializer binding. Counted-array and lock-assertion extraction remain open.
A WARN_ON diagnostic alone establishes no invariant; only an actual source edge
that excludes the invalid value can establish its condition. Unknown native
writers and missing phase proofs remain unresolved.

The [first generated batch and counts](../../experiments/u-imports/generated-field-hints-20261017/analysis.md)
retains all writer checks and enables no stronger reads. It adds no annotations
or runtime instructions. Future consumers must discharge the recorded writer
and phase obligations before using these records on a hot read path.

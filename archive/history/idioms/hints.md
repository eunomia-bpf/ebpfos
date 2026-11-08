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

Value evidence includes decoded memory-destination MOVs and existing direct
per-CPU stores, using the decoder's actual store width. Constants are truncated
to those written bits; a bound on a wider unknown value is capped by that
width. Atomic exchange stores its operand. Atomic AND and unsigned minimum
bound the new word independently of the old word; their operand is not the
literal stored result. Other atomic updates need a separate old-value
invariant and remain unresolved. This preserves bytewise summaries: an atomic
minimum with256 can store127, so its mask/limit cannot be treated as an exact
constant with a zero low byte. No atomic ordering, volatility, CPU selection,
instruction or existing field authority is changed. The [new-value batch](../../archive/experiments/u-imports/stored-value-bounds-20261017/analysis.md)
resolves125 writer observations and26 field-value obligations, with every
alias, initialization and phase obligation still open and no stronger reads.

The writer census also emits `HINTS.writers.tsv` (or `--writer-bounds PATH`),
`PATH.fields.tsv` and `PATH.unknown.tsv`. These record each described integer
write and initializer, the combination of observed writers of each declaring
field, and every unresolved effect with its source function/instruction and
affected domain. The unresolved-effect ledger reconciles the all-field and
scalar-field counts; it does not guess a smaller alias set. When the checked
source storage matcher can name a possible field but cannot prove its CPU
instance or loaded destination, retain that writer with its unresolved-storage
obligation. Its value observation cannot close the graph or promote a read;
NULL removals and integer-form replacements must remain visible in the ledger. A missing bound remains missing
even if another writer stores a small constant. Initializers participate in
the maximum. These are writer evidence, not additional accepted field hints.
Direct stack writes also remain construction-phase obligations in this ledger;
stock stack verification alone does not separate their source fields from
published instances. [Stack-writer correction/CSV](../../archive/experiments/u-imports/stack-field-writers-20261024/analysis.md).

Opaque call and assembly effects remain writer obligations even when an LLVM
declaration or call carries `memory(none)` or `memory(read)`. An exactly bound,
retained source body, traversed separately, or LLVM's fixed intrinsic definition
can discharge a call's value-write obligation. Mutable intrinsic attributes
cannot override its definition. Assembly additionally needs a complete decoded
instruction proof; its attributes supply none. Lifetime transitions still leave
phase obligations. The field census and pointer-cell inference share this rule;
neither an alias guess nor an optimization attribute closes a writer graph.
The [opaque-writer correction](../../archive/experiments/u-imports/opaque-writer-closure-20261017/analysis.md)
retains5,348 previously omitted obligations across3,571 original functions,
including354 obligations in192 scheduler functions. No stronger read follows.

A [complete-stream value-effect proof](../../archive/experiments/u-imports/assembly-value-effects-20261017/analysis.md)
now distinguishes assembly that cannot assign source bytes. Empty barriers emit
no instruction; ordinary register operations and read-only loads qualify only
after binding the actual constraints, encoding and decoding every instruction.
Memory stores remain unresolved except a fully concrete, decoded locked identity
update of native stack scratch: ADD/SUB/OR/XOR zero or AND all ones, with
fixed RSP-relative bytes inside the native red zone. Unlocked updates can lose
concurrent changes; arbitrary addresses can have MMIO write effects, so neither
qualifies. Semantic prefixes and operand widths remain checked. This
[follow-up](../../archive/experiments/u-imports/atomic-stack-values-20261018/analysis.md)
removes361 obligations in216 bodies without strengthening any read. Calls,
branches, traps, other implicit stack writes, stack-pointer changes and unmodeled
effects remain unresolved. Literal bytes, relocations,
alignment and alternate sections cannot be silently discarded. Unknown operand
bundles remain open even on empty assembly. This emits an
`assembly_preserves_values` effect record, preserves the source and its ordering,
and grants no initialization, lifetime, CPU-state or publication fact. It removes
10,290 false value-writer obligations across3,881 bodies, including793 in265
scheduler functions; all3,812 field graphs remain open and no reads strengthen.

Sequential constructor summaries use the same source-effect discipline.
Every call is inspected even when alias analysis or MemorySSA describes it as
read-only. External declarations and available-externally bodies cannot preserve
a field merely through memory attributes. Before forwarding a saved pointer
cell, intervening calls are rechecked from source; an attributed hidden writer
invalidates that value. LLVM's fixed intrinsic semantics and complete assembly
value-effect proofs remain usable. These summaries describe only the value on
normal source returns, not an initialized/published phase or permission to read.
The [constructor correction](../../archive/experiments/u-imports/construction-source-effects-20261017/analysis.md)
withdraws63 unsupported real summaries and recovers3, retaining all actual writer
observations and write authority. No read is promoted.

Executable source branches can bound the exact stored SSA value on a
dominating edge. Signed and unsigned comparisons, conjunctions that are true,
disjunctions that are false and BPF identity intrinsics retain their actual
conditions. PHI inputs use their own predecessor edges. At stores, unsigned
minimum intrinsics and a select's own condition also bound the selected value;
each select arm uses its own outcome. This additional stored-value evidence
does not strengthen argument contracts. [Whole-image comparison/CSV](../../archive/experiments/u-imports/field-store-clamps-20261024/analysis.md).
Stored arithmetic also propagates operand bounds through non-wrapping unsigned
addition, multiplication and constant shifts/division, AND, zero extension and
truncation. Calculations use the actual integer width and ignore `nuw`/`nsw`;
continuing warnings supply no bound. [Writer comparison/CSV](../../archive/experiments/u-imports/field-write-arithmetic-20261024/analysis.md).
A warning that
continues, a comparison of another value, range metadata or an optimizer
assumption supplies no such evidence. The analysis keeps modular arithmetic
and unknown cycles unresolved. Neither these bounds nor the Linux qualifiers
authorize a read until every writer and the applicable phases are checked.

Integer writer bounds also follow original source calls and returns. Every
caller must satisfy the same numeric bound through an exact prototype and
calling convention; escaped addresses, assembly callers and incomplete graphs
remain open. Result bounds check every reachable source return and exclude
source assembly that could hide a return. Each round uses only previously
grounded facts. No optimizer attribute seeds the inference, and no attribute
is written back. The call/return witnesses are retained in
`PATH.arguments.tsv` (or `--argument-bounds OUTPUT`). A bounded caller does not
remove another writer, initializer or phase obligation from the field graph.
Normal builds retain this evidence when their frozen compiler supports it.

Fixed-size copies, moves and byte fills now participate in this census.
The compiler describes the exact typed destination and every overlapped field;
it records partial fields and rejects ambiguous unions, bitfields, unknown
lengths and spans beyond the described object. Array instances share their
declaring field and overlap shapes, without enumerating every element. A copy
keeps its stored value unproved. A full zero fill records NULL pointer slots;
a nonzero pointer representation remains unproved. These observations add no
store permission or pointee capability.

Nonzero scalar fills account for intermediate byte writes. The field bound
joins per-byte maxima of every writer and initializer instead of taking only
the largest final integer. For example, filling bytes with1 after storing512
can temporarily exceed both final values. Partial/unknown values still block
the bound. `bytewise_bound=1` identifies this conservative field summary.

`PATH.effects.tsv` (or `--writer-effects OUTPUT`) records these bulk effects
and outstanding lifetime transitions. Lifetime begin/end remain unresolved
phase obligations. `llvm.assume` writes no stored bytes; neither its condition
nor its operand bundles supply an invariant. Native/assembly effects and all
initialization/publication/deletion obligations still need checking.

Normal WK builds retain the generated writer, hint and effect records through
the same C++ source-authority invocation. The whole-image path declares its
complete preserved source; scoped paths keep caller graphs open. Frozen tools
without the effect-output interface retain their measured authority-only
profile. Authority is published last, after its associated metadata, so an
interrupted export cannot look complete. None of these records enables reads.

The current annotation harvester retains exact `__percpu` and `__rcu` type tags
on the field pointer’s immediate pointee, including array elements sharing one
declaring field. Array dimensions before the pointer preserve that obligation;
a pointer to an array does not inherit its elements' qualifiers. Flexible-array
element tags grant no extent. It excludes qualifiers beyond another pointer
indirection instead of flattening their meaning onto the outer field.
An image `nonnull` store contract is source3, rather than a Linux source fact.
The one existing current-task contract remains checked by L1 and by compiler
initializer binding. Counted-array and lock-assertion extraction remain open.
A WARN_ON diagnostic alone establishes no invariant; only an actual source edge
that excludes the invalid value can establish its condition. Unknown native
writers and missing phase proofs remain unresolved.

The [first generated batch and counts](../../archive/experiments/u-imports/generated-field-hints-20261017/analysis.md)
retains all writer checks and enables no stronger reads. It adds no annotations
or runtime instructions. Future consumers must discharge the recorded writer
and phase obligations before using these records on a hot read path.

The [qualified/union write-declaration regression batch](../../archive/experiments/u-imports/field-family-authority-20261017/analysis.md)
recovers actual store coordinates without deriving a read fact. Ordinary C
qualifiers may be stripped only for layout evidence of an existing store;
annotated/address-space pointers and return/capability contracts stay strict.
An original integer store inside a union names only its exact byte interval.
L1 retains its union walk and every typed-store check. This is not evidence
that another union alternative is live or that all writers satisfy a hint.
The full source traversal retains every previous declaration, all writer
values and all open phase obligations; no reads are promoted.

Whole-image integer producer proofs now also reach the existing global-call
contract. Before native preparation removes any body, the closed-image source
pass retains an inferred unsigned maximum together with its physical argument
width in `ebpfos.source.unsigned_max`. Source assembly references keep the
corresponding caller graph open. Extraction preserves this compiler metadata;
final BTF emission describes supported 32/64-bit integer parameters with the
existing `arg:max:N` contract. L1 checks every remaining BPF caller and uses the
maximum when checking the callee independently. No LLVM range assumption or
instruction is added to the source body. Wider maxima, changed widths, logical
record arguments and incompatible descriptions remain unsupported.

This checks producers used by the field-writer analysis. A bounded argument
still cannot establish a field bound when another writer stores a larger
value, or initialization, unknown effects or lifetime phases remain open.
The [producer-contract batch](../../archive/experiments/u-imports/inferred-bound-contracts-20261017/analysis.md)
therefore enables no field-read promotion. Its load-only reachability callers
retain their existing explicit precondition guards; they are never activation
adapters or executed source paths.

Stored callback descriptions may retain a nominal forward enum when no enum
value is embedded in that pointer slot. The real kernel allocation still
requires its complete enclosing record and persistent VAR; direct enum data
and actual call ABIs remain complete checks. This [storage batch](../../archive/experiments/u-imports/field-storage-layout-20261017/analysis.md)
removes181 layout stops and links32 new names through the common framework.
It derives no field invariant: every writer, initializer and phase must still
satisfy the property before a read can assume it.

Constructor evidence now requires a retained definition and a closed source
normal-return graph before a last-store value is retained. An assembly return,
jump or unknown stack/control effect cannot be repaired by a later LLVM store.
The common proof conservatively rejects unbounded assembly writes too: they
may alter a return slot without changing RSP. Numeric producer summaries use
the same assembly requirement, retaining proved barriers/register instructions.
The [control-flow batch](../../archive/experiments/u-imports/field-return-control-20261017/analysis.md)
withdraws52 unsupported field values and3 mapped values, recovers173 numeric
results/2 formals, and promotes no reads. Every writer and phase obligation
remains; an enumerated normal return is not object initialization or stability.

The [symbolic-data effect proof](../../archive/experiments/u-imports/symbolic-field-effects-20261017/analysis.md)
checks the trailing 32/64-bit operand's MC fixup layout and exact decoded opcode
before accepting a symbolic read/address instruction for source effects.
Concrete binding still rejects unresolved symbols; literal/layout/control/store
refusals remain. This discharges2,503 false writer obligations/restores14
sequential values without changing any writer, authority, field qualifier or
read fact. Current-task/list initialization, every writer, alias/lifetime and
publication/replacement remain separate obligations; inferred hints still0.

The [pointer-word writer batch](../../archive/experiments/u-imports/pointer-word-evidence-20261017/analysis.md)
traces unchanged native-width integer representations back to their pointer
operands, including grounded select/PHI joins. Every alternative must remain
exact; arithmetic, truncation, reloads, freeze and other address spaces refuse.
This recovers source-value classification at nine CPU-storage coordinates in
eight Linux bodies, including `__switch_to`'s `current_task` store. No recovered
value has the missing source NULL proof. Every destination and scalar permission
is unchanged; initialization, all writers, CPU selection and publication still
need checks. Hints remain inference0/Linux213/proposal1; read promotions0.

The [CPU writer-root batch](../../archive/experiments/u-imports/cpu-writer-roots-20261017/analysis.md)
uses existing immediate per-CPU pointer annotations to retain the template role
of loaded fields and formals when analyzing GS stores. Ordinary record types
and qualifiers on deeper pointers supply no such role. A declaration-only
check would discard valid VM-stat permissions; the annotation-aware rule keeps
every existing permission while fixing the plain-pointer regression. Actual
CPU selection, stored-value type, bounds and lifetime checks remain separate.
The hint counts and every field value stay unchanged; reads are not promoted.

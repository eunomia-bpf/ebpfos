# Kernel idiom and closure census

## Source atomic retries

`memory_loops.cpp` runs `atomic_retry_updates.h` over every function before
O2. A source `atomic_t` object with matching one-word layout may recover its
32-bit SC strong-CAS OR retry as ordinary volatile `atomicrmw or`. The initial
read and entry compiler barriers remain; the returned value is the winning
old word. Retry effects, unrelated aggregate uses, incompatible ordering and
unknown memory domains refuse. Permissions and bounds still belong to the
verifier. [Product controls and CSVs](../../../archive/experiments/u-imports/atomic-retry-20261011.md).

## Checked whole-function loops

`ebpfos-checked-loop-backedges` preserves concrete source-derived bounds and
checks remaining natural backedges with stock `may_goto`. An unproved escape
terminates through the image's existing UD2 binding. Source exits and PHIs
stay in the same function; no saved iteration state or split callback is
introduced. Emit this after source-x86 assembly requirements. A nearby stock
long-jump trampoline keeps distant failure labels exact. The [scheduler group
and isolated cost](../../../archive/experiments/u-imports/scheduler-loops-20261015/analysis.md)
retain proof controls, final KVM loads and the actual measurement limits.
A new failure edge also releases the exact set of live, private numeric
iterators. Forward may/must liveness must agree at the edge; dynamic, escaped,
misaligned or conditional iterator state leaves that edge unresolved. No
source reference or object is released by inference. Identical live sets
share one failure block. The [iterator-exit regression and controls](../../../archive/experiments/u-imports/loop-iterator-exits-20261015/analysis.md)
retain the before/after verifier checks; normal source exits stay unchanged.
At the final boundary, compiler-created `.ksyms` calls also retain their
matching-image native dependency records. Exact native ABI and source pointee
descriptions are required; kernel registration and iterator checks remain
independent. The [scheduler iterator-import regression](../../../archive/experiments/u-imports/compiler-kfunc-imports-20261016/analysis.md)
recovers the module accounting with byte-identical verified objects.

## Anonymous constant storage

The kernel-storage publication check accepts anonymous immutable byte arrays
in either LLVM data-array or zero-aggregate form. Global unnamed-address and
anonymous source descriptions are required; externally initialized data and
named source variables retain their real-storage obligation. The [scheduler
storage comparison](../../../archive/experiments/u-imports/anonymous-zero-storage-20261015/analysis.md)
records five removed error instances and the remaining argument/dependency
checks. No pointer or field fact comes from this constant representation.

## Typed field authority

Ordinary kernel structure storage uses the record ID shared by pointer
prototypes. `native_set/global_storage_views.h` resolves typedef-only VAR
aliases to that record without changing the allocation or record. Qualifiers,
type tags, declaration contracts and excluded address spaces remain intact.
Write declarations are generated against the selected image's actual storage
ID. The [scheduler alias group](../../../archive/experiments/u-imports/storage-aliases-20261015/analysis.md)
checks every affected retained load object and preserves native function types.

`btf_object_layout.h` also compares fixed C array dimensions in their Clang
subrange-list, nested-debug and coalesced BTF forms. Checked multiplication
preserves the complete extent; the leaf comparison retains element types,
qualifiers and checked pointer contracts. Unknown dimensions and overflowing
counts refuse, while existing single-dimension empty/flexible rules remain.
The [scheduler array storage check](../../../archive/experiments/u-imports/array-storage-20261015/analysis.md)
records removed layout errors separately from later callee binding failures.

`field_write_table.cpp` emits named source write sets and conservative
whole-image pointer-field facts. `field_authority.c` binds those names to the
final libbpf `func_info` order before `BPF_PROG_LOAD`; callees do not inherit
another function's rows. The caller supplies program BTF and the final records
from a libbpf prepare-load callback. Eight host ownership-binding controls and
the focused KVM matrix are recorded in the [landing report](../../../archive/experiments/u-imports/typed-store-landing-20261010.md).
Unproved fields remain nullable. No safety-proof annotation or non-null read
promotion is currently enabled; [the memory model](../../../docs/idioms/memory-model.md)
owns the remaining construction/publication obligation.

Split array-address and element-address GEPs use the same source write set
as a combined array GEP. The source array must match an actual native BTF
array at the bound object offset, including its element layout and count.
The load table enumerates its valid fields; executable index bounds remain
the verifier's obligation. This adds no all-writer pointer or nullability
fact. Unknown scalar stepping, oversized arrays and partial pointer cells
retain their refusals. [Scheduler regression and controls](../../../archive/experiments/u-imports/scheduler-array-writes-20261015/analysis.md).

Unlocked source bit updates use the existing MC decoder to identify their
actual scalar word writes before instruction lowering. Register indices
select signed bit-string words; immediate indices wrap within the current
word. Only valid scalar words of the bound native object are declared,
using its fixed integer-array extent where present. Pointer cells, unions,
extra instructions and incompatible operand types gain no authority.
Pointer facts, runtime bounds and instruction lowering stay unchanged.
[Complete scheduler source group](../../../archive/experiments/u-imports/scheduler-bit-writes-20261015/analysis.md).

For fixed-size source `memcpy`/`memmove` and literal-zero `memset`,
`bulk_write_region.h` describes exactly the written representation, including
adjacent scalar fields and padding. An existing integer IR store may also
cover one complete scalar tail field and that record's trailing padding;
uniquely containing subobjects must establish that exact span. Isolated
padding stores and ordinary crossed fields receive no new authority. The
load table retains old entries and adds the applicable BPF-width partitions.
Every overlapped pointer must be a complete slot; pointer-bearing unions,
partial pointers and unknown extents receive no new entries. No pointer,
nullability or lifetime fact follows, and executable IR stays unchanged.
The verifier still checks member access, stored values and lifetime. The
[copy comparison](../../../archive/experiments/u-imports/bulk-write-authority-20261017/analysis.md)
records the remaining member-width rejection after source authority succeeds.
The [earlier zero-fill comparison](../../../archive/experiments/u-imports/scheduler-zero-writes-20261015/analysis.md)
remains separate.

```sh
python3 tools/componentizer/idioms/test_zero_fill_write_table.py \
  --before .build/u-scheduler-zero-writes-20261015/field-before \
  --after .build/u-scheduler-zero-writes-20261015/field-production \
  --out results/u-zero-fill-controls
```

## Post-LTO parameter declarations

`debug_parameters.h` supplies nominal source-BTF parameter types to the write
analysis when LTO removes constant parameters or the image lacks a FUNC BTF
record. Require direct, expression-free `dbg.value` origins in the function's
own scope, complete and ordered for every surviving formal, agreeing with
the original debug subroutine types. Use the existing source prototype when
present; otherwise match complete struct/array layouts and integer widths
and signedness against saved BTF. Distinct matching object layouts are
ambiguous; equivalent integer spellings supply no nominal object authority.
Void-return, nonvariadic functions are the supported subset. Missing/conflicting
origins, changed layouts, unions/bitfields and deep recursive types stay
unresolved. This creates no ABI adapter, pointer bounds or verifier trust.

`write_contract --global NAME --header FILE` emits a test declaration from
the actual initialized source global and libbpf's BTF type printer. In global
storage agreement only, an untouched union may keep its original extent;
the access analysis still refuses writes requiring a union interpretation.
Aggregate result-buffer checks retain their stricter structural agreement.

```sh
python3 tools/componentizer/idioms/test_debug_parameters.py \
  --tool .build/u-key-erasure-closures/write-contract
```

Thirteen controls check missing prototypes, eliminated formals, refusal
cases and global layouts. The [key-erasure closure](../../../archive/experiments/u-imports/KEY-ERASURE-CLOSURES.md)
adds stock admission and separate native/BPF four-vCPU KVM comparisons.

## Source bitfield write declarations

`write_contract.cpp` uses `bitfield_writes.h` to declare complete source-BTF
integer bitfields changed by an original masked storage update. The old value
must be current for that exact storage; inserted bits must leave the kept
region unchanged. The bit range and physical store range are recorded
separately in `ebpfos.source.write.bitfields` and optional `--bits-report` TSV.
No instructions or permissions are produced by this analysis. Ordinary LLVM
inlining preserves the original declaration on cloned writes.

```sh
python3 tools/componentizer/idioms/test_bitfield_writes.py \
  --tool .build/u-masked-write-closures/write-contract
```

Twelve host controls include real C bitfield assignments, aliased reloads,
partial-field/neighbor refusals and intervening-write exclusions.
The [ALPS closure pilot](../../../archive/experiments/u-imports/MASKED-WRITE-CLOSURES.md)
adds stock admission and separate native/BPF four-vCPU KVM differential tests.
Shared packed-field synchronization and write authority remain unproved.

## Full hardware barriers

`hardware_fences.cpp` supplies `ebpfos-hardware-fences` (early x86 MC
decoding of full barriers into system SC LLVM fences) and `ebpfos-bpf-fences`
(late target emission, after IR optimization). A system SC fence emits an
initialized private four-byte stack exchange with empty full memory clobbers
on both sides. The fetching exchange remains even if its result dies;
no barrier is removed. The stock verifier checks the scratch allocation.
Incompatible synchronization/memory attributes are widened through callers.
Other accesses, `lfence`/`sfence`, weaker and single-thread fences stay explicit.
No function-name rule, native import, verifier change or bytecode rewriting is
used. Cross-architecture JIT ordering remains outside the x86 pilot.

`test_hardware_fences.py --plugin PASS.so --out RESULTS` checks 200,000 host
paired states, eleven exclusions, four retained fence forms, target opcode
bytes, the plain-fence backend failure and idempotence. The
[ordered RCU counter closure](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-FENCES.md)
adds 2,048 paired KVM states and exact-object canonical admission with both
original exports named. The smaller SRCU enter/exit group still requires
current-CPU storage; this is not a completed read-side protection pilot.

## Read-only memory inputs

`btf_type_pass.cpp` uses stock `arg:untrusted` for source void/primitive
arguments proved read-only and non-escaping by LLVM. The contract supplies
fault-safe reads without pointer trust, native identity or known memory extent.
Observed addresses and NULL checks remain. Const spelling alone is insufficient;
writes, address escapes and explicit type contracts keep their existing rules.
`test_btf_readonly_memory.py` checks contracts and unchanged executable bytes.

Read-only scalar field accesses through records and unions use the same generic
memory contract when a native record contract is unavailable. Their physical
pointee is void; the original source signature remains available for component
linking. Native contracts that already match remain intact. Pointer-valued loads,
writes, escapes and explicit type annotations exclude this profile.
Volatile integer reads use the same contract after checking every derived-address
use, since LLVM omits readonly attributes for volatile accesses. The analysis
requires an integer load and excludes stores, writing atomics, pointer-valued
loads, escapes and unknown or interposable callees. Load instructions and their
volatile flags remain unchanged.
`test_btf_readonly_records.py` checks source-layout compatibility after lowering,
NULL guards, field/union reads, exclusions and unchanged executable bytes.

A record writer may pass an exact source record or subobject to an ordinary
reader, including a const view, while retaining its complete writable extent.
The reader's available body must have a closed read graph; extracted declarations
need the retained read profile and matching logical source prototype. The call
contributes no write, and member qualifiers and ownership annotations still match.
`test_required_writer_declarations.py` covers both reader and writer forwarding.

Readers returning an incoming or mixed pointer view carry its input address bits
in the existing caller-owned argument record, including small signatures. Every
read is checked by an ordinary compiled reader; the result supplies bits without
memory authority. Preparation retains a separate `read-result` requirement and
the logical source prototype across extracted declarations. Available bodies are
rechecked, including uses of called readers' returned views. Pointer optimizer
facts are dropped when converting an input to an integer; special memory calling
conventions, writes, atomics, escapes and annotated source types stay excluded.
`test_address_value_arguments.py` checks both module orders and extraction.

Pointer-derived integer indices into the same closed read graph also use these
address words. The index retains its source arithmetic, including negative
offsets and narrow integer operations; each resulting read is checked separately.
Loaded address words keep their existing input interface. Preparation retains
the reader requirement across extraction, and lowering rechecks available bodies
before changing callee interfaces. Already packed argument records retain their
memory interface on repeated lowering. Indexed writes, atomics, escapes, unknown
calls and unrelated tagged bases stay excluded. The address and read-chain tests
cover these cases; WK measures whole-image admissions.

Global addresses may also be stored in complete, unannotated signed or unsigned
64-bit integer cells. The read pass retains the cell load, decoding arithmetic
and volatile observations, and checks every read reached through its closed
address graph. It supplies no pointee extent or writable capability. Narrow or
annotated cells, writes, escapes, unknown calls and atomic accesses stay excluded.
`test_btf_readonly_chains.py` covers both pointer and integer global cells.

Ordinary source integer inputs can also calculate read addresses. They retain
their scalar interface and numeric operations, including signed widening and
32-bit arithmetic. Every contributing input must have an unannotated integer
source type and a closed use graph; pointer conversions, loaded words, writes,
atomics, escapes and unknown calls keep their existing obligations. The pass
checks each reconstructed-address read through the same ordinary readers,
preserving width, alignment, volatility and barriers. The read-chain regression
and existing generic read control cover this rule; WK measures admissions.

Writable byte ranges also include pointer recurrences with a proven maximum
loop count. The analysis bounds every backedge from the exact header pointer,
then includes all accesses and returned views in the required input extent.
It preserves branches, pointer increments, volatile stores and barriers, and
adds no LLVM non-null fact. Unknown counts, negative accesses, foreign bases
and escaping cursors stay excluded. Returned views keep their existing result
ABI and its stock-verifier obligations. The byte-writer test and existing
generic output control cover the rule; WK measures admissions.

Whole-image preparation uses `cursor_result_offsets.h` for closed direct-call
writers whose every returned pointer is a bounded view of one input buffer.
The physical result is its byte offset, computed from the original indices,
branches and loop PHIs; callers reconstruct the same pointer from their actual
buffer. Source prototypes and memory operations remain intact. Linking checks
the return convention, including its input index. No callee result range is
assumed at callers; unknown, NULL and foreign results remain unsupported.
`test_cursor_result_offsets.py` and the existing output control cover the rule.

## Wide integer arithmetic

`wide_integer.cpp` supplies `ebpfos-wide-integers`, run after optimization.
It lowers scalar 128-bit products and variable left/logical-right/arithmetic-right
shifts into 64-bit words, preserving carries and every defined source count.
It emits no runtime helpers and changes no memory accesses or verifier rules.
`test_wide_integer.py` checks both words against native IR and exact arithmetic.

## Unsigned pointer clipping

`user_pointer_clamp.cpp` provides `ebpfos-user-pointer-clamp`. LLVM operand
constraints and LLVM MC identify an x86-64 `CMP64rr` followed by `CMOV64rr`
with the unsigned-above condition, the same tied destination and one limit.
The emitted unsigned comparison and select retain the source address bits,
including equality. Pointer/integer conversions reproduce those bits; they
do not establish memory provenance, a user-memory kind or fault handling.
Other conditions, widths, address spaces, memory clobbers, side effects and
additional instructions remain unchanged. No function-name rule is used.

`test_user_pointer_clamp.py --plugin PASS.so --out RESULTS` compares original
x86 assembly with lowered IR and the scalar formula on 263,588 host inputs,
with nine exclusion controls and repeat-pass checks. These tests do not
dereference the resulting addresses. The
[user-memory attempt](../../../experiments/v-verifier/TYPE-CLOSURE-USER-MEMORY.md)
applies the pass to original `_copy_from_user`; its remaining fault and
runtime operations prevent BPF emission, so no stock/KVM claim is made.

## Scheduling-call SSA liveness

`wait_liveness.cpp` is the read-only LLVM18 module pass
`ebpfos-wait-liveness`; set `EBPFOS_WAIT_LIVENESS_OUT` to its JSON output.
It records syntactic local SSA values live across sixteen selected declared
scheduling APIs, with PHI uses on predecessor edges and loop-definition kills.
Call results are future state, recorded separately from pre-call live values.
Dominating allocas and partial debug names are observations, not memory
liveness or relocatable handles. Cleared debug locations are ignored.
Constants/globals, unknown indirect/transitive waits and opaque assembly are
outside this caller-local inventory. No code, permission, restart ABI,
quiescence certificate or admission is produced. The report/orchestrator and
thirteen controls are `experiments/m2-busybox-set/wait_liveness.py` and
`test_wait_liveness.py`; see
[WAIT-CONTINUATIONS.md](../../../experiments/m2-busybox-set/WAIT-CONTINUATIONS.md).

The optional read-only `ebpfos-wait-caller-liveness` pass follows known
reverse direct-call paths to the same scheduling APIs, then records local SSA
state at helper calls in the named caller selection. Set `EBPFOS_WAIT_CALLERS`
to a newline-delimited file of original function names. Aliases and recursive
paths are handled; a shortest witness ends at an API. Indirect calls, callback
tables, assembly and missing bodies are not resolved. This is possible source
reachability, not sleep permission or a restart certificate. The orchestration
and report are `wait_callers.py` and
[WAIT-CALLERS.md](../../../experiments/m2-busybox-set/WAIT-CALLERS.md).
Six additional host controls cover nested caller values/results, alias paths,
recursive witnesses, unresolved calls and selection scope; nineteen controls
now cover both census modes. The original direct-only JSON stays unchanged.

## Wait registration operands

`wait_effects.cpp` provides the read-only LLVM18 pass `ebpfos-wait-effects`;
set `EBPFOS_WAIT_EFFECTS_OUT` to its JSON destination. Thirteen wait/swait API
names supply registration-candidate/cleanup roles with head/entry arguments.
Same-function cast-stripped operand equality and CFG dominance/postdominance
are observations, not temporal registration identity, inverse effects,
lifetime, complete cleanup or a restart/drain proof. Alloca base hints grant
no authority. The orchestration/report and eight controls are
`wait_effects.py` / `test_wait_effects.py`; see
[WAIT-EFFECTS.md](../../../experiments/m2-busybox-set/WAIT-EFFECTS.md).

## Known inline owners

`inline_owners.cpp` is a read-only LLVM18 module pass. It records every level
of surviving instruction inline-location chains by distinct DISubprogram
identity, then associates each source with its containing LLVM functions.
Same-named static functions are not merged. Debug-only intrinsics are excluded;
missing locations and inconsistent outer scopes are reported. Original IR
attribution is not complete compiler lineage, live-frame discovery, later BPF
inlining, admission or an executed-call measurement. No code is produced.

```sh
python3 experiments/m2-busybox-set/inline-owners.py \
  --out results/m2-inline-owners-20261007 \
  --structure /path/to/recorded/structure.json --publish
python3 -m unittest discover -s archive/experiments/m2-busybox-set \
  -p 'test_inline_owners.py'
```

Pipeline: `ebpfos-inline-owner-census`; output: `EBPFOS_INLINE_OWNERS_OUT`.
[INLINE-OWNERS.md](../../../experiments/m2-busybox-set/INLINE-OWNERS.md) reports
the canonical observations and their switching obligations. Python only
invokes the pass and joins its structured output with source-object groups.

## Closure idioms

`census.cpp` is a read-only LLVM18 module pass. It measures the original
matching-image IR and returns `PreservedAnalyses::all()`. It generates JSON
measurements, never code, imports, permissions or runtime entries.

```sh
python3 experiments/m2-busybox-set/idiom-census.py \
  --outcomes-archive results/m2-unified-e8e-5bc8-20261006.tar.gz \
  --out results/m2-closure-census-20261006 --publish
python3 tools/componentizer/idioms/test_census.py \
  --plugin .build/m2-idiom-census/census.so
python3 experiments/m2-busybox-set/test_idiom_census.py
```

Python builds/invokes the pass and renders structured measurements. It
neither parses source/IR text nor produces code. The archive above is used
only for historical first-failure diagnostics; its native-coexistence loads
cannot establish end-state closure admission. No retired generator or runtime
is invoked. `--reuse-census` rerenders schema2 measurements.

When a completed end-state admission run exists, supply `--closure-outcomes`
with report JSON: `canonical_cohort` matching the manifest,
`execution_form: "component_closure"`, and `results`. Each component result
records `compiled_source_functions`, `admitted_source_functions`,
`external_native_dependencies` (names), and `unresolved_indirect_calls`
(count). These must come from the actual compiled/verified component in
stock KVM, not a probe or native substitution entry. Source-body membership
catches the observed map-only probe miscounts; external dependency lists
include entry/argument helpers as well as body imports. The report requires
every reachable source body in the same completed component closure result;
independent admissions cannot be combined to infer linking. An omitted
outcome input means no qualifying admission evidence, not measured failure.

Pass inputs:

- `EBPFOS_IDIOM_COHORT`: traced function names, one per line.
- `EBPFOS_IDIOM_NATIVE_SYMBOLS`: matching image symbol TSV, for descriptive
  legacy call-effect classifications only.
- `EBPFOS_IDIOM_OUT`: JSON destination.
- `EBPFOS_IDIOM_WHOLE_KERNEL`: when set, measure idioms in all definitions.
- `EBPFOS_IDIOM_ELF`: optional matching ELF; count defined function symbols
  through LLVM Object APIs, excluding data and text labels.

Invoke with `opt-18 -load-pass-plugin=... -passes=ebpfos-idiom-census`.
Schema2 includes all direct-call edges (cast/alias resolved), unresolved
indirect sites, assembly sites, intrinsic names, ELF function symbols and
per-body idiom sites. File-assembly functions without IR are explicit gaps.

[IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md) defines closure
coverage: the root and every callee must have their own blocking idioms
handled. `native_effect:*` describes callee effects; it is not a design target.
Unresolved indirect targets and missing bodies cannot be covered by an empty
observed idiom set. Conditional idiom coverage does not prove compilation,
linking, contexts or stock admission. Independent native-caller pilots are
history, not end-state evidence.

Fixtures distinguish pointer/value ancestry from predicates and indexes,
stack writes from object/global writes, allocation escape, reference APIs,
lock/IRQ variants, RCU/per-CPU candidates, list/container operations, bounded
loops and parsed assembly constraints. They also check alias resolution,
unknown indirect targets and unchanged normalized IR. Report tests cover
callee blockers, diamonds, cycles, open graphs, descriptive native effects
and rejection of independent historical admission as closure evidence.

## Supplementary indirect-call targets

`call_targets.cpp` is another read-only LLVM18 module pass, invoked by the
milestone runner. It records complete target sets through acyclic PHI/select
values and nonvolatile/non-atomic loads from constant definitive global
initializers at constant offsets (LLVM constant folding). All alternatives
must resolve and match the call's LLVM signature, calling convention and
address space. Unknown, cyclic, null/undefined or mismatched alternatives
leave the site unresolved; so do mutable, interposable and externally
initialized globals. Bounded analysis leaves large flows unresolved.

```sh
python3 experiments/m2-busybox-set/call_targets.py \
  --out results/m2-call-targets-20261007 --publish
python3 tools/componentizer/idioms/test_call_targets.py \
  --plugin .build/m2-idiom-census/call-targets.so
```

The environment variable is `EBPFOS_CALL_TARGETS_OUT`, pipeline name
`ebpfos-call-target-census`. Tests distinguish complete alternatives from
partial sets, immutable table elements from mutable/ordered loads, and check
unchanged normalized IR. `CALL-TARGETS.md` reports every resolved site and
unknown-reason counts. `MILESTONE.md` includes the additional dependency
envelope and retains its underlying names/idioms/shared core in raw JSON.
The main admission and idiom-coverage graph remains the original conservative
graph. Known targets are neither direct BPF calls nor proof of ABI/context,
compilation or admission; no dispatch is generated and no edge is deleted
based on a mutable ops-table initializer.

## Nominal local aggregate layouts

`local_layouts.cpp` reads the original LLVM module's debug declare/value/assign
locations and saved BTF with libbpf. Unique complete record geometry and
integer encoding are required; wrong offsets, unsupported types and multiple
matching BTF records remain unresolved. Containing functions include inlined
variables and scalarized/optimized-out locations. These are potential layout
quiescence obligations, not actual stack allocations, live roots or admission.
Pointer variables do not imply referent-layout use. Python joins the structured
results with the earlier by-value containment graph; no source/IR text parsing
or production code generation occurs.

```sh
python3 experiments/m2-busybox-set/local-layouts.py \
  --out results/m2-local-layouts-20261007 --publish
python3 -m unittest discover -s archive/experiments/m2-busybox-set \
  -p 'test_local_layouts.py'
```

[LOCAL-LAYOUTS.md](../../../experiments/m2-busybox-set/LOCAL-LAYOUTS.md) records
the partial inventory and its omissions. Supply `--local-layouts-archive` to
the idiom reporter to retain this supplement across measurement rounds; it
does not grant any handled idiom or source admission.

## Assembly control-transfer inventory

`assembly_calls.cpp` reads the original x86_64 module without changing it.
LLVM MC instruction descriptors identify calls and branches, including those
in alternative sections. Single-symbol targets are recorded with their opcode
and expression; register/memory/immediate/arithmetic targets remain unresolved.
Local/temporary labels do not add callee edges. Module assembly is inventoried
separately, without inventing an IR caller for its instructions.

```sh
python3 experiments/m2-busybox-set/assembly_calls.py \
  --out results/m2-assembly-dependencies-20261007 --publish
python3 tools/componentizer/idioms/test_assembly_calls.py \
  --census .build/m2-idiom-census/assembly-calls
```

The milestone runner includes this census by default; `--reuse-assembly`
uses a completed structured input. The supplemental dependency envelope adds
observed named transfers and all of their known dependencies but leaves every
assembly site open. Raw LLVM operand templates are not expanded or bound to
fake registers or CPU state. Parser failure, unexpanded-template and data
emission flags are retained; literal targets from partial blocks are possible
dependencies only. Embedded bytes are not disassembled. Successful MC parsing
is neither semantic instruction lifting nor a KOperation/stock admission proof.
The original headline/conditional-coverage graph is unchanged. This repairs
the observed omission of assembly callees from plain LLVM call-graph reports;
it generates no code, dispatch, native binding or authority.

## Final source-body audit

`inlined_bodies.cpp` reads final LLVM IR without changing it. Its default
table records surviving instruction scopes for source callees inlined into
an owner; debug intrinsics alone do not count. `--graph` emits definitions,
cast/alias-resolved direct calls, indirect sites and assembly sites. It is
measurement code, not a lowering or an authority declaration.

`--names` emits the exact module's LLVM symbol and its source debug name
(the name LLVM emits into FUNC BTF). This handles LTO symbols such as
`refcount_inc.3570` without stripping suffixes or merging source bodies.
Missing, empty or duplicate defined-function debug names are refused. The
U closure runner compares the entire table with the actual loaded program's
BTF records before attributing source membership. This fixes an observed
post-execution name-join failure, not a pointer contract or admission rule.
No input IR is changed. Five controls cover renamed/linkage names and
missing/empty/ambiguous descriptions:

```sh
python3 tools/componentizer/idioms/test_function_names.py \
  --tool .build/u-refcount-inc-closures/body-report
```

Build with LLVM18's `core`/`irreader` libraries. The evidence join in
`experiments/m2-busybox-set/closure_evidence.py` compares source/final graphs
with the stock kernel's actual verified BTF body names and paired guest
outputs. Optional `--inlined-bodies` evidence must belong to a reachable,
verified owner; the measured roots must remain actual verified subprograms.
Absence of evidence stays unmeasured. The union pilot's retained-member
variant supplies the headline admission; ordinary inlining is a separate
audit control. `--canonical-load-archive` consumes completed compressed
admission logs, and `--merge-existing` retains separate program results
without inferring a caller from independently admitted callees.

One linked fixture may exercise several source exports in each input mode.
An explicit `fixture_case_groups` list then names its consecutive input indices;
the report records cases per fixture group, never cases per source-function
index. Original closure coverage, same-program reachability, actual verified
source bodies and complete paired logs remain required. Neither a group label
nor an admitted fixture without its source bodies contributes a function.

`experiments/m2-busybox-set/collect-write-evidence.py` collects a recorded
write-contract pilot. It checks the final object/IR/header against the producer's
recorded hashes, rebuilds the recorded C++ analysis, re-extracts original IR and
replays the saved-BTF declaration/write analysis. Source bitcode, normalized
closure bitcode, declarations and write records must reproduce byte-for-byte.
Read-only C++ produces the source/final graphs; Python only orchestrates and
reports. `load-closure.py` then loads the exact object in canonical four-vCPU
KVM before the evidence join. No native implementation is linked into that
verified source closure; its differential oracle runs separately.

For a recorded pilot whose source ELF was replaced, the evidence join can use
`--source-btf-recheck DIR`. The archived C++ extractor is rebuilt and replayed
on the saved matching IR/raw BTF; selected source bitcode, graph and fixture
declarations must match the producer's artifacts byte for byte. Changed
declarations or source bodies cannot be counted. This scoped correction leaves
the changed ELF untrusted and supplies no admission for untested callers.

## Source-BTF access census

`field_census.cpp` reads original LLVM IR and source BTF (raw or ELF) through libbpf C.
It emits measurements only; it never grants write authority or modifies IR.
`partition-check.py` builds it and joins its member declarations with the
source groups and recorded call graph. Usage:

```sh
.build/m2-idiom-census/field-census ORIGINAL.bc SOURCE-BTF fields.json
python3 experiments/m2-busybox-set/test_field_census.py
```

Unique source function prototypes, directly named globals, exact pointer-field
loads and direct pointer-returning callees anchor constant, exact-width accesses.
Direct returns require the call and callee IR signatures to agree and a unique
BTF declaration with matching parameter count. The callee's BTF return type,
not its folded LLVM struct spelling, supplies the nominal pointee layout;
indirect/erased results and `void *` payloads remain unknown. This does not
establish actual object type, bounds, nullability, lifetime or verifier trust.
PHI/select flow retains a nominal declaration only when all incoming pointers
resolve to the same BTF type with zero interior offset. Cycles and null/undef,
local/unknown, conflicting source types or offset inputs remain unknown; the
depth/visit bound also leaves large flows unresolved. This does not equate
object identities, authorize a dereference or change source instructions.
Member identity is the BTF struct ID plus member index;
unrelated C types folded into one LLVM type remain separate. Nested members
and array-of-struct elements join the same declaration. Scalar arrays,
spanning/partial accesses, unions, bitfields, dynamic offsets, conflicting/cyclic/interior-pointer merges and
integer-to-pointer conversions remain unresolved; assembly outputs are excluded.
Alloca sites are counted separately without an escape/lifetime claim.

The canonical runner uses the saved raw BTF and matching linked IR, rather than
re-reading BTF from an overwritten `vmlinux`. Their identities are checked
because a real replacement changed member IDs and lost prior census facts.

The resulting co-write edges count field declarations with writers in both
groups. Different object instances may have different owners. This is neither
a same-object conflict measurement nor proof of exclusive field ownership,
complete migration roots or all layout users. The current grouping heuristic
uses observed calls alone; exact Kconfig attribution remains open.

Schema2 also records loads, atomic read-modify-write/compare-and-exchange
reads and memory-transfer sources, with the same conservative source roots.
`read_fields` separates them from destination writes. `read_layouts` and
`write_layouts` include both declaring and enclosing struct IDs for resolved
nested accesses; they do not merge different BTF IDs by name. The partition
report retains the known reader/writer function and group lists.
Schema3 adds `address_layouts` and per-instruction `address_locations` for GEP
results, non-intrinsic call pointer arguments, returned/stored pointer values
and pointer-to-integer inputs. Sites are counted separately from deduplicated
function/layout obligations. Nominal roots remain obligations at negative or
out-of-range constant offsets, without bounds or container-of inference.
Known in-range nested positions add enclosing structs; dynamic/unknown flow
remains unresolved. These potential users expand migration/drain obligations
without proving a dereference, an escape, field authority or stock admission.
Escaped-reference residence, stack source layouts, sizeof-only constants and
assembly remain outside the resolved inventory. No absence from the lists
can certify the complete reader/layout/escape set required for switching.

Schema4 adds the BTF by-value embedding graph through records and arrays,
including flexible-array element types and unions. Pointer edges are excluded.
Transitive enclosing layouts expand potential type-epoch users; this is not a
complete live-object inventory or proof that every concrete edit changes all
containers.

Schema5 adds the read-only `code_references` census in `code_references.h`:
constant initializer leaf offsets (structs and arrays), function-address
store/atomic/cmpxchg values, callback arguments, returns and integer encodings.
Direct aliases and acyclic PHI/select alternatives retain known target names;
unknown/cyclic alternatives stay incomplete. Nominal source-BTF callback
assignments retain unknown/NULL target sites. Compiler metadata is separated by
LLVM names/metadata sections. Table addresses do not become their entries, and
loads are not resolved from an initializer. The target reverse index records
known holders and source groups only: no runtime liveness, registration inverse,
reference lifetime, binding authority, complete escape set or admission follows.
Schema6 adds LLVM memcpy/memmove sites, including dynamic/volatile transfers.
Constant byte ranges intersect global initializer leaf spans; each intersection
records full/partial copy status and a nominal destination. The reverse index
keeps copied initializer seeds separate from direct operand sites. All runtime
copy target sets remain incomplete: full copies and constant source globals
never establish current values, lifetime or registration effects. Dynamic
lengths retain no initializer target inference. Scalar callback recognition
does not enumerate arbitrary callback regions. Assembly, ordinary call-based
copies and unresolved/erased copy flows remain outside the resolved inventory.
Prior access and BTF
containment rows are unchanged. See the switching section of
[PARTITION.md](../../../experiments/m2-busybox-set/PARTITION.md).

## Private scalar reload ranges

`private_scalar_ranges.cpp` provides the optional LLVM pipeline
`ebpfos-private-scalar-ranges`. It recovers scalar bounds from all contexts
of a closed private direct-call graph in a disposable analysis copy, then
materializes identity masks/remainders after original simple integer loads.
It also observes unsigned `a-umin(a,b)` and `usub.sat(a,b)` distances: the
result is nonwrapping and at most `a`. In the analysis copy combine LLVM known
bits with interval facts and the minima's operand bounds, then union all caller
contexts. The existing constant mask/remainder emits an identity on the original
distance. Pure intrinsic operands participate in explicit undef/poison checks.
The range analysis follows source guards and nonwrapping affine arithmetic;
public/address-taken/recursive or undefined evidence stays excluded. Source
loads, stores, ABI and emitted volatile observations retain their widths.
See [the soundness and KVM pilot](../../../docs/idioms/unions-bitfields.md).

Small source-proved scalar domains also retain correlations between repeated
SSA values and selects. Evaluate every leaf assignment with LLVM constant
folding in the analysis copy, then union all caller contexts. Oversized domains
and unsupported/undefined folds supply no extra fact. Executable undef/poison
origins are excluded before ordinary inlining can simplify them; that exclusion
propagates through the connected defined call context. Debug-only undef is
ignored. The emitted operation remains the existing constant identity.
[The original FIFO closure](../../../archive/experiments/u-imports/KFIFO-BOUNDS-CLOSURES.md)
now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.

```sh
python3 tools/componentizer/idioms/test_private_scalar_ranges.py \
  --plugin .build/v-full-access/private_scalar_ranges.so \
  --out results/v-private-scalar-coupled-tests-20261007-final
```

`write_contract.cpp` separately records byte stores through an exact simple
loaded BTF pointer field as `ebpfos.source.write.borrowed`. This is an access
path, not a payload extent, permission to change the cell or lifetime/ownership
inference. Void/byte pointees and byte GEPs are supported; partial cells,
unions, integer addresses and wider/function pointer payloads stay unsupported.
The [original FIFO constructor/consumer pilot](../../../archive/experiments/u-imports/KFIFO-SOURCE-CLOSURES.md)
uses both rules with ordinary stack constructor inlining, without native imports.

```sh
python3 tools/componentizer/idioms/test_borrowed_bytes.py \
  --tool .build/u-kfifo-source-closures/write-contract
python3 tools/componentizer/idioms/test_minimum_distance.py \
  --plugin .build/u-kfifo-source-closures/private-scalar-ranges.so \
  --out results/u-kfifo-minimum-host-controls
python3 tools/componentizer/idioms/test_finite_scalar_domains.py \
  --plugin .build/u-kfifo-tight-closures/private-scalar-ranges.so \
  --out results/u-kfifo-finite-host-controls
```

### Pure scalar shift counts

`ebpfos-scalar-shift-counts` extracts a same-block pure shift-count slice with
one 32- or 64-bit scalar input into an ordinary global scalar subprogram. It
preserves every source load, store, branch and loop; helper clones drop
context-dependent poison flags and metadata. The ten-node threshold measures
compiler profitability. No pointer, bound, nullability or lifetime fact is
added. The normal subprogram finalizer supplies the physical BTF contract.

`field_write_table --field-hints OUTPUT` emits generated field obligations
alongside `--pointer-table` and `--nullability`. It orders closed source-writer
inference before Linux qualifier annotations and existing image proposals.
A scoped slice cannot close image-wide writers. Every output records
`read_promotion=0`; no executable instruction, authority row or accepted reader
fact follows from the metadata. The [schema and pending writer checks](../../../docs/idioms/hints.md)
and [matched scheduler group](../../../archive/experiments/u-imports/generated-field-hints-20261017/analysis.md)
record supported bounds/qualifiers and remaining phase obligations.

The writer effects report keeps every unresolved aggregate store under
`source_aggregate_layout_candidate`. The companion `<writer-bounds>.guards.tsv`
identifies the subset with a branch check on the destination base. Join on
`function`, `instruction`, `btf_id`, `offset` and `bytes`. `checked_base`
locates the checked pointer definition in the same function, skipping
single-input exit joins. Every non-null alternative must be a direct call
whose source return record agrees with the aggregate layout. These rows
retain `phase_obligation=1` and `read_promotion=0`. A nonzero address and
a matching layout establish neither a live allocation nor a read permission.

For unresolved pointer stores, `<writer-bounds>.sources.tsv` links the
store to the loads supplying its destination base and stored value.
`instruction`, `base_load` and `value_load` use the same zero-based
instruction order within the function as the writer effects report.
`direct` means the value came straight from a load. `byte_gep` records
one byte-indexed adjustment whose range still needs checking. The offsets
locate fields in the candidate layouts, not bytes added to the loaded value.

For example, two stores can share a base load and use different value loads
after a buffer replacement. Each backing object needs its own lifetime
proof. The report omits ambiguous field layouts and volatile or atomic
accesses. Every reported store remains unresolved and grants no read.

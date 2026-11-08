# Source inventories did not establish exclusive ownership

A field census can identify observed writes without proving that no other alias, callback or source path accesses the object. Unsupported metadata cannot be silently treated as absent.

The [differential follow-up](../archive/experiments/u-imports/differential-effects-20261025/analysis.md) matches original/changed IR and resolves only effects reached by changed data, control or memory. Unchanged opaque operations need no full description. Changed reads must still propagate through calls, pointer publication and later writes; unresolved memory dependencies refuse. The [reaching-write repair](../archive/experiments/u-imports/memory-dependencies-20261025/analysis.md) can remove killed writes or bind a read to one full source store on every incoming path. Observed input words compare exactly, including under range extensions; ambiguous, native and cyclic inputs remain unknown. Publishing a pointer exposes its object as well as its pointer cell, so distinct destination addresses alone cannot exclude earlier object writes. Preserve callee bodies, global source types, protocol order and overlapping-storage restrictions. Pair checkability replaces individual completeness; neither establishes memory safety, termination or execution. Cached checkers must include every transitive resolver header. The [source-memory summary](../archive/experiments/u-imports/source-memory-20261025/analysis.md) requires emitted, nonreplaceable definitions: hidden inline copies do not identify linked bodies, and recursive calls retain all read/write/frame uses.

The [change-study pointer recovery](../archive/experiments/u-imports/study-effects-20261024/analysis.md) recovers declared layouts for exact SSA values, call results and record/array paths while retaining every address expression. These layouts supply no write authority, lifetime or index bound. Narrowing a stored interval can still change a later reference target: preserve the value expression unless scalar definedness and read independence are established. Reads after a callee returns and reads on later loop iterations count too. The common comparison requires the same proof for both versions; unsupported addresses and conflicting declarations stay unresolved.

The [assembly-effects follow-up](../archive/experiments/u-imports/asm-effects-20261024/analysis.md) uses the shared instruction decoder to bind machine accesses to source operands. A matching footprint alone cannot justify a changed operation: preserve its instruction stream, constraints, widths, flags, arguments and ordering. Assembly reads also prevent relaxing an earlier store, including when LLVM's optimizer memory attributes omit a clobber. Private stack scratch requires the decoder's complete stack-use check, an existing no-red-zone frame and no explicit stack-pointer operand; it proves no termination or lifetime. Newly exposed source-layout obligations remain unresolved.

The [extern-declaration follow-up](../archive/experiments/u-imports/global-declarations-20261024/analysis.md) reuses the existing Clang declaration plugin: ordinary debug output omits extern variables' C types. Preserve every alias declaration, rather than selecting the first type for a shared assembler symbol, and retain global contract tags. Metadata replay compares original function IR and data, aliases and module assembly; printed anonymous LLVM type numbers may change, so data comparisons use physical types and constant values. LLVM's difference command can print missing-symbol diagnostics with success status; enumerate actual definitions and require a complete comparison. Restoring a C type supplies no stored-value, lifetime or loop bound.

The [address-conversion follow-up](../archive/experiments/u-imports/address-conversions-20261024/analysis.md) retains exact pointer/integer value expressions rather than treating every conversion as unknown. This supplies no memory object: reject integer-derived memory destinations through indexed addresses, pointer alternatives and helper return/argument paths before using local C declarations, in both comparison modes. A complete pointer-value comparison supplies no field range, lifetime or loop bound.

The [integer byte-offset follow-up](../archive/experiments/u-imports/byte-views-20261025/analysis.md) retains the declared integer behind a byte stride and compares the exact offset expression. It supplies no pointer-cell identity, allocation extent or loop bound. Pointer, aggregate and floating-point representations still need their own source views; casting a word read back to a pointer cannot manufacture a source pointer cell.

The [flexible-field follow-up](../archive/experiments/u-imports/flexible-fields-20261025/analysis.md) retains source-declared trailing array elements without an allocation length or index/loop bound. Keep explicit record views over byte tails and raw intrinsic operands for source lookup; LLVM convenience accessors can strip a zero-offset element view. Integer writes overlapping declared pointer storage must compare exactly: a narrower byte range can still retarget a reference. Compare migrations against the current committed reader when another lane changes entry-result handling.

The [pointer-cell follow-up](../archive/experiments/u-imports/memory-origins-20261024/analysis.md) separates a complete pointer cell from its forward-declared target: reading the cell needs its declared pointer type, while dereferencing the result still needs a complete target layout. Carry source array dimensions through split address calculations, preserve genuine local views of flexible-array elements and retain every prior binding. A full-width atomic or decoded machine read can recover only an actual source pointer cell; an integer cell or adjusted/partial read cannot supply one. Diagnostic traversal must not mutate source bindings or refusals.

The [union-effects follow-up](../archive/experiments/u-imports/union-effects-20261024/analysis.md) records a complete overlapping layout and exact byte access without selecting an active C union member. Preserve member flags and annotations as well as names, widths and offsets. A scalar word can also represent a pointer or reference in another view: neither a numeric interval proof nor a word-range extension permits relaxing that write. The reader marks overlaps and the common RT comparison enforces exact values independently of the numeric proof flag. This gives no pointer lifetime, write authority or field-read fact; negative offsets remain unresolved.

The [function-address follow-up](../archive/experiments/u-imports/function-addresses-20261024/analysis.md) retains referenced source bodies and their callees without treating address-taking as a call or inventing indirect targets. Available callbacks still require their complete source effects; unavailable implementations remain unresolved. Preserve callback results, ABI and source annotations, including an escaped entry’s return value. A caller outside the current graph may observe callback writes, so local read independence cannot justify a numeric range relaxation. Scanning previously hidden callbacks can expose more memory failures without completing another source pair.

The [qualified-pointer follow-up](../archive/experiments/u-imports/qualified-pointers-20261024/analysis.md) retains source pointer tags in formal signatures and accessed storage before recovering tagged pointees. Dropping an rcu tag from a formal parameter previously passed the source comparison; preserving tags closes that omission. A tag supplies no RCU section, pointer lifetime, NULL or index fact, while matching tags retain the existing scalar range and extension checks. LLVM stores BTF annotations as raw tuples: traversing the typed DINode iterator asserts, so inspect the raw operands and validate their shape. Cache declaration descriptions without dropping conflicting views.

The [constant-data contract repair](../archive/experiments/u-imports/global-effects-20261024/analysis.md) retains source globals' physical types, address spaces, alignment and constness, plus complete constant initializers and their referenced globals. A helper reading a constant that changed from 3 to 4096 previously produced identical complete effects and passed RT preflight. Source names and layouts alone did not bind that written value. Mutable initializers supply no current-state invariant; partial global debug bindings remain unresolved. Cycles are retained without dropping referenced data. This comparison adds no field-read fact, lifetime proof or loop bound.

The [fixed pointer-array follow-up](../archive/experiments/u-imports/array-effects-20261024/analysis.md) resolves only whole pointer cells inside complete, fixed source arrays. The declared dimensions must exactly cover the element storage; unknown counts, nonzero lower bounds, strides, partial cells and dynamic indices remain unresolved. This recovers `__kmem_cache_empty`'s source effects without changing its instructions or control flow. A known array element identifies the declared pointee layout; it establishes neither a live pointer nor a range for a stored field or a loop counter. The whole-image writer obligations and blocked field hints remain unchanged.

## What happened

The [October 17 qualified/union batch](../archive/experiments/u-imports/field-family-authority-20261017/analysis.md)
recovers `init_file`'s original credential bookkeeping store through a
qualified source pointer and a mixed union. The source operation justifies
only its exact destination bytes. Six invalid real-field loads still reject,
including an attempted pointer read through the scalar union alternative.
A whole-source metadata traversal adds 247 declarations, removes none, and
keeps every value and read obligation open. Recovering two source destinations
also adds two unresolved scalar spans; improved authority must not erase these
counterexamples from a future all-writer proof.

The [next image-wide memory-effect step](../archive/experiments/u-imports/bulk-field-effects-20261017/analysis.md)
describes fixed copies/fills at their actual typed destination instead of
dropping their fields behind one opaque-call count. It retains partial and
unknown values, invalidates163 earlier bounded observations, and preserves all
existing source authority. An intermediate candidate also exposes why final
values alone are insufficient: storing512 then filling bytes with1 can produce
a larger mixed-byte value during the fill. The corrected per-byte bound covers
all256 subsets of that eight-byte update; no read promotion was enabled.
Lifetime transitions remain obligations, while optimizer assumptions supply
no stored-byte effect or source fact. The normal build now retains these
generated records, with authority published only after their successful export.

The [October 17 image-wide bound census](../archive/experiments/u-imports/field-bound-evidence-20261017/analysis.md)
collects executable branch conditions and original integer initializers for
field writers. It retains all 96,538 unresolved writer effects and 22,592
unresolved scalar spans rather than treating a bounded observed store as an
all-writer invariant. Each open effect now names its function, instruction and
reason in generated metadata, with counts reconciled against the field summary.
Source branches account for 104 described writes; this is not 104 accepted
field hints. Every read remains disabled, and no replacement or execution gain
is attributed to the census. An initializer of 100 beside a later store masked
to 3 retains the maximum 100; partial writes keep closure open. Warning-only
paths, optimizer assumptions and a guard on another SSA value supply no bound.
The [October 24 assertion check](../archive/experiments/u-imports/field-assertions-20261024/analysis.md)
also separates a local BUG precondition from a universal field condition: real
NULL writes remain for `dentry.d_inode`, `fs_context.root` and `uart_port.state`.
Check all recorded writers and initializers before proposing a field rule.
The [exact-write check](../archive/experiments/u-imports/exact-field-writes-20261024/analysis.md)
distinguishes exact assignments/fills/initializers (`exact_value=1`) from loose
upper bounds: 348 exact observations refute five scalar candidates, including
21 `xarray.xa_flags` writes/initializers. A loose upper bound alone is not a
counterexample. Construction, valid alternative objects and replacement still need proof.
An unrelated scalar cell sharing the same BTF value type is not the same field.

The [shared source-effects inventory](../archive/experiments/u-imports/shared-effects-20261024/analysis.md)
consolidates the writer engine and RT's compatibility reader under
`tools/componentizer/effects`. One cached CSV retains individual scalar and
pointer writes, initializers, field reads, calls, source protocol uses and
unknown effects for every source definition. Inlined debug scopes are use
observations, not balanced lock/RCU/reference proofs; field ranges do not
bound retries or list walks. The detailed per-export compatibility check
still refuses unresolved effects. Four private annotation-query scripts are
retired; historical runtime workloads do not become inferred contracts.

The [shared effect-contract check](../archive/experiments/u-imports/effect-contracts-20261024/analysis.md)
compares source-derived bounds at each ordinary scalar store while retaining
its exact destination, layout, calls, atomic operations and control-flow
order. Word width alone does not authorize a changed value expression;
unknown values and effects remain conservative. Existing-store range
extensions require explicit declarations and never waive unresolved effects.
RT's resident-version preflight and the standalone checker use the same C++
comparison. These source envelopes supply no memory-safety, termination,
field-read capability or guard-fault rollback proof. The
[upstream arithmetic pairs](../archive/experiments/u-imports/effect-free-history-20261024/analysis.md)
recognize an empty shared-state envelope only for integer entries without
memory operations, calls or pointer operations; effectful control flow and
helper results remain exact. An empty envelope does not bound a loop. Keep
source preparation matched: optimizing away a loop also changed inferred IR
attributes in the retained failed control; those attributes stay exact.
The [scalar-merge history controls](../archive/experiments/u-imports/scalar-effects-history-20261024/analysis.md)
retain integer recurrence equations and predecessor edges without inferring
termination. A changed graph refuses even when both self-comparisons succeed;
this conservative refusal does not establish that an upstream fix is unsafe.
Mutation controls must check that a mutation occurred: one configured Linux
closure had no rsp operand, and simplifycfg folded another test into a select.
The [every-write field audit](../archive/experiments/u-imports/field-write-contracts-20261024/analysis.md)
retains scalar widths and checks initializers alongside writes. An overlapping
conservative interval is an unproved bound, not a demonstrated out-of-range
value. Partial/bulk effects and unresolved writers still withhold read facts.
The [atomic writer inventory](../archive/experiments/u-imports/atomic-field-writers-20261024/analysis.md)
reuses strict complete-instruction MC footprints. CMPXCHG's desired operand is
conditional; XADD's delta and return are not its new word. Known destinations
retain phase/value obligations, while unsupported spans stay unresolved.
The [fixed byte-effect controls](../archive/experiments/u-imports/byte-effects-20261024/analysis.md)
retain both copy endpoints, exact extent, fill expression, alignment and volatility.
Only spans inside resolved source objects compare; at that step, unions, loaded
pointers and variable extents remained unknown. Equality supplies no field-read or lifetime fact.
The [storage-wrapper correction](../archive/experiments/u-imports/byte-storage-20261024/analysis.md)
follows typedefs and qualifiers for their represented object's extent; their own
debug size can be zero. The full declared type still participates in comparison.
An absent underlying storage type remains unknown rather than acquiring an extent.
The [protocol-use correction](../archive/experiments/u-imports/protocol-uses-20261024/analysis.md)
retains both families for combined reference/lock APIs and classifies linked local
functions by their actual source debug name, preserving the real callee symbol.
Neither a familiar name nor an inlined scope supplies a trusted primitive contract.
The [guarded-effect comparison](../archive/experiments/u-imports/guarded-effects-20261024/analysis.md)
permits only acyclic complete-or-empty ordinary updates. Partial updates, loops,
protocols and changed attributes stay strict; LLVM's lost `nocapture` still refuses
the Linux NULL-guard case. Effect containment supplies no guard-correctness proof.
The [address-graph replay](../archive/experiments/u-imports/address-effects-20261024/analysis.md)
records pointer choices, merge predecessors and variable indices exactly; this
supplies no index bound or storage/lifetime fact. Linux `get_data` now passes
both self-comparisons but its changed call/control graph still refuses. Retain
compressed input IR before reading borrowed builds: the study inputs disappeared
before public RT preflight, which succeeded from the captured copies.
The [local-storage comparison](../archive/experiments/u-imports/local-effects-20261024/analysis.md)
requires one complete source declaration and a matching fixed allocation size.
Every local byte or scalar access must fit it; fragments, ambiguous bindings,
unions and variable extents still refuse. Recording the complete local access
and copy graph supplies no field-read, stored-pointer lifetime or loop-bound fact.

The [loaded-record comparison](../archive/experiments/u-imports/loaded-effects-20261024/analysis.md)
follows only whole pointer cells identified by the owning source declaration and
compares each accessed pointee's complete layout separately. Otherwise an unused
field's name or signedness can change while the recorded IR effects stay equal.
At that step, pointer merges, erased addresses, arrays and overlapping members remained unresolved;
the declared pointee extent supplies no live allocation, NULL or lifetime proof.
The [record-choice comparison](../archive/experiments/u-imports/choice-effects-20261024/analysis.md)
joins acyclic alternatives only when their complete source record layouts agree,
retaining every address, condition and predecessor edge. Two Linux originals gain
complete source self-comparisons, while cyclic walks and read permissions remain
unproved. A type join supplies no field range, allocation, lifetime or loop bound.
The [read-binding correction](../archive/experiments/u-imports/read-effects-20261024/analysis.md)
finds that two volatile reads from the same address were serialized as one value,
allowing an acquire of the second pointer to match a release of the first. Retain
each read's function-local identity in its consumers; address/type equality does
not make separately observed values equal. Stripping labels is only a same-input
report audit, never a compatibility comparison or permission to bind old reports.
The [stack-writer census](../archive/experiments/u-imports/stack-effects-20261024/analysis.md) retains named constructor writes after matching the local declaration, physical allocation and native BTF. A cast to another record layout still names the declared object’s fields. Each recovered store keeps its construction phase and the old unknown writer; source observations add no compiler write authority. Recheck the same old proposals before regenerating bounds, so newly observed values cannot hide earlier counterexamples behind wider proposals. The [bulk-write follow-up](../archive/experiments/u-imports/bulk-stack-effects-20261024/analysis.md) adds 7,371 writes with the same obligations and newly refutes three non-NULL proposals; zero-filled local pointers are writers even when the later shared copy remains unresolved.

The [M3 discovery archive](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md) records interior array aliases, empty members versus unknown size, folded source-type ambiguities and a null debug location crash whose partial inventory was discarded. The [kfifo lifecycle archive](../history/toolchain-before-end-state/kfifo-lifecycle/README.md) records a parser emitting a plan after skipping the fifth `void *data` member. The 2026-10-05 [M3 port archive](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md) rejects stale ownership layout versions.

On October 2 at 06:12 UTC, [124f1c22](https://github.com/eunomia-bpf/ebpfos/commit/124f1c22b0163a907b7188c1c3e9c982ca543efd) followed selected ops-table parameters through SSA casts/freezes and uniquely resolved direct calls. The [whole flow report](https://github.com/eunomia-bpf/ebpfos/blob/124f1c22b0163a907b7188c1c3e9c982ca543efd/archive/experiments/p-planner/entry-table-flow.md) records three eventfd/pipe routes converging on one `file_init_path` provider-store instruction: LLVM field index two, byte offset eight in a 184-byte `file`, matching BTF's `f_op`. It excludes memory-carried flow, PHIs, selects, indirect calls and unresolved callees; no live registration, alias/lifetime safety or new guest result follows. Removing the three descriptive fields left the old contract and eight planner tables unchanged. Raw: `results/p-table-flow-20261002/`. The [recovered analysis](../history/data/p-table-flow-20261002.tar.gz.md) and [small CSV](../history/data/p-table-flow-20261002.tar.gz.diagnostics.csv) identify zero-based argument-root schemas, equal saved flow tables and the bounded immediate-return uses. The filename `flow-verified.tsv` denotes that host query, not stock admission.

The [2026-10-02 descriptor-binding controls](../history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md) expose missing facts separately. A type-compatible `data→source` relation loaded but left the actual queue byte unchanged; swapping counter mappings loaded but updated the wrong counter; mapping two request slots to key zero loaded but left slot one uninitialized. Positive bindings, explicit missing-relation failures and interleaved two-object controls are retained in `results/kfifo-binding-{source,x86-v3-swapped,x86-v3-alias}-20261002/` (the alias retry is `...-20261002b/`). DWARF supplied offsets and shapes; pointer relationship, semantic field correspondence and object identity were supplied by the experiment. These controls cannot be counted as automatic inference. [Member-capacity controls](array-member-bounds-versus-allocation.md) additionally show why a compatible pointer field does not establish its target extent.

The [2026-07-28 source-accounting review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-agent-workspace-rq3-oracle-accounting-repair.md) found deployed sources omitted and operation ownership inferred with an unrestricted regex. It read the actual module Makefile, configured FUSE source set and explicit registered VFS tables, separating six Wrapfs sources/34 slots from fifteen configured FUSE sources/83 slots. These were descriptive counts, not LOC, safety or performance scores. This earlier correction illustrates why an inventory must follow the actual configured declarations and consumers.

The 2026-10-10 [read-only local-address merge](read-only-merge-local-effects.md) correction distinguishes excluding observed local data effects from proving exclusive access to the public APIC key. Its two corrected local stores grant no ownership fact for foreign addresses.

The 2026-10-10 registration-pair control exposed the same distinction for
immutable descriptors. An intermediate compiler query marked two initialized
tracepoint destinations closed after projecting a public descriptor argument
onto those objects. That projection did not establish the argument's input
domain. Retaining its unresolved input changes both flags to false and keeps
an explicit unknown residual; target selection remains refused. Mutable,
copied, partially written and atomic descriptors also stay open. Pairing
positive source objects narrows known producers without replacing source
loads or supplying pointer authority. Evidence: `immutable-input-intermediate.json`,
the final eleven registration controls and four scoped source queries in
`results/sc-registration-pairs-20261010.tar.gz`; [analysis/CSV](../archive/experiments/sc-static-calls/REGISTRATION-PAIRS-20261010.md).

The [October 4 exact-forwarding record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m3-components/README.md) demonstrates a concrete false ownership observation: forwarding through a may-alias slot or across a possible modification treated an unproved reload as an exact field address. Requiring AA must-alias and stopping at possible writes/atomics/intrinsics removed 17 unsupported exact-access records and six read-version entries, with no component/import/BusyBox count gain. Raw `results/m3-exact-forwarding-20261004/`. Tracking every compatible reload is cheaper but unsound; conservative exact forwarding preserves source accesses at lower coverage and more alias-analysis work. Probe may-alias, intervening write and atomic cases before converting observations into authority.

The [October 5 C++ port report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m3-components/CPP-PORT.md), [f40058bb](https://github.com/eunomia-bpf/ebpfos/commit/f40058bb), also found a typedef around an ops-table pointer reduced an exact typed registration store to writer overlap. Traversing libbpf modifiers/typedefs repaired the fixture’s basis, while the full canonical manifest stayed byte-identical. Raw `results/m3-pointer-alias-20261005/`. [7cd1f45c](https://github.com/eunomia-bpf/ebpfos/commit/7cd1f45c) separately reproduced a stale ownership type version still emitting one field declaration; validating the actual full layout made that stale fixture emit zero, with matching canonical rows unchanged. Raw: `results/m3-field-version-20261005/`. Member ID/name/span alone misses a change elsewhere in a record. Conservatively rejecting ambiguous versions costs descriptive coverage; traversing real aliases and complete layout hashes costs modest analysis and preserves Linux type identity. Neither repair proves exclusivity or runtime safety.

The [U ownership boundary](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/FIELD-OWNERSHIP-BOUNDARY.md) records an actual authority mistake: its generator copied single_source_candidate fields into numeric loader declarations. Keeping all 48 candidates review-only and requiring an explicitly owned, source/version/BTF-matching row changed programs with declarations from 22 to zero. Raw `results/u-field-owned-20261005/`; this did not change the earlier guest result because that recipe supplied no ownership table. Installing a union of candidate fields would grant unrelated components writes; requiring actual ownership evidence limits coverage but fits today’s source-exact authority. Test candidate and owned rows separately, and remember that manually changing a fixture label is not proof of ownership.

On October 5 at 00:09 UTC, [a2709c0a](https://github.com/eunomia-bpf/ebpfos/commit/a2709c0a) extended the BTF offset join to fixed-array element boundaries. Its [whole field-recovery report](https://github.com/eunomia-bpf/ebpfos/blob/a2709c0a/experiments/m3-components/README.md#fixed-array-field-recovery) records 21 recovered offset matches and six formerly unique matches returned to ambiguity, taking resolved offsets 100→115 and unresolved offsets 240→221. Element observations merged into containing array fields: ownership rows moved 8,941→8,921, with 5,798 candidates, 2,275 ambiguous and 848 without writers. Component/import/BusyBox counts and type hashes were unchanged. Raw: `results/m3-array-field-20261005/`. These are static join corrections, with no new compilation, stock admission or composition. The separate [overlapping named-member lesson](overlapping-btf-member-ownership.md) records the later range-based ownership repair.

On October 4 at 10:17 UTC, [8fdbf734](https://github.com/eunomia-bpf/ebpfos/commit/8fdbf734) separated direct table stores and global bindings from call-argument uses. Its [whole status](https://github.com/eunomia-bpf/ebpfos/blob/8fdbf734/experiments/m3-components/STATUS.md) records five prior BusyBox assignments supported only by uncertain table references: assigned functions 570→565 of 1,031, associated tables 633→435, with 520 table definitions lacking observed binding. Raw: results/m3-component-discovery-20261004/binding-refinement.json. This is static evidence refinement, not an executed replacement or a compilation/admission loss. The later [compiler-retention problem](compiler-retention-versus-runtime-registration.md) concerns a different kind of non-runtime reference.

The distinct [unavailable-callee effect lesson](unavailable-callee-effects-keep-bindings-open.md)
owns [73e161aa](https://github.com/eunomia-bpf/ebpfos/commit/73e161aa)'s
2026-10-10 read-only prerequisite review. Assembly already precedes SC
discovery, but an unbound RSP leaves a real callee unavailable and its writes
unknown. This is missing effect evidence, not permission to omit that writer
or evidence of a dispatch-order defect; no new compiler/KVM run is claimed.

The October 4 [field-declaration recovery](https://github.com/eunomia-bpf/ebpfos/blob/6ee14f179cdc80208248339cf8a4228587388e00/docs/history/data/u-owned-fields-20261004.tar.gz.md) separates 3,325 named field candidates from the earlier 2,490 struct-level candidates. Its [join summary](../history/data/u-owned-fields-20261004.tar.gz.join-summary.csv) records 884 added and 49 removed candidates, with **zero installed field grants**. The 891 compiled/224 admitted counts are inherited from the surrounding frozen cohort; this table archive retains no compiler invocation or KVM run. The [program projection](../history/data/u-owned-fields-20261004.tar.gz.program-fields.csv) describes `hrtimer_reprogram` candidates for `hrtimer_cpu_base.expires_next` at byte offset 24 and `softirq_expires_next` at offset 40, each eight bytes. Exact source/name/layout matching and byte units improve descriptive fidelity but do not prove exclusive ownership, alias/lifetime safety or authorize either write. Historical Python declarations remain separate from today's actual compiled field authority; no performance or new admission follows from the join.

## Root cause

U's [module-assembly writer control/CSV](../archive/experiments/u-imports/module-writer-facts-20261012.md)
reproduces another omitted effect: visiting LLVM function instructions did
not include a NULL writer defined only by module assembly. The old report
produced a non-null candidate, although effective reads stayed nullable.
The C++ analysis now records nonempty module assembly as unresolved writes.
The omitted NULL store executes 1,024 times in native KVM; 22 fact controls,
nine bounded-writer controls and 2,048 separate-native compatibility records
pass. No original admission gain or assembly translation is claimed.

Inference: incomplete observation was at risk of becoming a negative fact or authority grant. Layout identity also did not prove synchronization or lifetime.

The [array-join source](https://github.com/eunomia-bpf/ebpfos/commit/a2709c0a) previously indexed named member starts without representing interior fixed-array element boundaries. Inference: a missing array candidate could make a competing scalar/anonymous member look uniquely matched, as well as leaving genuine array accesses unnamed. Neither an exact numeric offset nor a smaller unresolved count establishes exclusive ownership.

The [initial selection source](https://github.com/eunomia-bpf/ebpfos/commit/8fdbf734) had put all table_use records into registrars, allowing a call-argument reference to participate as a registration store. Inference: passing a table to a function was taken as evidence that the function installed it; without the callee's effect and destination that is an unsupported conclusion.

The [whole-source numeric follow-up](../archive/experiments/u-imports/image-value-bounds-20261017/analysis.md)
finds another boundary between observations and invariants. All-caller source
inference bounds the CPU value passed into `init_cpu_worker_pool` by7, but
another writer stores-1, so `worker_pool.cpu` remains bounded only by its full
unsigned representation. A return proof must also exclude source assembly
that can bypass the LLVM return list. Keep every writer and actual derivation
round; do not let a recursive cycle or a favourable caller certify the field.
The627 formal/2854 result observations promote no reads and add no replacement.

## Options and trade-offs

Heuristic censuses are cheap for prioritization but cannot certify completeness. Conservative ambiguity/unknown states reduce apparent coverage but preserve honest proof obligations. Full source/BTF alias and layout-user analysis costs effort and supports source-exact write authority under P3/P4/P5. Runtime checks or copied objects do not recover the missing static ownership proof; no census alone establishes performance.

Enumerating every array element is straightforward but expands analysis with array length. The [chosen join](https://github.com/eunomia-bpf/ebpfos/blob/a2709c0a/experiments/m3-components/README.md#fixed-array-field-recovery) represented fixed start/extent/stride, retained every matching member, and excluded flexible extents, unknown pointer strides, one-past offsets and between-element positions. Typedefs, nested arrays and anonymous aggregates were supported without guessing the host ABI. This costs type/offset analysis while preserving Linux's declared field structure. Naming the containing array does not authorize arbitrary scalar stores through it or establish pointer authority under stock checking. Today's [source-exact function writes](../../docs/design.md) still need actual access size, alias and lifetime facts; no runtime speed or admission gain was measured.

Counting every table use maximizes descriptive coverage at low effort, while requiring a direct store or ordinary global binding retains actual observed destinations but misses registrations hidden behind calls. Following the real registration callee and source effects can recover those at more compiler-analysis effort. The [historical refinement](https://github.com/eunomia-bpf/ebpfos/blob/8fdbf734/experiments/m3-components/README.md) kept call-argument references separately rather than deleting them. A BTF-compatible argument and stock-admitted caller do not establish the callee's registration effect, exclusive field ownership or lifetime. Today's [source-exact component ownership](../../docs/design.md) still requires those facts; no runtime speed was measured.

Following exact direct-call SSA flow recovers a real Linux store at modest C++ analysis effort, while explicitly excluding memory/PHI/indirect flow leaves descriptive coverage incomplete. Guessing those missing paths or counting three routes as three independent stores would inflate the evidence. Broader source/alias analysis can recover actual registrations at more compiler effort, but must still preserve object lifetime and all compiled dependencies under stock checking. The October 2 host query measured no execution frequency, admission or runtime cost. [Actual query scope and unchanged planner output](https://github.com/eunomia-bpf/ebpfos/blob/124f1c22b0163a907b7188c1c3e9c982ca543efd/archive/experiments/p-planner/entry-table-flow.md), [current ownership and measurement](../../docs/design.md).

## Decision and rule location

[Design function/type safety](../../docs/design.md) computes source writes and layout users; idiom candidate inventories remain observations under [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md).

The [historical join](https://github.com/eunomia-bpf/ebpfos/commit/a2709c0a) recovered fixed array boundaries but kept competing names ambiguous and full array types in field rows. [Design Components, data and versions](../../docs/design.md) owns actual source writes and shared layout use. The Python analysis is historical evidence; current implementation belongs in the C++ compiler.

The [historical inventory](https://github.com/eunomia-bpf/ebpfos/commit/8fdbf734) retained uncertain call references as separate evidence and withheld unsupported assignments. [Design Components, data and versions](../../docs/design.md) owns actual field writes and typed exports; this descriptive Python analysis is historical evidence, with current product analysis in C++.

## Notice it early

Include unsupported members, empty/unknown extents, unions, dynamic arrays and aliases in controls. Preserve unresolved views explicitly.

Place a scalar alias at an interior array element, and test typedef/nested arrays, anonymous members, unknown pointer width, flexible extent, one-past and between-element offsets. Compare the complete matching-name set rather than taking the first member. Keep merged field-row counts separate from the number of observed accesses and admitted functions. [Original host controls and canonical join](https://github.com/eunomia-bpf/ebpfos/blob/a2709c0a/experiments/m3-components/README.md#fixed-array-field-recovery).

Pass the same ops table once to a function that merely inspects it and once to a real registrar. Inspect the callee's stores and actual object destination before deriving registration from either call. Compare uncertain references, binding sites and actual owners as distinct observations. [Whole binding-refinement record](https://github.com/eunomia-bpf/ebpfos/blob/8fdbf734/experiments/m3-components/STATUS.md).

Keep root argument ordinals, LLVM field indices and byte offsets separate. Deduplicate converging paths by the actual source store, and report excluded flow forms beside the observed routes; a table filename containing `verified` is no verifier verdict. [October 2 source query](https://github.com/eunomia-bpf/ebpfos/blob/124f1c22b0163a907b7188c1c3e9c982ca543efd/archive/experiments/p-planner/entry-table-flow.md), [recovered schemas](../history/data/p-table-flow-20261002.tar.gz.md).

## Related lessons

The [October24 stack-writer correction](../archive/experiments/u-imports/stack-field-writers-20261024/analysis.md)
retains11,376 direct stack writes that the field census skipped. The NULL-field
control formerly omitted its stack write while reporting a complete writer graph.
Nine controls now retain those construction/publication obligations and withhold
six unsupported source candidates. This changes no read permission or admission.

The [source aggregate writer correction](../archive/experiments/u-imports/aggregate-field-writers-20261024/analysis.md)
retained10,913 writes behind erased or loop-carried instance bindings, withdrawing
94 bounded-value observations. The [layout attribution correction](../archive/experiments/u-imports/field-layout-candidates-20261024/analysis.md)
then found optimized VMA accesses using a timestamp struct's prefix layout. Such a
GEP supplies a physical layout candidate, not a declaring field identity: retain
its diagnostic span and unknown writer, but exclude it from field value summaries
unless an independent object binding identifies the field. An optimized-away
zero-offset GEP stays unknown; no permission or postcondition comes from this census.

The [initializer-binding correction](../archive/experiments/u-imports/field-initializers-20261024/analysis.md)
withholds eight unsupported closed source censuses behind missing constant
initializers or replaceable bindings. The canonical image adds31 obligations,
reclassifying one existing unknown; no observed value or read permission changes.

[function type safety units](function-type-safety-units.md), [typed memory model](typed-memory-model.md), [stale pointee layouts](stale-pointee-layouts.md).

The [recovered exact-forwarding analysis](../history/data/m3-exact-forwarding-20261004.tar.gz.md) now links the failed baseline and corrected host controls, named field/access deltas and removed IR records. The actual `hid_device.dev` candidate loses the unproved `hidinput_connect` writer without proving exclusive ownership. The original manifest and report do not establish a new guest run or admission; unchanged type versions preserve layouts only.

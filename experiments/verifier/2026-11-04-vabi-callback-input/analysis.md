# Typed callback data inputs

## Generic source/BTF contract

A typed callback target does not make a caller's byte-view data parameter
a nominal object. The deciding diagnostics include pointer-bearing file
and klist-node arguments rejected by the scalar-buffer route. Extend the
existing callback-object predicate to cover the original object passed
to a guarded callback in the function's own body.

Recover the callback prototype from its original typed formal, or from
a bounded callback field in another complete incoming source record.
Follow no callee target chain and accept no consumer cast of an erased
void/data/integer slot as a prototype witness. Match the argument itself,
allowing only pointer casts which preserve its address. The callback's
formal must point to the identical complete retained source record node;
equal names or byte sizes alone do not match. Keep address-space,
qualifier, ordinary C calling-convention, arity and variable-argument
exclusions. The existing field prototype and argument-layout checks in
the compiler and verifier remain authoritative.

Only pointer-bearing data records need this nominal contract. The original
scalar-buffer ABI remains for scalar-only records, including scalar arrays
and bitfields. A finite source-storage walk through records, unions, arrays
and qualifiers detects pointers without a work cap or examining pointee
bodies. No arbitrary source name or byte-size threshold selects a type.

The existing mandatory bounded-object-access proof still applies. A
callback formal alone cannot create a typed-data precondition when the
source body has no qualifying access. Original nullable owner accesses
retain their exact source guards. Emit the existing checked source-B
arg:trusted interface, with arg:nullable only where the preceding source
nullability proof permits it. Existing explicit roles and LLVM promises
stay authoritative. Only compiler-derived byte-view roles may be replaced.

Every actual compiled caller must supply the required typed object;
scalar address bits do not acquire provenance. No LLVM nonnull assumption,
object allocation, field lifetime/write grant, target enumeration,
Native effect summary or ordinary-path instruction is introduced.
Typed stores, field authority, reference/RCU checks and publication remain.
This is one generic compiler rule over all qualifying formals and binding
points, with no production function/type-name rule or manual annotation.
The Native-effect and general pointer/global workstreams are unchanged.

## E9 first and the whole callback cohort

E9 completes before the whole-class replay. Sample verified is
3 ->
3 / 250, with
7 -> 7 target refusals. All 271
configured attempts per arm have receipts; all emitted objects are
byte-identical. The sample retains 211 trusted and 36 pipeline failures.
The extra 25 targets contain 21 trusted and four absent definitions.

Both fresh whole-class arms retain all preceding repairs and replay the
same 310 original callback roots, including all 212 unsized-argument and
98 target-refusal roots. All 620 canonical attempts, including pipeline failures,
have receipts. The same Native49 input bodies, kernel, source providers,
binding preparation and original verified-then-trusted loader route are
used. Diagnostic retries are not additional admissions.

| Fixed 310-root outcome | Before | After |
| --- | ---: | ---: |
| Deciding pointer-bearing-record buffer refusal | 6 | 4 |
| Callx target refusal | 73 | 73 |
| verified | 7 | 7 |
| trusted | 268 | 268 |
| pipeline_bug | 35 | 35 |
| native | 0 | 0 |

Newly verified: 0; lost verified:
0. This is scoped compiler feedback, not a
new whole-image M2 total.

Two klist roots leave the buffer-refusal category and now stop on original
field-write authority. Three poll roots pass their file argument check
and next hit the same buffer restriction on wait_queue_head argument 1.
The latter remain in the category count: changing the parameter index is
not a newly verified function or a category exit.

| Root receiving a descriptor | Before deciding barrier | After deciding barrier |
| --- | --- | --- |
| inode_insert5 | pipeline_bug | pipeline_bug |
| n_tty_poll | R1 must be referenced or trusted | Possibly NULL pointer passed to trusted arg0 |
| port_fops_poll | arg#0 pointer type STRUCT file must point to scalar, or struct with scalar | arg#1 pointer type STRUCT wait_queue_head must point to scalar, or struct with scalar |
| find_dr | R6 invalid mem access 'scalar' | R6 invalid mem access 'untrusted_ptr_or_null_' |
| do_attribute_container_device_trigger_safe | callx requires a non-NULL trusted BTF function pointer | callx requires a non-NULL trusted BTF function pointer |
| klist_add_tail | arg#0 pointer type STRUCT klist_node must point to scalar, or struct with scalar | pointer store: field authority missing for func#0 type=43576 off=8 size=8 |
| klist_add_head | arg#0 pointer type STRUCT klist_node must point to scalar, or struct with scalar | pointer store: field authority missing for func#0 type=43576 off=8 size=8 |
| devkmsg_poll | arg#0 pointer type STRUCT file must point to scalar, or struct with scalar | arg#1 pointer type STRUCT wait_queue_head must point to scalar, or struct with scalar |
| bpf_struct_ops_map_link_poll | arg#0 pointer type STRUCT file must point to scalar, or struct with scalar | arg#1 pointer type STRUCT wait_queue_head must point to scalar, or struct with scalar |

Nine descriptors are recorded with their exact argument indexes and
source-B reliance in config.json. inode_insert5 retains its pipeline
failure and earns no verifier credit. n_tty_poll preserves its source-valid
nullable input and next fails the callback's non-NULL argument check.
find_dr now retains the loaded pointer's untrusted/nullable state.
do_attribute_container_device_trigger_safe retains its target refusal.
Field-authority failures can occur before an indirect call; a changed
first diagnostic is not proof that all downstream checks passed.

| First remaining category | Before | After |
| --- | ---: | ---: |
| btf_metadata | 73 | 73 |
| btf_prototype | 9 | 7 |
| field_authority | 2 | 4 |
| loop_bound | 1 | 1 |
| memory_bounds | 3 | 3 |
| native_argument_width | 1 | 1 |
| native_call_contract | 120 | 120 |
| no_diagnostic | 1 | 1 |
| ownership | 7 | 6 |
| pipeline_bug | 35 | 35 |
| pointer_provenance | 49 | 50 |
| program_context | 1 | 1 |
| register_initialization | 1 | 1 |
| verified | 7 | 7 |

All 310 executable section sets
match; 301 whole objects match. No reject
moves to Native. Counts are first deciding barriers, not a complete
inventory of latent failures.

## Focused unit, load and execution checks

The existing C++ harness passes 59 controls with instruction count,
module validity, descriptor idempotence and no new LLVM nonnull facts.
New controls cover a data object forwarded to an exact field prototype
or typed callback formal. They reject a different nominal record with
the same size, void and const formals, absent mandatory access,
unguarded targets, direct ordinary calls, explicit readonly roles and scalar-only data records.
All preceding 49 controls pass. No new host pytest item is added.

The final KVM check passes 30 load controls: 16 Native-entry regressions,
four original compiled-call controls and ten new compiled data-call
controls. The new Native-entry object requirement clears its preceding
nullable-byte-view rejection, then retains EOPNOTSUPP without a terminating
diagnostic. Explicit untrusted data retains R1 must be referenced or
trusted. This does not prove Native publication.

The new compiled callers use the actual current-task helper and source
types emitted from the retained Native BTF. Their typed producer passes
the candidate's nominal input boundary, while scalar address 1, NULL data
and an incompatible Native callback remain rejected. The two valid
producer controls still fail inside the generic callback with expected
pointer to STRUCT task_struct but R1 has a pointer to STRUCT task_struct.
The live cold type matcher retains program/kernel BTF namespace identity
rather than accepting equal names. This is an exposed C follow-up, not
a reason to weaken type matching or claim a verified caller. Every new
data-call control remains load-only in the final check.

One separate accepted original NULL/early-return fixture load executes
256 times: one result zero and 255 results 17. No new data-call object,
Native callback or refused body executes, and nothing is attached.
Fixture loads/executions do not add to the 310-definition count.

Earlier completed attempts remain separately recorded. A raw Native
fixture stopped on nullable memory before the expected buffer diagnostic;
the expectation was corrected to that actual preceding failure.
The task BTF header needed fixed-width helper types without the userspace
posix typedef that described a different size ABI. Finally its actual
cross-BTF refusal replaced an unsupported admission expectation. No
production type/lifetime rule was changed to make those fixtures pass.

## Identity, limits, cleanup and next C step

A final compatibility review restricts data inference to pointer-bearing
records, preserving scalar-only buffer interfaces. The 59-control unit
harness and 30-control KVM check pass again; E9 and the whole class are
repeated with that final candidate. The earlier unrestricted trial pair
remains separate under the parent input/raw directories and is not added
to final attempts or admissions.

Both frontends share one captured current-production C++ preprocessing,
the retained modified LLVM backend and a committed-main SDK snapshot.
Only the owner/input predicate and descriptor differ. The baseline is
39bec2a511's preceding compiler rule. Exact binaries, compressed
preprocessing, linked libbpf archive, selection, commands and raw receipts
remain named in config.json.

The common kernel is the established E9 custom-BTF image, not a freshly
rebuilt latest-main kernel. Whole-kernel composition with later changes
is not claimed. This turn changes no kernel source, Source-M effect
contract, general pointer rule, frozen sample, tier decision or design
file, and runs no whole-kernel build or tools.eval measure.

At turn start no owned scratch remained; current durable inputs and
other workstreams' running/queued inputs were preserved. After every owned job
ends, remove only completed rebuildable scratch after checking process
references. Reclaimed this turn: **76808192 allocated
bytes**. Earlier-turn and automatic eviction deletions are not counted.

Land this step because its target count fell, despite zero new canonical
admissions. Stay on C for direct calls only. Next investigate exact
cross-namespace callback data-type matching while preserving nominal
layout, lifetime, argument and effect contracts. The exposed global/
interior wait-queue producer and field-authority obligations remain with
their owning workstreams. T is finished; variadic work remains stopped.

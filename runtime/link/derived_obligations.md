# Derived obligations from configured source

F8's source producer runs in the existing Clang source-context plugin. When
Clang writes an object or LLVM module, the plugin writes
`<output>.source-facts.json` and its `.types.json` companion. Explicit output
arguments remain available for source-only tooling. No source function is
selected or excluded by the producer, and no instruction is added to it.

Each function retains its ordered source CFG, calls and arguments, loads,
stores, local initializers, assembly sites, branch conditions and returns.
Sleeping diagnostics retain their CFG point even when compiled out. Calls
inside macros retain their exact token position; an unbound or conditional
marker remains an obligation rather than becoming an entry-only check.
Empty operand-free GNU assembly with only memory/condition-code clobbers
retains its template and clobbers but preserves resource state. This is a
context fact only: the compiler barrier stays in executable IR, and no
cross-CPU ordering or lifetime proof follows. Other assembly stays unresolved. Assembly terminators (`asm goto`) retain
the same event and obligation as assembly among CFG statements.
The type companion retains source record layouts and global initializers.
Binding roots come from the existing shared BTF/source inventory: every
function entry and every discovered callback or operations-pointer shape is
retained. The shared operations-table reader supplies initialized callback
paths and their actual bit offsets. Registration, record, field and symbol
names grant no execution context. The former named source entry hints are
neither emitted nor consumed.

Without complete binding-domain facts, every supported context kind remains
possible at a function entry. The unchanged checker must validate every emitted
variant. `--binding-domains` consumes the shared reader's context facts;
complete alternatives are unioned, while partial or ambiguously qualified facts
retain the full context set. The current LLVM reader marks physical kind facts
incomplete. Automatic narrowing from actual kernel pointer-dispatch sites,
including their real sleepability, remains open. A `context_complete` fact is
a producer/correspondence premise, not a new proof of that premise.

`effects build-derived-obligations` builds the image join. Pass every
configured unit with `--source-facts`, or use `--source-facts-root` to read
every compiler sidecar below a configured build directory automatically,
along with the image `--btf` and `--output`. Overlapping roots and explicit
inputs are joined once in deterministic path order.
The join uses `binding_domains.cpp` for source body resolution and context
closure; resource composition uses the same resolver. It propagates contexts through
recursive call graphs without an iteration limit. It associates field users
with their source types and records matching BTF shapes. These shape matches
are not a complete representation or lifetime proof. Missing source bodies,
indirect calls and unreached entry contexts stay explicit in `unresolved`.
The join emits metadata and never chooses a code tier. Known hard-IRQ/NMI
resource use joins across overlapping global storage, not only within one
function's context set. Typed call bindings close these observations even
when an effect summary remains recursive or incomplete. File-local objects
retain their unit scope; unknown extents conservatively overlap within the
same allocation. Certificates reuse the existing IRQ-shared lock requirement.
This supplies no ownership or physical interrupt transition.

The `source-facts` stage derives must-held resource states through source CFG
joins and loops, binds exact direct-call summaries across units, and retains
release/reacquire as a break in continuous lifetime protection. Call analysis
composes the typed callee action graph, preserving source points, edges and
the unchanged caller frame. This retains transient IRQ states and resources
at each blocking site; the blocking-held union remains an observation.
Only analysis metadata expands, with executable functions and calls unchanged.
Exit effects and inherited lifetime losses remain. Explicit
primitive declaration effects remain Native trust premises. A visible function
body retains declared entry requirements and exclusions. Shared acquire/release
and conditional-acquire annotations survive warning-disabled builds as distinct
BTF tags. The source reader retains shared mode and avoids duplicating a
semantic Clang effect when its BTF copy is also present. Resource lists in variadic tags
retain every direct identifier. Empty or unsupported elements stay unresolved;
an empty resource name never binds an unnamed parameter. Declared acquisition
and release effects must follow from that body; a declaration alone cannot
supply ownership for a body that does nothing. Function capability assumptions
retain existing caller-precondition tags in both annotation modes and become
requirements, never acquisitions. The same tags are understood by cold entry
binding; semantic Clang assertion attributes remain intact. Statement assumptions bind their actual typed AST argument at
the source point, including arguments forwarded through nested macros.
Held, held-read, held-write, held-once and not-held diagnostics use the same
typed argument and source-point path. Exclusions check the local state;
after release they do not impose a contradictory absence on function entry.
Missing or ambiguous argument evidence stays unresolved. Unknown effects,
recursive resource summaries, ambiguous resource aliases and missing bodies
retain unresolved obligations. Read-only local pointer aliases retain the original resource address when
Clang proves their initializer dominates every use. Mutation, address escape,
volatile/fixed-register slots and unproved pointer inputs stay unresolved.
Compiler-local declaration IDs distinguish shadowed names; F7 protocol
comparison discards those incidental IDs. Parameter and local substitution
share one binder. Builtin `&*value` and `*&slot` round trips preserve that
identity; immediately dereferencing an address does not expose the slot.
Typed builtin `p[0]` normalizes to `*p` after its operand is bound once.
Existing address/dereference and member rules then preserve `&p[0]` and
`p[0].field` identities. Nonzero/unknown indices, array-object bases and
unproved pointer loads retain their existing obligations; numeric overlap
does not establish equality. Private scalar helper accesses reuse the same
binder and still require private-storage/type/footprint evidence.
Actual pointer loads, mutations and escaping addresses still need their own
value-flow evidence. Argument copies and pointer slots do not become lock
objects. A typed non-pointer capability object and its address use the same
source resource identity, so an object-valued contract and a pointer call
cannot fabricate separate lock scopes. Different globals and subobjects
remain distinct; pointer slots, casts and partial overlaps keep their existing
obligations. Duplicate acquisition through mixed object/address forms is
still a duplicate acquisition. Typed `(*p).field` and `p->field`, and
`(&object)->field` and `object.field`, select the same subobject in the shared
binder, including after caller substitution. Field offsets and distinct
subobjects remain intact. An unbound borrowed pointer load stays unresolved
through member selection; its field type cannot establish an allocation.
A proved private caller binding can resolve the load before classification.
Release/reacquire through mixed spellings still invalidates continuous
protection. This is address identity, not a pointer lifetime or write grant.
Conditional pointer expressions retain their typed condition and both arms.
They identify one resource only when both arms already prove the same
structural identity; copied objects, differing arms and unproved loads do not
acquire an identity through their result type. Member selection still checks
both arms for unbound pointer loads. Source calls and effects in the condition
remain in the complete action graph, including lifetime invalidations.
Storage observations retain a common root/extent only when both arms agree;
partial overlap still cannot merge resource identities. The same source
footprint and binder inspect the complete expression. This supplies neither
general conditional-value relations nor new ownership or lifetime facts.
Ternary CFG terminators retain Clang's true/false successor labels through
the same path as `if`, loops and logical short-circuit operators. The existing
scalar facts filter an edge only when the condition is proved and its edge
binding covers the actual successors. Unknown conditions retain all paths.
Switch case equalities/ranges and the complement for its default reuse the
same edge-predicate transfer. Every source case and actual successor must be
bound; uncertain or missing predicates retain paths. Predicates copy through
source calls with the existing scalar scopes. Fallthrough and gotos keep
their ordinary CFG edges, independently of switch-dispatch predicates.
Selected-arm calls, IRQ effects and later scalar mutations keep their source
positions. Integer conditional results use the same KnownBits transfer: a proved
condition selects its arm, and an unknown condition retains only bits common
to both arms after conversion to the actual result type. Captured reads keep
condition values independent of later mutations. Unsupported selected values
remain unknown; this supplies no new ownership or lifetime fact.
Integer `<`, `<=`, `>` and `>=` predicates use LLVM KnownBits comparisons at
the actual converted operand width and signedness, independently of the C
comparison result type. Missing signedness, mismatched converted operands and
uncertain comparisons keep both CFG paths; no relational entry assumption
or resource ownership follows from the result.
GNU integer `common ?: fallback` binds the condition and selected true value to Clang's common expression. Existing
read/call/update result cells retain its one evaluation; true-arm conversions
remain explicit. The same common value binds its CFG condition. Pointer-valued
and other opaque expressions retain their previous unresolved treatment.
Integer GNU statement expressions forward Clang's selected final prvalue,
including its trailing-null-statement rules, through the existing conversion
and captured scalar cells. Cleanup calls and lifetime ends keep their CFG
positions after capture; no post-cleanup storage reread substitutes for the
result. Pointer-valued statement expressions remain unresolved.
Clang's integer prediction builtins retain the converted first-argument
value for unadorned builtin declarations. Explicit declaration/argument
attributes retain the existing source-contract call path. One shared
builtin-ID binding covers source values, CFG calls and
call discovery. The builtin adds no context effect; all argument CFG effects
remain, including mutations and calls in hint arguments. Hint values and
probabilities supply no truth or entry assumption. Ordinary lookalike calls
and unknown callbacks retain their existing obligations.
IRQ-enabled and IRQ-disabled source assertions retain ordered CFG points and
propagate through direct calls. The source reader shares the lowering pass's
MC decoder for single operand-free volatile x86 CLI/STI effects. Certificates
follow reachable source-block/IRQ-state pairs through joins and loops, retaining
every return for the existing checker. The same MC decoder shares recognition
of a register-output RFLAGS snapshot with the IR lifter. A snapshot preserves
IRQ state without granting disable or a saved-state token. GNU output operands
retain typed stores, and read/write operands retain reads, through the normal
source memory-obligation path. A recognized snapshot supplies its IF-bit
relation to LLVM KnownBits over copied automatic integers, source helper
arguments/returns and typed predicates. Clang integer conversions/precision,
read points and lifetime ends retain the original values through mutation and
loops. Compound assignments and increments retain the lvalue input read.
Built-in integer increment/decrement value results use the same captured
update cells. Postfix selects the read before the store; prefix selects the
converted stored value. The implicit integer one participates in the usual
arithmetic conversions, including narrow bit-precise types. Shared destination
conversion retains bit-field precision. Later mutation cannot rewrite the
postfix result. C++ prefix lvalue results remain unbound; pointer and overloaded
increments do not enter this integer value class.
Integer assignment results, including plain `=`, are captured at their
stores after destination conversion, including bit-field precision. Compound
computations retain Clang's promoted types. Supported values share the existing
KnownBits transfer. Explicitly unsigned addition/subtraction uses LLVM's
KnownBits add/subtract transfer at the promoted expression's actual precision,
with modular wraparound and no signed no-overflow premise. Clang's later
destination conversion still applies. Unknown carry/borrow paths remain;
signed or missing-signedness arithmetic and unsupported operators stay unknown.
Explicitly unsigned left/right shifts use LLVM KnownBits only when the
count's recorded type and known bits prove every amount nonnegative and below
the promoted left operand's precision. Each operand retains its own promoted
precision; a wide count cannot truncate into a valid amount. This check precedes
LLVM transfer because its poison semantics can discard invalid counts. Signed
left operands, missing signedness and uncertain/out-of-range amounts stay
unknown, including a zero value shifted by an unproved amount.
Incoming KnownBits facts join at each source-block/IRQ-state point; only bits
known on every incoming path remain, and weakened facts requeue the transfer.
This closes changing counters without enumerating every concrete value or
truncating loops. Lost correlations retain uncertain edges and can withhold
otherwise valid certificates. Short-circuit `&&` and
`||` blocks retain Clang's true/false successor order alongside statement
conditions. Only proved branch truth removes an edge; unknown values retain
paths. Field-store value/result metadata
remains delegated to F7 ranges, while updates used as control keep their
operator and operands in the source protocol.
Integer copies confer no resource ownership. A typed pointer-use footprint
closes direct scalar accesses and forwarding over available source calls.
Only proved private mutable automatic storage can retain facts through those
memory parameters; callee setup preserves the caller's aliased object, and
source writes update its value. Bare pointer arguments receive no private
memory premise. Opaque/escaping/unknown syntax, incompatible types or domains
and volatile uses remain unknown. This does not establish memory bounds or
reference lifetime. Assembly memory protocols, general memory-backed flags
and unbound scalar-entry relations remain unproved.
C cleanup attributes retain their actual Clang CFG calls before lifetime
ends, including reverse declaration order, returns, jumps and loop exits.
Their typed declarations and argument addresses use the same call/contract
path as explicit calls; available bodies contribute ordered effects and
unavailable bodies require the existing explicit Native contracts. Integer
cleanup locals are address-taking candidates, admitted to value facts only
through the existing private source pointer-use footprint. Copied scalar
parameters remain local storage without receiving caller resource ownership.
Private automatic pointer variables can also bind source helpers that only
read their storage. The same typed pointer-use footprint closes those reads
and forwarding calls; mutation, publication, incompatible/volatile access and
unknown calls revoke it. Initializers must dominate explicit uses and actual
cleanup elements. The binder distinguishes the variable address from its
pointer value; a borrowed load has no resolved resource kind until a proved
private caller binding supplies that value. Pointer parameters' copied slots
and global pointer storage receive no private premise. This adds no storage
or runtime operation.
Parameter variable-array extents can execute before a function body, while
Clang's body CFG omits their evaluation. The source reader checks each
parameter's original declarator type, including adjusted/nested array and
pointer forms. A variably modified parameter records an incomplete CFG and
its typed extent obligation; its effects cannot be replaced by an apparently
complete body-only certificate. Callers retain the existing unresolved-effect
obligation. Fixed extents and unevaluated constant sizes retain ordinary body
analysis; local VLA expressions keep their existing actual CFG events.
Source pointer/scalar use classification follows only the chosen expression
of a nondependent C generic selection or GNU choose expression. Its control
and discarded alternatives are unevaluated, so they cannot mutate or expose
a local slot. Selected lvalues retain Clang's existing transparent-wrapper
relation through parent-use checks, including builtin address/dereference
round trips. Actual selected writes and escapes still revoke stability or
private-storage facts; cleanup and source-call effects retain their CFG order.
The existing binder also closes available source pointer-return relations.
Every exit path must cross an explicit return of the same canonical address,
with compatible source pointer types and stable inputs. It reuses the shared
call resolver, binder and pointer-use footprint. Nested call results retain
caller argument indices once, and internal globals retain their defining unit.
Private read-only pointer-cell values can bind through those returns; unbound
loads keep unresolved resource kinds. Differing addresses, fallthrough,
casts, automatic/copied storage and missing bodies supply no return relation.
The complete call action graph still carries preconditions, releases and
unknown effects. Address identity cannot renew continuous protection after a
release, grant ownership, or preserve escaped scalar-memory facts. Conditional
resource joins, general pointer returns and reference lifetime remain open.
Unknown cleanup bodies and C++ implicit destructors remain unresolved.
Unsupported assembly stays unresolved. Missing source-point
evidence stays unresolved. The producer chooses no code tier.

Complete supported summaries supply the existing P7 context certificate
format. The runtime marshals them into the C checker after code loading.
Source roots start without inferred lock ownership; callees carry their
required and excluded resources. The F7 source-obligations option uses all
discovered direct scalar users and their source resource/control protocol.
The state-contract reader checks every matching emitted private copy after
LLVM linking or specialization. It does not discharge arbitrary pointer
aliases or whole-image lifetime.
At the existing Native reference boundary, an exact stock forwarding body
may cross an unconditional LLVM CFG chain. The shared reader follows that
chain to one call and its direct return, with no depth limit. Cycles,
conditional edges, unreachable blocks and added executable operations remain
unproved. Every inherited edge still requires matching logical/physical BTF
prototypes, argument and return contracts, stock reference-domain witnesses
and already recorded context restrictions. This transports an existing stock
contract; it does not infer a root reference or prove source object lifetime.
Saved-token ownership, reference acquisition and more complex source expressions
still need automatic derivation; the existing KVM fixture declares those
resource facts and controlled entry scopes explicitly. Its Native probes check
those scopes in KVM; the conservative source context mask must contain them.
These fixture assumptions do not establish automatic physical-kind inference.

`Core/DerivedContext.lean` proves context closure over reachable source calls.
`Core/DerivedResources.lean` proves the checked graph's resource requirements
and continuous protection over arbitrary paths. Both assume faithful source
roots, edges, resource identities and action transfer; they do not prove the
Clang producer or establish a whole-image certificate.

The shared binding resolver also accepts a unique fixed-prototype source callback
from matching immutable global storage facts emitted by the existing operations
table reader. Direct cells, dot members and constant array elements retain the
callback's actions at the actual source dispatch point. Mutable/volatile storage,
loaded bases, explicit casts, conflicting layouts, unavailable/interposable
definitions and ambiguous targets remain unresolved. This same-unit relation
grants no physical entry kind or sleepability; all-kind roots remain conservative.
See [immutable callback dispatch](../../archive/experiments/formal/formal-f8-immutable-callback-dispatch/analysis.md).

Clang atomic expressions are retained as typed memory events at their actual
CFG positions, with the complete builtin operand list and memory-order values.
The current source model leaves their effects unresolved, revokes private
memory-footprint assumptions and withholds context certificates instead of
assuming preserved values. Atomic field users remain visible and cannot claim
complete memory-user closure or a modeled source protocol. This adds no
executable operation and proves neither atomic ordering nor reference lifetime.
See [source atomic effects](../../archive/experiments/formal/formal-f8-source-atomic-effects/analysis.md).

Binding-domain `entry_contexts` records can retain an explicit `kind` and
Boolean `sleepable` permission. A kind-only record or legacy kind string leaves
sleepability unknown and checks both values. Task context alone grants no
permission to block. Complete alternatives are unioned as kind/permission pairs
through the existing source call closure; partial or malformed records retain
all possibilities. This preserves correlations instead of constructing new
kind/permission combinations at joins. `context_states` and `root_context_states`
retain the full source facts; existing kind masks and the generated entry header
remain kind summaries. Certificate construction preserves each recorded
permission through calls and checks inferred root ownership per complete state.
These facts require the existing binding/source correspondence premise; physical
kernel dispatch-site kind and sleepability discovery remain open. See
[recorded sleepability](../../archive/experiments/formal/formal-f8-recorded-sleepability/analysis.md).

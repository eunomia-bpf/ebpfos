# Outermost rules, queued decisions and native graph epochs: completed

The rule/scope alignment is merged and pushed in
`7cb0b63e09e54b6397fab51b712446113ae86664`. Concrete graph epochs joined to
queued decisions are merged and pushed in
`c3e103befe383f846f3cba1dade7370d219c507e`. The final explicit infinite-history
result and completed schedule row are merged and pushed in
`7a053a3940ab88c44f607c72d013327808a49dfd`.
F1-F4 remain complete, and F5's native arena/pointer and x86 ordering results
remain complete. This finishes the F6 alignment with design commit 90cec8c188.

## Proved results

`Core/RuleSelection.lean` treats providers as unbound component/version
identities. Context rules choose complete configurations; scope labels record
observations and ownership rather than permanent task/object attachments.
Cold resolution and epoch invalidation populate ordinary cached tables.
`outer_selection` derives the current rule result at a stable context.
`guarantee_one` and `infinite_consistency` preserve exactly the fixed-root
operation trace, including inner calls, enqueue/resume and descendants after
the parent finishes or its rule changes/removes. `origin_history` preserves
lineage; queued choices hold code resident and prevent its retirement.
`selected_memory_projection` and `mixed_composition` retain the original
unmediated effects and static/mixed-trust obligations.

`Core/RuleTransfer.lean` joins this running machine to the actual native
reserve/fill/copy/root-rewrite executor. A graph transfer requires active and
queued operations to drain. `Plugin.RuleEpoch.cache_quiet_not_drained`
constructs the important distinction: the earlier parent-finish/rule-update
history has an idle cache but still has a callback, so it cannot move the
representation. `allocated_graph` derives the typed destination, roots,
defaults and older-memory frame from current source bytes and actual
allocation. `retained_graph` returns current data and roots into retained
storage without allocation. Publication advances the policy epoch;
`caches_stale` prevents reusing an old cache for a new root as if current.
`failure_available` preserves the entire state on allocation failure.
`consistency/infinite_consistency` keep the same finite traces and explicit
infinite streams across these concrete epochs and ordinary inherited work.
The executors never consult a logical source graph or old data snapshot.

The three `Instances/*/RuleSelection.lean` interpretations are aligned.
The eBPFOS instance retains its complete certified MOV/EXIT execution and
names the actual rule/cache/reference APIs in its code map. The plugin
includes an explicit nonempty queued-after-update history and concrete native
graph prepare/return epochs. The rolling instance keeps its storage/message
resources and durable acknowledgment invariant while requests and forwarded
continuations retain their root decisions. Independent requests resolve for
themselves. Earlier creation-pinned objects and deployment-selected nodes
remain restricted policies, not definitions of the general selection model.
Every new paper theorem names its checked Lean declaration. No project axiom
or placeholder proof was added.

## Validation and cleared blocker

Final `make formal` passes with `lake build --wfail`; the final paper builds
in a fresh host output directory. The original rule/queue proof, paper and
native example passed in real KVM under `results/formal-selection/proof/`.
The joined full-project, paper and native graph run passes under
`results/formal-rule-transfer/proof/`: formal=0 paper=0 native=0.
The final infinite-history addition and its dependencies also pass a fresh
KVM `lake build --wfail Core.RuleTransfer` under
`results/formal-rule-transfer-infinite/proof/`. This final delta run does not
replay the earlier native fixtures.

The new `late_graph.c` execution drains an inherited callback and child after
a rule change, then migrates their latest scalar writes and cyclic pointers.
It checks target pointer identities and reads updated target data through
both directions of the cycle, as well as aliased/interior/one-past roots,
zero private defaults, unchanged older storage, allocation failure and return
of current new data after exhausting the arena. Old/new ordinary methods use
direct scalar accesses and native pointer following, without rule or epoch
checks. Cold accounting lives in the test controller. This is finite
native/trusted execution evidence; it is not C compilation or JIT correctness.

The earlier full suite and targeted retries failed the shared compiler's
readonly-memory contract test (definition order and second-pass idempotence).
Those raw failures and the blocked rows remain in
`results/formal-selection/host/` and `results.csv`. U's fix
`0512adb6db` clears that prerequisite. The fresh full root `make test` now
exits zero, with both host pytest and every supported compiler case passing;
its complete output is `results/formal-rule-transfer/host/make-test.log`.
FORMAL changed no compiler/JIT code and weakened no compiler test expectation.

## Scope and inputs

The native model requires an initially owned live arena, complete current
pointer roots, typed source graphs, retained original storage and matching
method/layout contracts. Global active/queued drain is a sufficient condition;
it is not presented as the weakest possible local condition or a proof that
arbitrary callbacks terminate. Rule generations must remain fresh for live
caches, and cache context/sampling inputs remain stable. Complete production
Linux task/object/queue integration stays with L5/L6; a passing model does not
claim that those unfinished integrations already exist. Arbitrary allocator
internals, hidden-pointer discovery, source/ISA correspondence beyond the
stated certified fragment, compiler and JIT correctness are not inferred.
F5's x86 result retains normal coherent atomic-location TSO and architectural
instruction-synchronization contracts, rather than claiming the full Linux
memory model or arbitrary patch-byte encodings.

`config.json`, `rule-transfer-config.json` and `infinite-config.json` record
the three guest input recipes. Reusable source/runtime archives and the new
native executable remain under `/workspaces/formal-inputs`; caches/builds
are under `/var/tmp`, and raw output is untracked under `results/`.
The supplied RELWORK rounds and their reading limits are unchanged; no new
related-work search or priority claim was introduced by this alignment.

# Machine instruction results need different verifier contracts

An encoded machine instruction and a typed descriptor do not supply the source context needed to use it safely. Scalar observations, pointer capabilities and saved IRQ-state tokens carry different obligations; a restore operation must also preserve the state established by the original Linux control flow. [October 4 source-contract record](../history/2026-10-10-p-planner-kop-opcodes-rounds.md#status-opcode-candidate-source-proof-labels-2026-10-04), [instruction prototype](../../experiments/proto/archive/native-abi/koperation-instructions/README.md).

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

The instruction prototype executed IRQ save/restore, RDMSR and a GS self-pointer
load in ring-0 KVM. A separate stock-verifier KVM control admitted matched IRQ
save/restore, rejected missing/forged tokens, and rejected dereferencing MSR and
Linux `this_cpu_off` scalars. Existing scalar-pointer facts in `archive/lessons.md`
apply; the new cost experiment does not bypass them.

Measured emitted-call medians were 18.72, 127.63 and 5.38 virtual TSC ticks;
these include ABI glue, and host scheduling causes large outliers. They are
not core cycles or costs of the product JIT. A real section base still needs
pointer bounds and a CPU lifetime contract. IRQ save/restore needs the stock
stack token. Source macros can contain several machine instructions.

Evidence: [instruction prototype](../../experiments/proto/archive/native-abi/koperation-instructions/README.md), compressed `results/px3-koperations-20261010-01/`. The halted-guest transport trap has its own related lesson.

On October 4 the [candidate catalog](../history/data/q-candidate-source-proof-20261004.tar.gz.descriptors.csv) corrected six descriptors from `ready` to `source_proof_required`: PUSHF, CLI, POPF, STI, scalar INVLPG and adjacent CR3 reload. The 39 candidates retain fourteen ready classifications and nineteen semantic-proof requirements; none is a verifier verdict. Source requirements include modeled stack use, the same IRQ token, initial IF enabled, preservation of the address scalar, and the adjacent CR3 read-value relation. The saved archive contains tables/header only, with no invocation or execution evidence. [Whole recovery](https://github.com/eunomia-bpf/ebpfos/blob/14f150aa25f5992ed3975dbe59db650e581bbc25/archive/history/data/q-candidate-source-proof-20261004.tar.gz.md).

The [matching-image PUSHF retry](https://github.com/eunomia-bpf/ebpfos/blob/9f7264d0ed759b3a248e16672d69c83b031883e4/archive/history/data/q-pushf-pinned-cut-20261004.tar.gz.md) refreshed omitted optional image IDs, advancing sixteen first-unready PUSHF forms to CLI and one to LEA. All 33 focused roots still fail unmapped-operation compilation: zero objects and no guest loads. Its source audit finds unconditional CLI/STI in `flush_tlb_mm_range`, without a saved-IF guard. The source `lockdep_assert_irqs_enabled()` disappears with `CONFIG_DEBUG_LOCK_ALLOC` disabled, so it supplies no checked IF=1 precondition. An IRQ-token restore preserves the saved IF; unconditional STI enables interrupts even if IF was initially clear. Numeric IDs cannot repair that semantic difference. [Complete focused outcomes](../history/data/q-pushf-pinned-cut-20261004.tar.gz.root-outcomes.csv), [dated IRQ entry-condition check](../history/2026-10-10-p-planner-kop-opcodes-rounds.md#status-tlb-irq-entry-condition-check-2026-10-04).

## Root cause

Inference: integer machine results, pointer capabilities and saved IRQ-state tokens cannot share one abstract contract.

The historical source audit directly identifies the missing initial-state relation; a source assertion compiled away cannot establish it for the verifier. A syntactic IF mask also does not prove dominance or token discharge on every exit. The separate development-image guarded probe exercised the IF-clear restore path after CLI had cleared IF from an initially enabled entry; it did not test entry with IF already clear or establish a canonical source lowering. [Complete saved-IF and conditional-token records](../history/2026-10-10-p-planner-kop-opcodes-rounds.md#status-saved-if-guard-audit-for-the-next-cli-roots-2026-10-04).

## Options and trade-offs

A scalar result is cheap and permits arithmetic but no dereference. A true typed base needs source address, bounds and CPU lifetime; an IRQ pair needs the stock token protocol. Contract-specific proofs cost effort, fit P3/P4/P7 and keep budgets unchanged; emitted-call timing includes glue and host noise.

Treating an encoding as universally ready simplifies a catalog but can change Linux interrupt or page-table behavior. Keeping explicit source requirements is cheap and honest; C++ control-flow/state analysis and faithful lowering cost more effort and may leave stock refusals unresolved. Restoring the same token on every path satisfies its lifetime obligation, but inserting a restore into a source path still needs semantic correspondence. Today's [single-instruction KOperations and compiled context](../../docs/design.md) must preserve those facts; the historical Python catalog and multi-instruction recipes are retired. Neither the focused ID refresh nor catalog correction measures runtime performance or gains canonical admission. [Source requirements](../history/data/q-candidate-source-proof-20261004.tar.gz.descriptors.csv), [focused retry scope](../history/data/q-pushf-pinned-cut-20261004.tar.gz.md).

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

The October 4 catalog retained source obligations and the unconditional CLI/STI binding was withheld. Initial IRQ state, balanced restoration and CR3 authority remain **open** for the complete compiled source contract, by inference from [design.md](../../docs/design.md) and [implementation.md](../../docs/implementation.md). Existing guarded fixtures do not close that contract. [Historical decision and limits](../history/2026-10-10-p-planner-kop-opcodes-rounds.md#status-tlb-irq-entry-condition-check-2026-10-04).

## Notice it early

Separate scalar observations, producer provenance and token pairing in stock controls.

Inspect the configured IR and each exit's saved-state relation, including entry with IF already clear. Distinguish an actual runtime assertion from a source macro disabled by configuration. Read catalog status, image descriptor availability, first-unready form, emission and guest admission as separate facts before estimating progress. [IRQ source audit and focused outcomes](../history/data/q-pushf-pinned-cut-20261004.tar.gz.md).

## Related lessons

[percpu delta](percpu-delta.md), [typed memory model](typed-memory-model.md), [performance attribution](performance-attribution.md), [kvm halt marker](kvm-halt-marker.md).

The [user-window step/CSV](../../experiments/p-asm-files/user-window-20261011.md)
uses a stable complete empty struct with acquire/release, meaning only that
CLAC is owed. Returning a caller-stack pointer through acquire would lose
its frame extent; source audit withheld that design. Neither references nor
IRQ tracking prove ambient AC or user-pointer authority. The focused guest
rejects token byte writes, forged close arguments, double close and leaked
references. The original copy still needs a sound user-address consumer;
formal `__user` spelling does not supply that kfunc argument mode.

The [October 12 CFG window result/CSV](../../experiments/p-asm-files/user-window-cfg-20261012.md)
extends that owed-CLAC reference through source loops and alternative cleanup
arms. A single opener dominates the whole region and every close; backward
incoming-path checks exclude a pair nested inside an unmatched outer window.
Closed-path joins, ordinary C calls and unmatched exits retain their source
refusal. Twenty-two host controls pass, nine original bodies newly compile,
and 1,024 separate-native/L1 AC/scalar/data pairs match. This supplies no user
memory authority or saved exception-frame IRQ token; original admission still
belongs to WK. Raw `results/p-user-window-cfg-20261012.tar.gz` retains both
compiler arms and the family run.

The [IRQ KOperation step/CSV](../../experiments/p-asm-files/irq-koperations-20261012.md)
finds that local-region lowering itself introduced calls to the real
`bpf_local_irq_save/restore` definitions. Those half-regions do not form
independently balanced globals. Binding the complete region to the existing
CLI save and conditional-STI restore proofs removes those source call edges
without exempting helper names or changing the stock token protocol.
An older image retains the prior unresolved source-call graph, byte for byte
in the affected check; it does not claim the new descriptor lowering.
The initial family source shared a saved-flags read with its observation,
which escaped the IF-only requirement and correctly stayed unlowered. Separate
measurement/source-token reads repair the family, without relaxing the matcher.

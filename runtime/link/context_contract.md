# Execution contexts at link admission

Every entry has a declared task, softirq, hard interrupt, NMI or boot context.
The original caller also declares whether blocking is possible at that entry,
the initial interrupt state and the locks, RCU scopes and references it owns.
Boot does not imply that the scheduler is ready: an early boot entry cannot
sleep, while a declared later boot phase can. Interrupt contexts cannot sleep.

`context_contract.h` is a finite type certificate over the source call graph.
Resources identify source allocations and individual reference tokens. Two
names for one lock cannot supply two acquisitions. References to the same
object may have different tokens; acquiring a child requires a live parent.
Saved interrupt flags carry their previous state and must be restored in
nesting order. An IRQ-shared spinlock additionally requires disabled local
interrupts throughout ownership. The checker validates every intermediate state,
so briefly enabling interrupts and disabling them again cannot hide inside a
balanced block or a Native call. Source IRQ-enabled and IRQ-disabled
assertions check the state at their original point without changing it. A
saved-state round trip cannot hide an assertion made in the wrong state.
Ordinary spinlocks retain their source protocol.
Lock release, RCU exit and reference release consume a held
token. A blocking lock or sleeping call additionally needs task or ready boot
context, enabled interrupts, and no held spinlock or ordinary RCU read scope.

A function variant declares its complete incoming and outgoing resource state.
Each source basic block declares its incoming state and lists its context
operations and calls. The checker computes the outgoing state, checks every
successor's annotation, and checks every return against the declared result.
A balanced loop needs no unrolling or iteration limit. Each call requires the
callee's complete input state and continues with its declared output. This
also catches a callee that consumes a reference or RCU scope the original
caller needs after return. A token present at both function boundaries denotes
the same protected scope: it must stay held at every intermediate point.
Releasing and reacquiring an inherited lock or RCU scope, or recreating an
inherited reference, cannot hide behind an equal final state. A local token
created inside the function may still be acquired and released in a loop. Recursive calls use checked contracts; every
supplied body is checked independently. There is no component-based authority.

The producer supplies complete source CFG and call coverage and the original
binding's context. BTF prototypes alone cannot identify an interrupt handler
or infer an opaque Native function's implicit resource effects. An ordinary
Native body can provide the same block certificate as eBPF. Opaque Linux
primitives instead declare their effects and whether they may sleep; their
source discipline remains a trust assumption. A body used in several contexts
has a certificate variant for each use, without another executable copy.
This implementation checks supplied certificates; it does not automatically
derive arbitrary Linux CFGs or resource aliases, nor prove the compiler/JIT
or extract the C checker from Lean.

`rt_context_check` validates this certificate. `context_admission.h` applies it
before publishing an entry link or selection rule. V's `ComponentVersion.link`
and `bind`, `ComponentLink.update`, and `ComponentEpoch.link` and `update`
accept `context_contract`. They require loaded entry programs before checking
the certificate. Compilation, ordinary verification and any trusted load
precede admission. A failed context contract leaves the old link untouched;
it never changes a program's tier. Existing privileged interfaces retain their
original owner obligations; omitted metadata does not prove a new contract.
No original method reads these tables or executes an added check.

`formal/Core/ContextTyping.lean` defines the finite typing rules and an
unmediated call-stack semantics. `checked_step` and `checked_execution` prove
preservation of the annotated context and resources. From the finite checker,
`checked_calls_respect_context` proves that every reached call enters with
the callee's complete precondition, at arbitrary nesting depth and along
arbitrary CFG paths. `checked_returns_preserve_obligations` establishes the
declared complete state at every reached return. `checked_primitive_obligations` proves the lock, interrupt,
RCU, reference and sleeping preconditions for original actions;
`checked_native_sleep_entry` checks the boundary of an opaque sleeping call.
`checked_irq_shared_exclusion` establishes interrupt exclusion while an
IRQ-shared lock is held. `checked_inherited_token_continuity` establishes
the uninterrupted presence of inherited tokens at reached source points.
Opaque Native contracts promise this continuity as well as their final state;
their internal implementation remains a source premise.
`permitted_irq_requirement` establishes the IRQ state required by an assertion;
`irq_requirement_preserves_state` shows that this metadata duty grants no
state change. `checked_irq_requirement` gives that condition at every reached
assertion in a checked graph. Source capture and correspondence remain
separate premises.
Native primitive implementations, source coverage, actual entry context,
resource identity and code-generation correspondence remain premises. The
theorem does not prove global deadlock freedom, all interrupt nesting protocols
or arbitrary Native bodies' internal correctness. It establishes context
typing, not termination or a promotion of guarantee option D.
